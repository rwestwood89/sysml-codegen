"""One exact-ID elaboration pass from the live SysIDE model to direct edges."""

from __future__ import annotations

import logging
from collections import defaultdict
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Never, cast
from uuid import UUID

from agentic_mbse.errors import SemanticEvidenceError
from agentic_mbse.sysml.constraint_extraction import (
    IdentifiedConstraintFacts,
    extract_expression_ir,
    extract_identified_constraint_facts,
)
from agentic_mbse.sysml.executable_profile import (
    Eligibility,
    EligibilityDiagnostic,
    UsageDecision,
    evaluate_identified_profile,
)
from agentic_mbse.sysml.expression import is_literal_node
from agentic_mbse.sysml.expression_ir import LiteralNode, serialize_expression
from agentic_mbse.sysml.reference_use import (
    ExactReferenceUse,
    ExactSemanticPath,
    IndexedReferenceUse,
    is_standard_library_use,
)
from agentic_mbse.sysml.syside_adapter import SysideAdapter

from sysml_codegen.core.errors import CodeGenerationError, SysMLParsingError
from sysml_codegen.core.models import AutoImplContext, AutoImplOutput, AutoImplStep
from sysml_codegen.core.type_mapping import QUALIFIED_SYSML_TO_PYTHON
from sysml_codegen.elaboration.attribute_writes import (
    AttributeWrite,
    ConstraintInputs,
    DefinitionDefault,
    FormalInput,
    Membership,
    WriteSite,
    dotted_name,
)
from sysml_codegen.elaboration.calculation_members import Body, Member
from sysml_codegen.elaboration.diagnostics import (
    ElaborationInvariantError,
    ManualStubNotice,
    SiteReason,
)
from sysml_codegen.elaboration.display import display_name, display_qualified_name
from sysml_codegen.elaboration.expression_evidence import (
    ExpressionEvidenceInventory,
    ExpressionInventoryError,
    ExpressionSite,
    ExpressionSiteRole,
    unit_annotated_value,
)
from sysml_codegen.elaboration.extraction_screen import screen_extraction_diagnostics
from sysml_codegen.elaboration.graph import (
    ASSERTED_SOURCE_FORMS,
    AttrNode,
    CalcNode,
    ConstraintNode,
    ConstraintUsageRecord,
    Diagnostic,
    ElaborationCode,
    FormalProvenance,
    GraphValidationError,
    Inapplicability,
    InputRef,
    InstanceGraph,
    LiteralInput,
    NodeRef,
    OccurrenceRecord,
    PortMetadata,
    ProducerRef,
    UsageDisposition,
    ValueSite,
    expected_severity,
)
from sysml_codegen.elaboration.identity import (
    ConsumerPortId,
    DeclarationId,
    ExpressionPortId,
    FeatureSlotId,
    IdentityBoundaryError,
    NodeId,
    NodeKind,
    OccurrenceId,
    OutputPortId,
    PackageScopeId,
    ResolvedSemanticReference,
    ScopeId,
    declaration_id_for,
)
from sysml_codegen.elaboration.occurrence import (
    ConsumerDomain,
    ContainmentAddress,
    ExactOccurrence,
    FeatureSlotIndex,
    OccurrenceResolutionError,
    OccurrenceWriterScope,
    PackageWriterScope,
    WriterScope,
    authored_site,
    build_containment_address,
    build_feature_slot_index,
    build_occurrence_index,
    semantic_owner,
    slot_writer,
    valued_declaration,
    writer_precedence,
)
from sysml_codegen.extraction import binding_evidence
from sysml_codegen.extraction.binding_source import (
    BindingSourceEvidence,
    ExactBindingSource,
    ExpressionBindingSource,
    IndexedBindingSource,
    LiteralBindingSource,
    binding_source_kind,
    bound_formal,
    exact_path_from_relationship,
    is_dotted_value_redefinition,
    relationship_has_path,
    require_exact_binding_use,
)
from sysml_codegen.extraction.calculation_inventory import check_calculation_extraction
from sysml_codegen.extraction.data_models import CalculationDefinitionData
from sysml_codegen.extraction.expression_compiler import (
    Compilability,
    CompilationError,
    ExactCalcDefCompilationResult,
    compile_calc_def_exact,
)
from sysml_codegen.extraction.expression_utils import extract_literal_value
from sysml_codegen.extraction.modeled_defaults import resolve_modeled_default
from sysml_codegen.extraction.source_evidence import (
    ReadinessCode,
    ReadinessFinding,
)
from sysml_codegen.extraction.source_manifest import syside_source_path

__all__ = [
    "ElaborationDiagnosticError",
    "ElaborationError",
    "unexpected_public_failure",
]

logger = logging.getLogger(__name__)


def _announce_stubs(calculation: str, compilation: ExactCalcDefCompilationResult) -> None:
    """Log one ``ManualStubNotice`` per member of the calc def that compiled to a stub."""
    for item in compilation.output_results:
        if item.stub_reason is None:
            continue
        notice = ManualStubNotice(
            calculation=calculation,
            output=item.output_name,
            reason=item.stub_reason,
            detail=str(item.unsupported_reason),
            intermediate=item.is_undeclared_intermediate,
        )
        logger.warning(
            "Calculation %s output %s is a manual stub: %s (reason: %s)",
            notice.calculation,
            notice.output,
            notice.detail,
            notice.reason.value,
            extra={"manual_stub": notice},
        )


class ElaborationError(Exception):
    """A strict elaboration stopped on every collected blocking binding form."""

    def __init__(self, findings: Sequence[ReadinessFinding]) -> None:
        self.findings = tuple(findings)
        super().__init__("; ".join(_render_readiness_finding(finding) for finding in self.findings))


def _render_readiness_finding(finding: ReadinessFinding) -> str:
    reference = f": reference={finding.reference!r}" if finding.reference is not None else ""
    location = (
        f" [{finding.source_file}:{finding.source_line}]"
        if finding.source_file is not None and finding.source_line is not None
        else ""
    )
    return (
        f"{finding.code.value}: {finding.usage_qualified_name}.{finding.param_name}"
        f"{reference}: {finding.detail}{location}{_reason_suffix(finding.reason)}"
    )


def _reason_suffix(reason: SiteReason | None) -> str:
    """The rendered site reason, or nothing for a site that has none yet."""
    return f" (reason: {reason.value})" if reason is not None else ""


class ElaborationDiagnosticError(Exception):
    """Strict elaboration stopped on named graph/identity diagnostics."""

    def __init__(self, diagnostics: Sequence[Diagnostic]) -> None:
        self.diagnostics = tuple(diagnostics)
        super().__init__(
            "; ".join(_render_public_diagnostic(diagnostic) for diagnostic in diagnostics)
        )


def _cause_chain(error: BaseException) -> str:
    """Render the failure and every cause under it, which is what is known here."""
    rendered: list[str] = []
    seen: set[int] = set()
    current: BaseException | None = error
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        rendered.append(f"{type(current).__name__}: {current}")
        current = current.__cause__ or current.__context__
    return " <- caused by ".join(rendered)


def unexpected_public_failure(error: Exception) -> ElaborationDiagnosticError:
    """Form the one public refusal for an otherwise unnamed internal failure.

    Nothing on this path measured a reference or a source location: the failure
    was not classified, so no authored site was read off it. It therefore names
    neither, and carries the code that says the defect is the generator's rather
    than the model's. A fabricated citation is worse than an absent one, because
    it is indistinguishable in form from a real one.
    """
    return ElaborationDiagnosticError(
        (
            Diagnostic(
                code=ElaborationCode.SI_INTERNAL_DEFECT,
                consumer=None,
                consumer_display="<internal defect>",
                param_name=None,
                detail=f"unexpected internal failure: {_cause_chain(error)}",
                reference=None,
                source_file=None,
                source_line=None,
                reason=SiteReason.INTERNAL_FAILURE_UNCLASSIFIED,
            ),
        )
    )


@contextmanager
def relay_public_failures(*also_public: type[Exception]) -> Iterator[None]:
    """Let a formed public refusal through as itself; any other failure becomes the defect.

    The public refusals are the generator's four, plus ``also_public`` for a step that forms
    its own. Anything else is converted by ``unexpected_public_failure``. A parse failure is
    among the four, so it is never reported as an internal defect at a made-up line.
    """
    public: tuple[type[Exception], ...] = (
        CodeGenerationError,
        ElaborationDiagnosticError,
        ElaborationError,
        SysMLParsingError,
        *also_public,
    )
    try:
        yield
    except public:
        raise
    except Exception as error:
        raise unexpected_public_failure(error) from error


def _render_public_diagnostic(diagnostic: Diagnostic) -> str:
    """Render one refusal once, including exact authored context when present."""
    reference = f": reference={diagnostic.reference!r}" if diagnostic.reference is not None else ""
    location = (
        f" [{diagnostic.source_file}:{diagnostic.source_line}]"
        if diagnostic.source_file is not None and diagnostic.source_line is not None
        else ""
    )
    return (
        f"{diagnostic.code.value}: {diagnostic.consumer_display}{reference}: "
        f"{diagnostic.detail}{location}{_reason_suffix(diagnostic.reason)}"
    )


def _group_site(elements: Sequence[Any]) -> tuple[str | None, tuple[str, int] | None]:
    """Anchor a group refusal on the group's lowest declaration identity.

    Deterministic by construction rather than by search: the anchor is the same
    element on every run, and the detail names the whole group beside it, so
    nothing about which member came first can decide what the user is told.
    """
    ordered = sorted(elements, key=lambda item: declaration_id_for(item).to_wire())
    return authored_site(ordered[0]) if ordered else (None, None)


def _group_names(elements: Sequence[Any]) -> str:
    """Name every member of a group the way the modeller wrote it."""
    return ", ".join(
        sorted(
            authored_site(element)[0] or declaration_id_for(element).to_wire()
            for element in elements
        )
    )


class _ReferenceResolutionError(Exception):
    def __init__(
        self, code: ElaborationCode, detail: str, *, reason: SiteReason | None = None
    ) -> None:
        self.code = code
        self.detail = detail
        self.reason = reason
        super().__init__(detail)


_NAMESPACE_DISTINGUISHABILITY_CODE = "namespace-distinguishability"


@dataclass(frozen=True)
class _PendingBinding:
    consumer: CalcNode | ConstraintNode
    port: ConsumerPortId
    evidence: BindingSourceEvidence
    literal_value: float | int | str | bool | None
    location: tuple[str, int] | None


@dataclass(frozen=True)
class _PendingExpression:
    consumer: CalcNode | ConstraintNode
    site: ExpressionSite
    location: tuple[str, int] | None
    #: The scope the expression's references resolve from: the consumer's own scope,
    #: except for a dotted override, whose right-hand side resolves from the dotted
    #: feature's owner (design D1).
    resolution_scope: ScopeId


@dataclass(frozen=True)
class _ConstraintAssociation:
    usage_id: DeclarationId
    effective_definition_id: DeclarationId | None
    decision: UsageDecision


@dataclass(frozen=True)
class _CalculationOutputProducer:
    output_declaration_id: DeclarationId
    calculation_usage_id: DeclarationId
    effective_usage_id: DeclarationId
    calculation_definition_id: DeclarationId
    owner_address: ContainmentAddress
    scope: ScopeId
    node_id: NodeId
    port_id: OutputPortId


@dataclass(frozen=True)
class _AnnotationRead:
    """What one usage's documentation said about inapplicability, defect included.

    Two fields rather than a raise, because minting must not raise (invariant 5): the
    caller needs to know *both* that the marker was unreadable and that it can still build
    a record for this usage.
    """

    inapplicability: Inapplicability | None
    #: ``None`` when the documentation is well formed; otherwise a phrase completing
    #: "constraint <qn> …", so the disposition detail and the halt read as one sentence.
    defect: str | None


#: The one spelling of the inapplicability marker. Anchored to the first line of the
#: joined documentation and parsed strictly, so a typo halts rather than doing nothing.
_INAPPLICABLE_MARKER = "@inapplicable"

#: Precedence step 3, reached only by a usage that expanded to at least one scope.
_ELIGIBILITY_DISPOSITIONS: dict[Eligibility, tuple[str, str]] = {
    Eligibility.ADMIT: ("eligible", "admitted"),
    Eligibility.NON_NUMERICAL: ("excluded", "non_numerical"),
    Eligibility.UNASSESSED: ("excluded", "unassessed_form"),
    Eligibility.BLOCK: ("excluded", "profile_blocked"),
}


@dataclass(frozen=True)
class _PendingAlias:
    node: AttrNode
    site: ExpressionSite
    location: tuple[str, int] | None
    #: As for ``_PendingExpression.resolution_scope``.
    resolution_scope: ScopeId


@dataclass(frozen=True)
class _ValueDeclaration:
    """What a value node is declared as: its identity and the names it renders under.

    For a value built from its own writer, all of it is the writer's. For a dotted
    override it is the target's: the node keeps the target's identity, and renders under
    the names the equivalent block form would give it.
    """

    declaration_id: DeclarationId
    owner_qualified_name: str
    qualified_name: str
    value_site: ValueSite


@dataclass(frozen=True)
class _DottedWriter:
    """One dotted override reaching a target: the feature, its owner's scope, its path."""

    feature: Any
    owner_scope: ScopeId
    path: ExactSemanticPath


def _computed_expression_input_names(
    references: Sequence[ExactReferenceUse],
) -> dict[int, str]:
    """Render the narrowest names that distinguish same-leaf semantic chains.

    A unique leaf keeps the established leaf-only name. Exact repeated chains
    keep it too, so projection can deduplicate repeated reads of one source.
    Only distinct resolved-ID chains with the same leaf name add resolved segment
    names, using the shortest suffix that distinguishes the chains.
    """
    names_by_ordinal: dict[int, str] = {}
    chains_by_leaf: dict[
        str,
        dict[tuple[UUID, ...], tuple[str, ...]],
    ] = defaultdict(dict)

    for reference_ordinal, use in enumerate(references):
        path = use.path
        leaf_name = (
            path.resolved_member_names[-1] if path.resolved_member_names else path.leaf.element_name
        )
        names_by_ordinal[reference_ordinal] = leaf_name
        chain_identity = path.segment_element_ids
        resolved_names = tuple(
            segment.element_name for segment in path.segments if segment.element_name
        )
        chains_by_leaf[leaf_name].setdefault(chain_identity, resolved_names or (leaf_name,))

    for leaf_name, chains in chains_by_leaf.items():
        if len(chains) < 2:
            continue
        rendered_by_chain: dict[tuple[UUID, ...], str] | None = None
        for suffix_width in range(2, max(map(len, chains.values())) + 1):
            candidates = {
                identity: "_".join(resolved_names[-suffix_width:])
                for identity, resolved_names in chains.items()
            }
            rendered_by_chain = candidates
            if len(set(candidates.values())) == len(candidates):
                break
        if rendered_by_chain is None:
            continue
        for reference_ordinal, use in enumerate(references):
            if names_by_ordinal.get(reference_ordinal) != leaf_name:
                continue
            names_by_ordinal[reference_ordinal] = rendered_by_chain[use.path.segment_element_ids]

    return names_by_ordinal


def _build_instance_graph(
    model: Any,
    calc_defs: Sequence[CalculationDefinitionData],
    *,
    inventory: ExpressionEvidenceInventory,
    validation_diagnostics: Sequence[Any],
    strict: bool = True,
    source_referents: Mapping[str, str] | None = None,
    writes: list[AttributeWrite] | None = None,
    calculation_inputs: list[FormalInput] | None = None,
    definition_defaults: dict[DeclarationId, DefinitionDefault] | None = None,
    calculation_members: dict[DeclarationId, Body] | None = None,
    constraint_inputs: ConstraintInputs | None = None,
    memberships: list[Membership] | None = None,
) -> InstanceGraph:
    """Resolve a live model into one typed instance graph without public conversion.

    ``inventory`` is the pre-graph evidence the conversion boundary already acquired and
    already refused every authored index from. Nothing here walks a raw expression: a
    consumer that wants references looks up its site.
    """
    model_diagnostics = _blocking_model_validation_diagnostics(model, validation_diagnostics)
    if model_diagnostics:
        if strict:
            raise GraphValidationError(list(model_diagnostics))
        return InstanceGraph(diagnostics=list(model_diagnostics))

    return _ExactElaborator(
        model,
        calc_defs,
        inventory=inventory,
        strict=strict,
        source_referents=source_referents,
        writes=writes,
        calculation_inputs=calculation_inputs,
        definition_defaults=definition_defaults,
        calculation_members=calculation_members,
        constraint_inputs=constraint_inputs,
        memberships=memberships,
    ).run()


def _blocking_model_validation_diagnostics(
    model: Any,
    validation_diagnostics: Sequence[Any],
) -> tuple[Diagnostic, ...]:
    """Promote SysIDE's invalid inherited/owned part conflicts."""
    part_locations = {
        (str(Path(syside_source_path(source_location[0])).resolve()), source_location[1])
        for part in SysideAdapter.elements_of_type(model, "PartUsage")
        if (source_location := SysideAdapter.get_source_location(part)) is not None
    }
    result: list[Diagnostic] = []
    for upstream in validation_diagnostics:
        if getattr(upstream, "code", None) != _NAMESPACE_DISTINGUISHABILITY_CODE:
            continue
        filename = getattr(upstream, "filename", None)
        line = getattr(upstream, "line", 0)
        if filename is None or (str(Path(filename).resolve()), line) not in part_locations:
            continue
        diagnostic_location = f"{filename}:{line}:{getattr(upstream, 'col', 0)}"
        result.append(
            Diagnostic(
                code=ElaborationCode.SYSML_NAMESPACE_NOT_DISTINGUISHABLE,
                consumer=None,
                consumer_display="<model>",
                param_name=None,
                detail=(
                    f"{diagnostic_location}: {getattr(upstream, 'message', '')}. "
                    "Resolve the inherited/owned member conflict with an explicit `:>>` "
                    "redefinition."
                ),
            )
        )
    return tuple(result)


def _block_reason_key(diagnostic: EligibilityDiagnostic) -> tuple[str, int, int, str, str, str]:
    """The diagnostic's normalized identity: what de-duplicates it, and what orders it.

    One key for both jobs. De-duplicating on the reason alone would collapse two *different*
    blocked chains at different lines into one entry and lose the identification the modeler
    needs; ordering on anything narrower than the full identity lets two survivors tie, and a
    tie hands the order back to the profile's walk. Because the order key *is* the de-dup
    identity, no two survivors can tie.

    Every field is normalized here rather than at the comparison, so a missing file, line, or
    column never meets an `int`. The file is basenamed in the key as well as in the rendering:
    an absolute path is checkout-dependent and would make the order machine-dependent too.
    """
    location = diagnostic.location
    return (
        Path(location.file).name if location is not None and location.file else "",
        location.line if location is not None and location.line is not None else -1,
        location.column if location is not None and location.column is not None else -1,
        diagnostic.reason,
        diagnostic.construct,
        diagnostic.message,
    )


def _render_block_reason(diagnostic: EligibilityDiagnostic) -> str:
    """One block reason as `reason: message [basename:line]`.

    The location suffix is omitted entirely when there is no usable location — no
    placeholder, because a placeholder advertises a place that does not exist. `column`
    orders and is never rendered.
    """
    file, line, _column, reason, _construct, message = _block_reason_key(diagnostic)
    suffix = f" [{file}:{line}]" if file and line >= 0 else ""
    return f"{reason}: {message}{suffix}"


def _render_block_reasons(diagnostics: Sequence[EligibilityDiagnostic]) -> str:
    """Every distinct block reason on one line, in an order the payload decides.

    A repeated reason is one entry: `LayerContinuity` blocks the same chain thirteen times
    and a modeler needs to read it once. Joined with `"; "` and never a newline — two
    consumers fold this string into a one-line regex match.
    """
    distinct = {_block_reason_key(diagnostic): diagnostic for diagnostic in diagnostics}
    return "; ".join(_render_block_reason(distinct[key]) for key in sorted(distinct))


class _EffectiveInputFormalSelector:
    """Select the exact effective input declaration from a definition's native view."""

    def __init__(self, model: Any, slots: FeatureSlotIndex) -> None:
        self._slots = slots
        self._loaded_user_inputs = {
            declaration_id_for(feature): feature
            for feature in SysideAdapter.elements_of_type(model, "Feature", include_subtypes=True)
            if getattr(feature, "qualified_name", None) is not None and self._is_input(feature)
        }

    def effective_input_formals(self, definition: Any) -> dict[FeatureSlotId, DeclarationId]:
        native: dict[DeclarationId, Any] = {}
        for candidate in getattr(definition, "usages", ()) or ():
            if not SysideAdapter.is_instance(candidate, "Feature"):
                continue
            if getattr(candidate, "qualified_name", None) is None:
                continue
            candidate_id = declaration_id_for(candidate)
            if candidate_id not in self._loaded_user_inputs:
                continue
            if not self._is_input(candidate):
                continue
            existing = native.get(candidate_id)
            if existing is not None and existing is not candidate:
                reference, location = authored_site(candidate)
                raise ElaborationInvariantError(
                    ElaborationCode.SI_REDEFINITION_INVALID,
                    f"native input view repeats declaration {reference or candidate_id.to_wire()}",
                    reference=reference,
                    location=location,
                )
            native[candidate_id] = candidate

        by_slot: dict[FeatureSlotId, set[DeclarationId]] = defaultdict(set)
        for candidate_id in native:
            by_slot[self._slots.slot_of(candidate_id)].add(candidate_id)
        return {
            slot: self._slots.effective_declaration(candidates)
            for slot, candidates in by_slot.items()
        }

    @staticmethod
    def _is_input(member: Any) -> bool:
        direction = getattr(member, "direction", None)
        return direction is not None and direction is getattr(type(direction), "In", None)


class _ExactElaborator:
    def _screen_value_cardinality(self) -> None:
        """A scalar value field must require exactly one element.

        Check the declaration itself, including unbound formals in generated
        library modules. A usage with no local bound may inherit the formal's
        bound. Part multiplicity remains the occurrence builder's job.
        """
        for kind in ("AttributeUsage", "ReferenceUsage", "CalculationUsage"):
            for feature in SysideAdapter.elements_of_type(self._model, kind):
                stated = getattr(feature, "multiplicity", None)
                if stated is None:
                    continue
                upper = getattr(stated, "upper_bound", None)
                lower = getattr(stated, "lower_bound", None)

                def one(bound: Any) -> bool:
                    return (
                        bound is not None
                        and SysideAdapter.is_instance(bound, "LiteralInteger")
                        and bound.value == 1
                    )

                if one(upper) and (lower is None or one(lower)):
                    continue
                reference, location = authored_site(feature)
                self._diagnose(
                    ElaborationCode.SI_MULTIPLICITY_UNSUPPORTED,
                    None,
                    reference or "<value>",
                    None,
                    "A scalar value field needs exactly one element. This multiplicity "
                    "cannot be preserved by the scalar interface. Use a series implementation "
                    "with explicit indexing or a separate scalar for each value.",
                    reference=reference,
                    location=location,
                    reason=SiteReason.VALUE_MULTIPLICITY_UNSUPPORTED,
                )

    def _structural_port_binding(self, binding: Any) -> bool:
        """Recognize a whole port at each end, without any scalar feature to solve.

        A dotted endpoint is a synthetic Feature. Only its final segment
        identifies the bound thing. In particular, a port prefix does not
        authorize a binding between the attributes of two ports.
        """
        ends = list(getattr(binding, "related_features", None) or ())
        if len(ends) != 2:
            return False
        for end in ends:
            chain = list(getattr(end, "chaining_features", None) or ())
            if any(not SysideAdapter.is_instance(f, "PartUsage") for f in chain[:-1]):
                return False
            port = chain[-1] if chain else end
            if not SysideAdapter.is_instance(port, "PortUsage"):
                return False
            if port.feature_value_expression is not None:
                return False
            # SysIDE includes library features such as self on every port.
            # Inspect all model features, including inherited and unnamed ones.
            # Only empty items may travel over these structural connections.
            for feature in port.features:
                if SysideAdapter.element_id(feature) not in self._model_features:
                    continue
                if (
                    not SysideAdapter.is_instance(feature, "ItemUsage")
                    or feature.feature_value_expression is not None
                    or any(
                        SysideAdapter.element_id(nested) in self._model_features
                        for nested in feature.features
                    )
                ):
                    return False
        return True

    def _screen_attribute_members(self) -> None:
        """Values inside a structured attribute have no separate scalar slot."""
        for link in SysideAdapter.elements_of_type(
            self._model, "FeatureValue", include_subtypes=True
        ):
            feature = link.feature_with_value
            parent = semantic_owner(feature)
            if parent is None or not self._attribute_container(parent):
                continue
            while parent is not None and self._attribute_container(parent):
                parent = semantic_owner(parent)
            scopes, reason = self._attachment(parent)
            if reason == "owner_has_no_occurrences":
                if self._writes is not None:
                    self._writes.append(AttributeWrite(self._write_site(feature), "inactive"))
            elif scopes:
                reference, location = authored_site(feature)
                self._diagnose(
                    ElaborationCode.SI_ATTRIBUTE_MEMBER_UNSUPPORTED,
                    None,
                    reference or "<attribute member>",
                    None,
                    "A scalar attribute cannot preserve a value on a nested member. "
                    "Move the member to a separate attribute on the owning part.",
                    reference=reference,
                    location=location,
                    reason=SiteReason.ATTRIBUTE_MEMBER_UNSUPPORTED,
                )

    def _attribute_container(self, parent: Any) -> bool:
        if SysideAdapter.is_instance(parent, "AttributeUsage"):
            return True
        # A locally redefined attribute can be a ReferenceUsage. Resolve the
        # same exact family as the scalar writer check, never just its name.
        if not SysideAdapter.is_instance(parent, "ReferenceUsage"):
            return False
        try:
            slot = self._slots.slot_of(declaration_id_for(parent))
        except IdentityBoundaryError as exc:
            if exc.reason == SiteReason.IDENTITY_QUALIFIED_NAME_MISSING:
                # An anonymous wrapper cannot occupy a projected feature slot.
                return False
            raise
        except KeyError:
            return False
        base = self._elements.get(slot.root_declaration)
        return base is not None and SysideAdapter.is_instance(base, "AttributeUsage")

    def _screen_connectors(self) -> None:
        """An explicit equality does not select a source or authorize a default."""
        # In SysIDE 0.8.4 a SysML binding usage is invisible in a KerML
        # BindingConnector query even with include_subtypes=True. Both may
        # be anonymous, so the qualified declaration index is insufficient.
        seen = set()
        for kind in ("BindingConnectorAsUsage", "BindingConnector"):
            for binding in SysideAdapter.elements_of_type(self._model, kind, include_subtypes=True):
                identity = SysideAdapter.element_id(binding)
                if identity in seen:
                    continue
                seen.add(identity)
                owner = semantic_owner(binding)
                reference, location = authored_site(binding)
                context, _ = authored_site(owner)
                if self._attachment(owner)[1] == "owner_has_no_occurrences":
                    logger.warning("inactive_binding_connector %s at %s", context, location)
                    continue
                if self._structural_port_binding(binding):
                    logger.warning(
                        "structural_port_binding %s at %s describes whole ports only. "
                        "No flow is solved by the scalar pipeline.",
                        context,
                        f"{location[0]}:{location[1]}" if location else "<unknown>",
                    )
                    continue
                self._diagnose(
                    ElaborationCode.SI_BINDING_CONNECTOR_UNSUPPORTED,
                    None,
                    context or "<binding connector>",
                    None,
                    "The generator cannot solve a binding connector. For a one-way calculation "
                    "input, write an explicit named input inside the calculation usage.",
                    reference=reference or context,
                    location=location,
                    reason=SiteReason.BINDING_CONNECTOR_UNSUPPORTED,
                )

    def _warn_omitted_behavior(self) -> None:
        """Name the behaviors the scalar graph does not execute, including nested calcs."""
        behavior = set()
        for kind in ("ActionDefinition", "ActionUsage", "StateDefinition", "StateUsage"):
            for element in SysideAdapter.elements_of_type(self._model, kind):
                behavior.add(SysideAdapter.element_id(element))
                name, place = authored_site(element)
                logger.warning("behavior_omitted %s %s at %s", kind, name or "<anonymous>", place)
        if not behavior:
            return
        for calc in SysideAdapter.elements_of_type(self._model, "CalculationUsage"):
            parent = getattr(calc, "owner", None)
            while parent is not None:
                if SysideAdapter.element_id(parent) in behavior:
                    name, place = authored_site(calc)
                    logger.warning(
                        "behavior_omitted nested calculation %s at %s", name or "<anonymous>", place
                    )
                    break
                parent = getattr(parent, "owner", None)

    def __init__(
        self,
        model: Any,
        calc_defs: Sequence[CalculationDefinitionData],
        *,
        inventory: ExpressionEvidenceInventory,
        strict: bool,
        source_referents: Mapping[str, str] | None = None,
        writes: list[AttributeWrite] | None = None,
        calculation_inputs: list[FormalInput] | None = None,
        definition_defaults: dict[DeclarationId, DefinitionDefault] | None = None,
        calculation_members: dict[DeclarationId, Body] | None = None,
        constraint_inputs: ConstraintInputs | None = None,
        memberships: list[Membership] | None = None,
    ) -> None:
        self._writes = writes
        self._input_report = calculation_inputs
        self._default_report = definition_defaults
        self._constraint_report = constraint_inputs
        self._memberships = memberships
        self._model = model
        self._inventory = inventory
        self._strict = strict
        # Diagnostics only: the portable name each parsed file is known by, so a
        # message never shows a private staging path. Nothing resolves through it.
        self._source_referents = dict(source_referents or {})
        self._calc_defs = self._index_calculation_payloads(calc_defs)
        check_calculation_extraction(model, calc_defs)
        self._compilation_results = self._compile_calculation_payloads()
        if calculation_members is not None:
            self._collect_calculation_members(calculation_members)
        # The one read of the identified constraint facts. Screening the extraction
        # diagnostics here — before any node is built — is what puts the blocking
        # halt ahead of lowering and serialization on both the live and the capture
        # route (REQ-DIAG-02/03; docs/architecture/reference/30-diagnostic-severity.md).
        identified = extract_identified_constraint_facts(model)
        screen_extraction_diagnostics(identified.facts, source_referents=self._source_referents)
        self._constraint_associations = self._index_constraint_associations(model, identified)
        self._slots = build_feature_slot_index(model)
        self._formal_selector = _EffectiveInputFormalSelector(model, self._slots)
        self._effective_formals_by_definition: dict[
            DeclarationId, dict[FeatureSlotId, DeclarationId]
        ] = {}
        self._occurrences = build_occurrence_index(model, self._slots)
        self._graph = InstanceGraph(
            occurrences={
                occurrence.occurrence_id: OccurrenceRecord(
                    occurrence_id=occurrence.occurrence_id,
                    parent_id=occurrence.parent_id,
                    containment_slot=(occurrence.occurrence_id.steps[-1].containment_slot),
                    occurrence_index=(occurrence.occurrence_id.steps[-1].occurrence_index),
                    effective_usage_id=occurrence.effective_usage_id,
                    effective_type_ids=tuple(
                        sorted(occurrence.type_closure, key=lambda item: item.to_wire())
                    ),
                    display_segment=occurrence.display_segment,
                    package_display=occurrence.package_display,
                )
                for occurrence in self._occurrences.occurrences()
            }
        )
        self._model_features: set[UUID] = set()
        self._dotted_sources: dict[UUID, Any] = {}
        self._elements = self._stable_elements()
        self._scope_display: dict[ScopeId, str] = {
            occurrence.occurrence_id: occurrence.display_path
            for occurrence in self._occurrences.occurrences()
        }
        self._attrs: dict[tuple[ScopeId, FeatureSlotId], AttrNode] = {}
        self._computed: dict[tuple[ScopeId, FeatureSlotId], CalcNode] = {}
        self._calcs: dict[tuple[ScopeId, DeclarationId], CalcNode] = {}
        self._calculation_output_producers: dict[
            DeclarationId, list[_CalculationOutputProducer]
        ] = defaultdict(list)
        self._pending_bindings: list[_PendingBinding] = []
        self._pending_expressions: list[_PendingExpression] = []
        self._pending_aliases: list[_PendingAlias] = []
        #: The writer each value node was built from, by (scope, slot); a dotted override
        #: that the deep pass applies replaces its target's entry.
        self._value_writers: dict[tuple[ScopeId, FeatureSlotId], Any] = {}
        #: Dotted overrides the deep pass refused, by element id; the count check skips them.
        self._refused_dotted: set[UUID] = set()
        #: Dotted membership lists already refused; the deep pass skips them.
        self._membership_dotted: set[UUID] = set()
        self._readiness: list[ReadinessFinding] = []
        self._readiness_keys: set[tuple[DeclarationId, ReadinessCode]] = set()

    @staticmethod
    def _index_constraint_associations(
        model: Any, identified: IdentifiedConstraintFacts
    ) -> dict[UUID, _ConstraintAssociation]:
        stable_usage_ids: dict[UUID, DeclarationId] = {}
        for usage in SysideAdapter.elements_of_type(
            model, "ConstraintUsage", include_subtypes=True
        ):
            raw_id = SysideAdapter.element_id(usage)
            if raw_id in stable_usage_ids:
                raise ElaborationInvariantError(
                    ElaborationCode.SI_EDGE_DANGLING,
                    f"duplicate live constraint usage UUID {raw_id}",
                )
            stable_usage_ids[raw_id] = declaration_id_for(usage)

        stable_definition_ids: dict[UUID, DeclarationId] = {}
        for definition in SysideAdapter.elements_of_type(
            model, "ConstraintDefinition", include_subtypes=True
        ):
            raw_id = SysideAdapter.element_id(definition)
            if raw_id in stable_definition_ids:
                raise ElaborationInvariantError(
                    ElaborationCode.SI_EDGE_DANGLING,
                    f"duplicate live constraint definition UUID {raw_id}",
                )
            stable_definition_ids[raw_id] = declaration_id_for(definition)

        profile = evaluate_identified_profile(identified)
        try:
            missing_profile_ids = profile.missing_usage_ids
            decisions_by_id = profile.by_usage_id
        except ValueError as error:
            raise ElaborationInvariantError(
                ElaborationCode.SI_EDGE_DANGLING,
                f"constraint profile decision inventory is invalid: {error}",
            ) from error
        if missing_profile_ids:
            missing_ids = ", ".join(str(item) for item in sorted(missing_profile_ids, key=str))
            raise ElaborationInvariantError(
                ElaborationCode.SI_EDGE_DANGLING,
                f"constraint profile omitted usage UUIDs: {missing_ids}",
            )

        unknown = set(decisions_by_id) - set(stable_usage_ids)
        missing = set(stable_usage_ids) - set(decisions_by_id)
        if unknown or missing:
            raise ElaborationInvariantError(
                ElaborationCode.SI_EDGE_DANGLING,
                "constraint profile/live usage UUID inventory disagrees: "
                f"unknown={sorted(str(item) for item in unknown)}, "
                f"missing={sorted(str(item) for item in missing)}",
            )

        result: dict[UUID, _ConstraintAssociation] = {}
        for raw_usage_id, item in decisions_by_id.items():
            effective_definition_id = None
            if item.effective_definition_id is not None:
                effective_definition_id = stable_definition_ids.get(item.effective_definition_id)
                if effective_definition_id is None:
                    raise ElaborationInvariantError(
                        ElaborationCode.SI_EDGE_DANGLING,
                        "constraint profile selected an unrecognized definition UUID "
                        f"{item.effective_definition_id}",
                        reason=SiteReason.ELABORATION_CONSTRAINT_DEFINITION_UNINDEXED,
                    )
            result[raw_usage_id] = _ConstraintAssociation(
                usage_id=stable_usage_ids[raw_usage_id],
                effective_definition_id=effective_definition_id,
                decision=item.decision,
            )
        return result

    def _constraint_association(self, usage: Any) -> _ConstraintAssociation:
        raw_id = SysideAdapter.element_id(usage)
        association = self._constraint_associations.get(raw_id)
        if association is None:
            raise ElaborationInvariantError(
                ElaborationCode.SI_EDGE_DANGLING,
                f"constraint usage UUID {raw_id} has no exact profile decision",
            )
        return association

    @staticmethod
    def _index_calculation_payloads(
        calc_defs: Sequence[CalculationDefinitionData],
    ) -> dict[DeclarationId, CalculationDefinitionData]:
        result: dict[DeclarationId, CalculationDefinitionData] = {}
        for calc_def in calc_defs:
            if not isinstance(calc_def.element_id, UUID):
                raise ElaborationInvariantError(
                    ElaborationCode.SI_ID_MISSING,
                    f"calculation payload {calc_def.qualified_name!r} has no definition UUID",
                    reason=SiteReason.ELABORATION_CALC_DEF_ID_MISSING,
                )
            definition_id = DeclarationId(calc_def.element_id)
            if definition_id in result:
                raise ElaborationInvariantError(
                    ElaborationCode.SI_EDGE_DANGLING,
                    f"duplicate calculation payload for definition {definition_id.to_wire()}",
                )
            for role, attributes in (
                ("input", calc_def.input_attributes),
                ("output", calc_def.output_attributes),
            ):
                for attribute in attributes:
                    if not isinstance(attribute.element_id, UUID):
                        raise ElaborationInvariantError(
                            ElaborationCode.SI_ID_MISSING,
                            f"calculation {definition_id.to_wire()} {role} "
                            f"{attribute.name!r} has no declaration UUID",
                            reason=SiteReason.ELABORATION_CALC_PARAMETER_ID_MISSING,
                        )
            result[definition_id] = calc_def
        return result

    def _collect_calculation_members(self, report: dict[DeclarationId, Body]) -> None:
        definitions = {
            declaration_id_for(d): d
            for d in SysideAdapter.elements_of_type(self._model, "CalculationDefinition")
        }
        dependencies = self._calc_dependencies()
        for key, data in self._calc_defs.items():
            compilation = self._compilation_results[key]
            inputs = {a.element_id for a in data.input_attributes}
            outputs = set(compilation.declared_output_ids)
            features = {SysideAdapter.element_id(m): m for m in definitions[key].owned_members}
            members = {}
            for uid in data.all_member_ids:
                feature = features[uid]
                role = "input" if uid in inputs else "output" if uid in outputs else "intermediate"
                members[uid] = Member(
                    self._write_site(feature),
                    role,
                    data.member_names_by_id[uid],
                    dependencies.get(uid, ()),
                    getattr(feature, "feature_value_expression", None) is not None,
                )
            report[key] = Body(data.qualified_name, compilation, members)

    def _compile_calculation_payloads(
        self,
    ) -> dict[DeclarationId, ExactCalcDefCompilationResult]:
        result: dict[DeclarationId, ExactCalcDefCompilationResult] = {}
        for definition_id, calc_def in self._calc_defs.items():
            try:
                compilation = compile_calc_def_exact(calc_def, self._calc_dependencies())
            except (CompilationError, ValueError) as error:
                raise ElaborationInvariantError(
                    ElaborationCode.SI_EDGE_DANGLING,
                    f"calculation {definition_id.to_wire()} exact compilation failed: {error}",
                    reason=error.reason if isinstance(error, CompilationError) else None,
                ) from error
            if DeclarationId(compilation.definition_id) != definition_id:
                raise ElaborationInvariantError(
                    ElaborationCode.SI_EDGE_DANGLING,
                    f"calculation {definition_id.to_wire()} compilation identity disagrees",
                )
            _announce_stubs(str(calc_def.qualified_name), compilation)
            result[definition_id] = compilation
        return result

    def run(self) -> InstanceGraph:
        self._screen_connectors()
        self._warn_omitted_behavior()
        self._check_membership_lists()
        self._build_value_nodes()
        dotted = self._apply_dotted_redefinitions()
        self._check_count_writers()
        self._build_calculation_nodes()
        self._build_constraint_nodes()
        # Preserve the pre-binding decision even for a usage with no graph node.
        decisions = {key: replace(item) for key, item in self._graph.constraint_usages.items()}
        self._resolve_aliases()
        self._resolve_computed_expressions()
        self._resolve_bindings()
        if not self._graph.diagnostics:
            self._audit_value_writers(dotted)
            if not self._readiness:
                self._audit_calculation_inputs()
                self._assert_minting_totality(decisions)
                self._audit_constraint_inputs()
        self._finish_readiness()
        if not self._graph.diagnostics:
            self._screen_value_cardinality()
            self._screen_attribute_members()
        self._graph.validate()
        if self._strict and self._graph.diagnostics:
            raise GraphValidationError(list(self._graph.diagnostics))
        return self._graph

    def _stable_elements(self) -> dict[DeclarationId, Any]:
        result: dict[DeclarationId, Any] = {}
        for element in SysideAdapter.elements_of_type(
            self._model, "Feature", include_subtypes=True
        ):
            self._model_features.add(SysideAdapter.element_id(element))
            if getattr(element, "qualified_name", None) is None:
                if is_dotted_value_redefinition(element):
                    self._dotted_sources[SysideAdapter.element_id(element)] = element
                continue
            result[declaration_id_for(element)] = element
        for type_name in (
            "PartDefinition",
            "CalculationDefinition",
            "ConstraintDefinition",
            "Package",
        ):
            for element in SysideAdapter.elements_of_type(self._model, type_name):
                if getattr(element, "qualified_name", None) is not None:
                    result[declaration_id_for(element)] = element
        return result

    # ---- exact scopes -----------------------------------------------------

    def _package_scope(self, package: Any) -> PackageScopeId:
        package_id = declaration_id_for(package)
        scope = PackageScopeId(package_id)
        self._scope_display.setdefault(scope, display_qualified_name(str(package.qualified_name)))
        return scope

    def _attachment(self, owner: Any) -> tuple[tuple[ScopeId, ...], str | None]:
        """The scopes an owner attaches its members to, and why there are none.

        An empty result has three structurally different causes, and the severity of a
        non-reaching constraint keys on which one it is: the element has no semantic
        owner at all, the owner's kind has no attachment capability (a ``calc def``), or
        the owner could attach but nothing of it was ever instantiated. Returning the
        cause beside the scopes is what lets a caller grade the three differently instead
        of reading one bare empty tuple three ways.
        """
        if owner is None:
            return (), "owner_absent"
        # The index applies the owner-attachment rule (`owner_attaches`, occurrence.py),
        # the same one writer precedence uses.
        if SysideAdapter.is_instance(owner, "PartDefinition"):
            owner_id = declaration_id_for(owner)
            scopes: tuple[ScopeId, ...] = tuple(
                occurrence.occurrence_id
                for occurrence in self._occurrences.occurrences_for_type(owner_id)
            )
            return scopes, None if scopes else "owner_has_no_occurrences"
        if SysideAdapter.is_instance(owner, "PartUsage"):
            owner_id = declaration_id_for(owner)
            scopes = tuple(
                occurrence.occurrence_id
                for occurrence in self._occurrences.occurrences_for_declaration(owner_id)
            )
            return scopes, None if scopes else "owner_has_no_occurrences"
        if SysideAdapter.is_instance(owner, "Package"):
            return (self._package_scope(owner),), None
        return (), "owner_kind_unattachable"

    def _scopes_for_owner(self, owner: Any) -> tuple[ScopeId, ...]:
        """The attachment scopes alone, for the callers that cannot act on the cause."""
        return self._attachment(owner)[0]

    @staticmethod
    def _owner_kind(owner: Any) -> str:
        """The graded kind of a constraint usage's semantic owner, from a closed map.

        The map used to fall back to the concrete Python class name, which let an owner
        kind nobody had considered be graded by accident — and the
        disposition severity now keys on this value, so an accidental grade would decide
        whether a model halts. An unmapped kind fails by name instead.
        """
        if owner is None:
            return "absent"
        for mapped_kind, rendered in (
            ("PartDefinition", "part_def"),
            ("PartUsage", "part_usage"),
            ("CalculationDefinition", "calc_def"),
            ("Package", "package"),
            ("RequirementDefinition", "requirement_def"),
        ):
            if SysideAdapter.is_instance(owner, mapped_kind):
                return rendered
        reference, location = authored_site(owner)
        raise ElaborationInvariantError(
            ElaborationCode.SI_CONSTRAINT_UNATTACHED,
            "constraint owner does not match a supported mapped metatype: "
            f"{reference or '<unnamed owner>'}",
            reference=reference,
            location=location,
            reason=SiteReason.ELABORATION_CONSTRAINT_OWNER_UNMAPPED,
        )

    def _display_path(self, scope: ScopeId, name: str) -> str:
        return f"{self._scope_display[scope]}__{display_name(name)}"

    @staticmethod
    def _source_location(element: Any) -> tuple[str, int]:
        location = SysideAdapter.get_source_location(element)
        return location if location is not None else ("unknown", 0)

    # ---- membership lists (design D4) ------------------------------------

    def _check_membership_lists(self) -> None:
        """Refuse a membership list the generator would not read.

        Members come from multiplicity and subsetting only; a list written as a part's
        value (``part :>> servers = (a, b);``) is not read. It is accepted only on the
        collection's own declaration, own or inherited, when it names exactly the parts
        that subset the collection there, each once, and no unnamed copy is left. A
        package-level list is held to the same rule; a dotted list
        (``:>> rack.servers = (a, b);``) is always refused, before the deep pass sees it.
        """
        part_usages = {
            declaration_id_for(usage): usage
            for usage in SysideAdapter.elements_of_type(self._model, "PartUsage")
            if getattr(usage, "qualified_name", None) is not None
        }
        valued_slots = {
            self._slots.slot_of(usage_id)
            for usage_id, usage in part_usages.items()
            if getattr(usage, "feature_value_expression", None) is not None
        }
        refused: set[UUID] = set()
        seen: dict[tuple[ScopeId, FeatureSlotId], Any] = {}
        for occurrence in self._occurrences.occurrences():
            for child_id in occurrence.child_declaration_ids:
                slot = self._slots.slot_of(child_id)
                if slot in valued_slots:
                    seen[occurrence.occurrence_id, slot] = part_usages[child_id]
                    self._check_membership_list(
                        occurrence.occurrence_id,
                        part_usages[child_id],
                        slot,
                        self._occurrences.children_for_slot(occurrence.occurrence_id, slot),
                        refused,
                    )
        for usage_id, usage in sorted(part_usages.items(), key=lambda item: item[0].to_wire()):
            owner = semantic_owner(usage)
            slot = self._slots.slot_of(usage_id)
            if slot in valued_slots and SysideAdapter.is_instance(owner, "Package"):
                scope = self._package_scope(owner)
                seen[scope, slot] = usage
                self._check_membership_list(
                    scope,
                    usage,
                    slot,
                    self._occurrences.roots_for_slot(declaration_id_for(owner), slot),
                    refused,
                )
        if not refused and not self._graph.diagnostics:
            for key, source in part_usages.items():
                if getattr(source, "feature_value_expression", None) is None:
                    continue
                scopes, _ = self._attachment(semantic_owner(source))
                if not scopes and self._memberships is not None:
                    self._memberships.append(Membership(self._write_site(source), "inactive"))
                for parent in scopes:
                    active = seen.get((parent, self._slots.slot_of(key)))
                    if active is None:
                        self._unaccounted_value(parent, source, source, "missing collection")
                    selected = valued_declaration(active)
                    if selected is None:
                        self._unaccounted_value(parent, source, source, "missing membership value")
                    if self._memberships is not None and declaration_id_for(selected) != key:
                        self._memberships.append(
                            Membership(
                                self._write_site(source),
                                "superseded",
                                self._scope_display[parent],
                                self._write_site(selected),
                            )
                        )
        for feature in SysideAdapter.elements_of_type(
            self._model, "Feature", include_subtypes=True
        ):
            if not is_dotted_value_redefinition(feature):
                continue
            for relationship in getattr(feature, "owned_redefinitions", ()) or ():
                redefined = getattr(relationship, "redefined_feature", None)
                if redefined is None or not relationship_has_path(redefined):
                    continue
                try:
                    path = exact_path_from_relationship(redefined)
                except SemanticEvidenceError:
                    # The deep pass refuses a path the factory cannot build.
                    continue
                collection = part_usages.get(DeclarationId(path.leaf.element_id))
                if collection is not None:
                    owner_name = str(
                        getattr(semantic_owner(feature), "qualified_name", None) or "<unnamed>"
                    )
                    self._refuse_membership_list(
                        feature,
                        collection,
                        "::".join(
                            (owner_name, path.root.element_name, *path.resolved_member_names)
                        ),
                    )
                    self._membership_dotted.add(SysideAdapter.element_id(feature))
                    break

    def _check_membership_list(
        self,
        parent: ScopeId,
        usage: Any,
        slot: FeatureSlotId,
        filed: tuple[ExactOccurrence, ...],
        refused: set[UUID],
    ) -> None:
        """Check the list ``usage`` carries against the members filed under its slot."""
        listed = valued_declaration(usage)
        if listed is None or SysideAdapter.element_id(listed) in refused:
            return
        member_by_slot = {
            occurrence.occurrence_id.steps[-1].containment_slot: occurrence
            for occurrence in filed
            if occurrence.member_of_slot == slot
        }
        members = set(member_by_slot)
        referents: list[FeatureSlotId | None] = []
        uses = self._membership_referents(listed)
        site = self._inventory.site_for(SysideAdapter.element_id(listed))
        for use in uses:
            # A referent counts only when it is the member in this same parent: written as a
            # bare name (a chain such as `rack2.a` resolves to the shared `Rack::a`, so its
            # declaration cannot tell parents apart), and resolving to that member's own
            # effective declaration or one it redefines (an alias `ra` for `rack2::a` is a
            # bare name that resolves to rack2's member, not this parent's).
            if use.form != "bare" or len(use.path.segments) != 1:
                referents.append(None)
                continue
            declaration = DeclarationId(use.path.leaf.element_id)
            try:
                referent_slot = self._slots.slot_of(declaration)
            except KeyError:
                referents.append(None)
                continue
            member = member_by_slot.get(referent_slot)
            if member is None or not (
                member.effective_usage_id == declaration
                or self._slots.redefines(member.effective_usage_id, declaration)
            ):
                referents.append(None)
                continue
            referents.append(referent_slot)
        unnamed = any(occurrence.member_of_slot is None for occurrence in filed)
        if (
            referents
            and site.member_count == len(uses) == len(filed)
            and len(set(referents)) == len(referents)
            and set(referents) == members
            and not unnamed
        ):
            if self._memberships is not None:
                items = tuple(
                    (
                        use.authored_text,
                        member_by_slot[key].display_path,
                        member_by_slot[key].occurrence_id.to_wire(),
                    )
                    for use, key in zip(uses, referents, strict=True)
                    if key is not None
                )
                source = self._write_site(listed)
                self._memberships.append(
                    Membership(source, "matched", self._scope_display[parent], source, items)
                )
            return
        refused.add(SysideAdapter.element_id(listed))
        self._refuse_membership_list(
            listed, usage, str(getattr(listed, "qualified_name", None) or "<unnamed>")
        )

    def _membership_referents(self, listed: Any) -> tuple[ExactReferenceUse, ...]:
        return self._inventory.require_exact(
            self._inventory.site_for(SysideAdapter.element_id(listed))
        )

    def _refuse_membership_list(self, listed: Any, collection: Any, reference: str) -> None:
        uses = self._membership_referents(listed)
        names = [use.path.leaf.element_name for use in uses]
        written = [use.authored_text for use in uses]
        collection_name = str(getattr(collection, "name", None) or "<collection>")
        # Message text only: the collection's type names, for the form to write.
        type_names = [
            str(getattr(item, "name", None))
            for item in (getattr(collection, "types", None) or ())
            if getattr(item, "name", None) is not None
        ]
        type_name = type_names[0] if type_names else "Part"
        member = names[0] if names else "a"
        site = self._inventory.site_for(SysideAdapter.element_id(listed))
        if site.member_count is None and SysideAdapter.is_instance(listed, "PartUsage"):
            problem = f"Use bare part names in {reference}. Found {site.reference!r}. "
        else:
            problem = (
                f"{reference} lists the parts {collection_name!r} holds as its value "
                f"`({', '.join(written)})`; the generator does not read a membership list, so it "
                "would build default parts in their place. "
            )
        self._diagnose(
            ElaborationCode.SI_MULTIPLICITY_UNSUPPORTED,
            None,
            reference,
            None,
            f"{problem}Declare each member beside the "
            f"collection as a part that subsets it, `part {member} : {type_name} :> "
            f"{collection_name} {{ ... }}`. A list is accepted only on the collection's own "
            "declaration, naming exactly those parts once each by their bare names, with no "
            "copy left over",
            reference=reference,
            location=self._source_location(listed),
            reason=SiteReason.ELABORATION_MEMBERSHIP_LIST_UNREAD,
        )

    # ---- value population and precedence --------------------------------

    def _build_value_nodes(self) -> None:
        features = [
            feature
            for feature in SysideAdapter.elements_of_type(
                self._model, "Feature", include_subtypes=True
            )
            if getattr(feature, "qualified_name", None) is not None
        ]
        feature_scopes = {
            declaration_id_for(feature): self._scopes_for_owner(semantic_owner(feature))
            for feature in features
        }
        features_by_slot: dict[FeatureSlotId, list[Any]] = defaultdict(list)
        for feature in features:
            feature_id = declaration_id_for(feature)
            if feature_id not in self._elements:
                continue
            try:
                slot = self._slots.slot_of(feature_id)
            except KeyError:
                continue
            features_by_slot[slot].append(feature)

        attributes_by_slot: dict[FeatureSlotId, list[Any]] = defaultdict(list)
        for attribute in SysideAdapter.elements_of_type(self._model, "AttributeUsage"):
            if getattr(attribute, "qualified_name", None) is None:
                continue
            attribute_id = declaration_id_for(attribute)
            if not feature_scopes[attribute_id]:
                continue
            slot = self._slots.slot_of(attribute_id)
            attributes_by_slot[slot].append(attribute)

        for slot, attributes in sorted(
            attributes_by_slot.items(), key=lambda item: item[0].root_declaration.to_wire()
        ):
            roots = [
                attribute
                for attribute in attributes
                if declaration_id_for(attribute) == slot.root_declaration
            ]
            if len(roots) != 1:
                reference, location = _group_site(attributes)
                raise ElaborationInvariantError(
                    ElaborationCode.SI_REDEFINITION_INVALID,
                    f"attribute slot {slot!r} has {len(roots)} exact root declarations "
                    f"among {_group_names(attributes)}",
                    reference=reference,
                    location=location,
                )
            base = roots[0]
            writers = [
                feature
                for feature in features_by_slot[slot]
                if declaration_id_for(feature) == declaration_id_for(base)
                or getattr(feature, "feature_value_expression", None) is not None
            ]
            scopes = {
                scope
                for attribute in attributes
                for scope in feature_scopes[declaration_id_for(attribute)]
            }
            for scope in sorted(scopes, key=repr):
                writer = self._select_writer(base, writers, scope)
                self._create_value_node(
                    scope,
                    slot,
                    base,
                    writer,
                    _ValueDeclaration(
                        declaration_id=declaration_id_for(writer),
                        owner_qualified_name=str(
                            getattr(semantic_owner(writer), "qualified_name", None) or ""
                        ),
                        qualified_name=str(getattr(writer, "qualified_name", None) or ""),
                        value_site=self._value_site(base, writer, scope),
                    ),
                    resolution_scope=scope,
                )

    def _select_writer(self, base: Any, writers: list[Any], scope: ScopeId) -> Any:
        """The one writer of ``base``'s slot that wins in ``scope``; ``base`` if none reaches it."""
        base_id = declaration_id_for(base)
        precedence = writer_precedence(
            [
                slot_writer(writer, is_root=declaration_id_for(writer) == base_id)
                for writer in writers
            ],
            (),
            self._writer_scope(scope),
        )
        if not precedence.winners:
            return base
        return self._require_one_writer([winner.element for winner in precedence.winners], scope)

    def _writer_scope(self, scope: ScopeId) -> WriterScope:
        if isinstance(scope, PackageScopeId):
            return PackageWriterScope(scope.package_declaration)
        occurrence = self._occurrences.occurrence(scope)
        effective_usage_id = occurrence.effective_usage_id
        return OccurrenceWriterScope(
            effective_usage_id=effective_usage_id,
            type_closure=occurrence.type_closure,
            usage_redefines=lambda declaration: self._slots.redefines(
                effective_usage_id, declaration
            ),
            most_specific_definition=self._occurrences.most_specific_definition,
        )

    @staticmethod
    def _require_one_writer(candidates: list[Any], scope: ScopeId) -> Any:
        if len(candidates) != 1:
            reference, location = _group_site(candidates)
            raise ElaborationInvariantError(
                ElaborationCode.SI_REDEFINITION_INVALID,
                f"exact scope {scope!r} has incomparable value writers {_group_names(candidates)}",
                reference=reference,
                location=location,
                reason=SiteReason.ELABORATION_VALUE_WRITERS_INCOMPARABLE,
            )
        return candidates[0]

    def _create_value_node(
        self,
        scope: ScopeId,
        slot: FeatureSlotId,
        base: Any,
        writer: Any,
        declaration: _ValueDeclaration,
        *,
        resolution_scope: ScopeId,
    ) -> None:
        """Build the value node of ``slot`` in ``scope`` from ``writer``'s value.

        ``declaration`` gives the node's identity and rendered names; references in the
        value resolve from ``resolution_scope``.
        """
        self._value_writers[(scope, slot)] = writer
        writer_id = declaration.declaration_id
        name = str(getattr(base, "name", None) or getattr(writer, "name", None) or "value")
        display_path = self._display_path(scope, name)
        raw_expression = getattr(writer, "feature_value_expression", None)
        expression = self._without_unit_annotation(raw_expression)
        value_site = declaration.value_site
        # An enumeration value reference names a value, not another feature:
        # `:>> scope = 'CAS Scope'::shared;` has no occurrence to resolve against.
        # Reading it as a reference sends it down the alias walk, which then fails
        # with SI_OCCURRENCE_MISSING against a leaf slot that is an enum member.
        enumeration_literal = self._enumeration_literal(expression)
        literal: float | int | str | None
        if enumeration_literal is not None:
            literal = enumeration_literal
        elif expression is not None:
            literal = extract_literal_value(expression)
        else:
            literal = None
        source_file, source_line = self._source_location(writer)

        if (
            expression is not None
            and enumeration_literal is None
            and not is_literal_node(expression)
        ):
            site = self._site_for_expression(SysideAdapter.element_id(writer), raw_expression)
            if site.role is ExpressionSiteRole.ALIAS:
                node_id = NodeId(NodeKind.ATTRIBUTE, scope, slot)
                alias_node = AttrNode(
                    node_id=node_id,
                    scope=scope,
                    declaration_id=writer_id,
                    slot_id=slot,
                    display_path=display_path,
                    display_name=display_name(name),
                    declaration_qn=str(getattr(base, "qualified_name", "")),
                    value_site=value_site,
                    is_alias=True,
                    alias_shape=(
                        "part_usage"
                        if SysideAdapter.is_instance(semantic_owner(writer), "PartUsage")
                        else "part_def"
                    ),
                    source_file=source_file,
                    source_line=source_line,
                    owner_qualified_name=str(
                        getattr(semantic_owner(base), "qualified_name", None) or ""
                    ),
                )
                self._register_attr(alias_node)
                self._pending_aliases.append(
                    _PendingAlias(
                        alias_node,
                        site,
                        SysideAdapter.get_source_location(expression),
                        resolution_scope,
                    )
                )
                return
            if site.role is not ExpressionSiteRole.COMPUTED_ATTRIBUTE:
                raise ExpressionInventoryError(
                    f"value declaration {writer_id.value} was assigned consumer role "
                    f"{site.role.value}",
                    reference=site.reference,
                    location=site.location,
                )
            node_id = NodeId(NodeKind.CALCULATION, scope, slot)
            output = OutputPortId(node_id, writer_id)
            neutral_expression = extract_expression_ir(expression)
            if neutral_expression is None:
                raise ElaborationInvariantError(
                    ElaborationCode.SI_REDEFINITION_INVALID,
                    f"computed value {display_path!r} has no representable expression IR",
                    reference=display_path,
                    location=SysideAdapter.get_source_location(expression),
                )
            computed_node = CalcNode(
                node_id=node_id,
                scope=scope,
                declaration_id=writer_id,
                display_path=display_path,
                display_name=display_name(name),
                calc_def_name=name,
                calc_def_qualified_name=declaration.owner_qualified_name,
                outputs={writer_id: output},
                output_names={writer_id: display_name(name)},
                output_metadata={
                    writer_id: PortMetadata(
                        python_type="float",
                        qualified_name=declaration.qualified_name,
                    )
                },
                is_computed=True,
                expression_ir=neutral_expression,
                compilability=Compilability.FULLY_COMPILABLE,
                source_file=source_file,
                source_line=source_line,
            )
            self._graph.calcs[node_id] = computed_node
            self._computed[(scope, slot)] = computed_node
            self._pending_expressions.append(
                _PendingExpression(
                    computed_node,
                    site,
                    SysideAdapter.get_source_location(expression),
                    resolution_scope,
                )
            )
            return

        node_id = NodeId(NodeKind.ATTRIBUTE, scope, slot)
        attr_node = AttrNode(
            node_id=node_id,
            scope=scope,
            declaration_id=writer_id,
            slot_id=slot,
            display_path=display_path,
            display_name=display_name(name),
            declaration_qn=str(getattr(base, "qualified_name", "")),
            value=literal,
            value_site=value_site if expression is not None else ValueSite.NONE,
            source_file=source_file,
            source_line=source_line,
            owner_qualified_name=str(getattr(semantic_owner(base), "qualified_name", None) or ""),
        )
        self._register_attr(attr_node)

    @staticmethod
    def _without_unit_annotation(expression: Any) -> Any:
        """Apply the unit-annotation rule to a syside AST, refusing typed if it is malformed.

        The rule and both of its spellings live in ``extraction/unit_annotation``; this is
        the elaborator saying how it refuses. Unwrapping here rather than at each downstream
        test is what keeps it one rule instead of a second special case beside
        ``_enumeration_literal``.
        """
        return unit_annotated_value(expression)

    @staticmethod
    def _enumeration_literal(expression: Any) -> str | None:
        """The qualified name of the enumeration value a reference names, if it names one."""
        if expression is None or not SysideAdapter.is_instance(
            expression, "FeatureReferenceExpression"
        ):
            return None
        referent = getattr(expression, "referent", None)
        if referent is None or not SysideAdapter.is_instance(
            getattr(referent, "owner", None), "EnumerationDefinition"
        ):
            return None
        # Identity gate, not a value read: an enumeration member without a
        # reload-stable declaration identity cannot enter the graph, and
        # declaration_id_for raises rather than inventing one.
        declaration_id_for(referent)
        return str(referent.qualified_name)

    @staticmethod
    def _is_reference_expression(expression: Any) -> bool:
        return SysideAdapter.is_instance(
            expression, "FeatureChainExpression"
        ) or SysideAdapter.is_instance(expression, "FeatureReferenceExpression")

    def _value_site(self, base: Any, writer: Any, scope: ScopeId) -> ValueSite:
        owner = semantic_owner(writer)
        if isinstance(scope, OccurrenceId) and SysideAdapter.is_instance(owner, "PartUsage"):
            return ValueSite.OCCURRENCE_OVERRIDE
        if declaration_id_for(writer) != declaration_id_for(base):
            return ValueSite.SPECIALIZED_DEF
        return ValueSite.DEFINITION_DEFAULT

    def _register_attr(self, node: AttrNode) -> None:
        key = (node.scope, node.slot_id)
        existing = self._attrs.get(key)
        if existing is not None and existing.node_id != node.node_id:
            raise ValueError(f"duplicate exact attribute slot {key!r}")
        self._attrs[key] = node
        self._graph.attrs[node.node_id] = node

    def _apply_dotted_redefinitions(self) -> dict[NodeId, list[_DottedWriter]]:
        """Apply dotted overrides and retain the original target sets for reconciliation.

        Every dotted writer of a target is collected before any is applied, so document
        order decides nothing (design D2).
        """
        reaching: dict[NodeId, list[_DottedWriter]] = defaultdict(list)
        seen: set[tuple[NodeId, UUID, ScopeId]] = set()
        for feature in SysideAdapter.elements_of_type(
            self._model, "Feature", include_subtypes=True
        ):
            if not is_dotted_value_redefinition(feature):
                continue
            if SysideAdapter.element_id(feature) in self._membership_dotted:
                continue
            owner = semantic_owner(feature)
            for relationship in getattr(feature, "owned_redefinitions", ()) or ():
                redefined = getattr(relationship, "redefined_feature", None)
                if redefined is None or not relationship_has_path(redefined):
                    continue
                # Total by construction: the factory raises on the first segment it
                # cannot materialize rather than returning the steps that happened to
                # resolve, so a deep override can never be applied to a shorter path
                # than the one that was written.
                path = exact_path_from_relationship(redefined)
                for scope in self._scopes_for_owner(owner):
                    try:
                        edges = self._resolve_semantic_reference(
                            path,
                            scope,
                            plural=True,
                            no_prefix=False,
                        )
                    except _ReferenceResolutionError as error:
                        self._refused_dotted.add(SysideAdapter.element_id(feature))
                        self._diagnose(
                            ElaborationCode.OVERRIDE_TARGET_MISSING,
                            None,
                            self._scope_display[scope],
                            None,
                            error.detail,
                            location=SysideAdapter.get_source_location(feature),
                            reason=SiteReason.ELABORATION_DEEP_OVERRIDE_TARGET_MISSING,
                        )
                        continue
                    if not all(isinstance(edge, NodeRef) for edge in edges):
                        self._refused_dotted.add(SysideAdapter.element_id(feature))
                        self._diagnose(
                            ElaborationCode.OVERRIDE_TARGET_MISSING,
                            None,
                            self._scope_display[scope],
                            None,
                            "deep literal override does not target an attribute node",
                            location=SysideAdapter.get_source_location(feature),
                            reason=SiteReason.ELABORATION_DEEP_OVERRIDE_TARGET_COMPUTED,
                        )
                        continue
                    for edge in edges:
                        if not isinstance(edge, NodeRef):
                            raise AssertionError(
                                "deep literal target kind changed after validation"
                            )
                        node = self._graph.attrs.get(edge.target)
                        if node is None:
                            raise RuntimeError("literal override targets a computed value")
                        key = (node.node_id, SysideAdapter.element_id(feature), scope)
                        if key not in seen:
                            seen.add(key)
                            reaching[node.node_id].append(_DottedWriter(feature, scope, path))
        for node_id in sorted(reaching, key=lambda item: item.to_wire()):
            self._apply_dotted_writers(self._graph.attrs[node_id], reaching[node_id])
        return reaching

    def _write_site(self, feature: Any) -> WriteSite:
        owner = semantic_owner(feature)
        name = getattr(feature, "qualified_name", None)
        dotted = name is None
        if dotted:
            name = dotted_name(feature)
        return WriteSite(
            *self._source_location(feature),
            str(owner.qualified_name),
            str(name),
            dotted,
            SysideAdapter.element_id(feature),
        )

    def _audit_dotted_targets(self, dotted: dict[NodeId, list[_DottedWriter]]) -> None:
        """Reconstruct the required target slots before trusting the application list.

        Look up address scopes directly. Filtering those scopes through existing
        nodes would conceal a missing member of an array. The resolved address and
        occurrence index remain shared with the normal reference resolver.
        """
        expected: dict[tuple[NodeId, UUID, ScopeId], Any] = {}
        for uid, feature in self._dotted_sources.items():
            if uid in self._membership_dotted:
                continue
            scopes, reason = self._attachment(semantic_owner(feature))
            if not scopes:
                if self._writes is not None and reason == "owner_has_no_occurrences":
                    self._writes.append(AttributeWrite(self._write_site(feature), "inactive"))
                continue
            for relationship in getattr(feature, "owned_redefinitions", ()) or ():
                endpoint = getattr(relationship, "redefined_feature", None)
                if endpoint is None or not relationship_has_path(endpoint):
                    continue
                ref = self._exact_reference(exact_path_from_relationship(endpoint))
                leaf = self._elements[ref.leaf_id]
                slot = self._slots.slot_of(ref.leaf_id)
                address, offset = self._reference_address(ref, leaf)
                for owner in scopes:
                    targets = self._occurrences.resolve_address(
                        address,
                        self._domain_for_address(address, owner, explicit=True),
                        plural=True,
                        written_from=offset,
                    )
                    if not targets:
                        self._unaccounted_value(owner, leaf, feature, "no dotted target")
                    for scope in targets:
                        expected[NodeId(NodeKind.ATTRIBUTE, scope, slot), uid, owner] = feature

        for target, rows in dotted.items():
            for row in rows:
                key = (target, SysideAdapter.element_id(row.feature), row.owner_scope)
                if expected.pop(key, None) is None:
                    self._unaccounted_value(
                        target.scope,
                        self._elements[self._exact_reference(row.path).leaf_id],
                        row.feature,
                        "extra dotted target",
                    )
        for (target, _, _), feature in expected.items():
            slot = cast(FeatureSlotId, target.declaration)
            self._unaccounted_value(
                target.scope,
                self._elements[slot.root_declaration],
                feature,
                "missing dotted target",
            )

    def _audit_value_writers(self, dotted: dict[NodeId, list[_DottedWriter]]) -> None:
        """Reconcile authored attribute writes against the completed occurrence graph.

        Start at source declarations, not the node or selected-writer dictionaries.
        In particular, the disappearance of a whole slot must still leave a check.
        Resolve precedence once over all attached writes, including the targets
        recorded before the dotted pass changed any node. Only the winner supplies
        a value. Every other attached write is accounted for by that same winner.
        """
        self._audit_dotted_targets(dotted)
        candidates: dict[tuple[ScopeId, FeatureSlotId], list[Any]] = defaultdict(list)
        for declaration, feature in self._elements.items():
            if getattr(feature, "feature_value_expression", None) is None:
                continue
            try:
                slot = self._slots.slot_of(declaration)
            except KeyError:
                continue
            base = self._elements.get(slot.root_declaration)
            if base is None or not SysideAdapter.is_instance(base, "AttributeUsage"):
                continue
            scopes, reason = self._attachment(semantic_owner(feature))
            if self._writes is not None and reason == "owner_has_no_occurrences":
                self._writes.append(AttributeWrite(self._write_site(feature), "inactive"))
            for scope in scopes:
                candidates[scope, slot].append(feature)
        for target in dotted:
            if isinstance(target.declaration, FeatureSlotId):
                candidates.setdefault((target.scope, target.declaration), [])

        aliases = {pending.node.node_id: pending.site for pending in self._pending_aliases}
        computed = {pending.consumer.node_id: pending.site for pending in self._pending_expressions}
        for (scope, slot), features in candidates.items():
            target = NodeId(NodeKind.ATTRIBUTE, scope, slot)
            base = self._elements[slot.root_declaration]
            if getattr(base, "feature_value_expression", None) is None:
                features.append(base)
            writers = [
                slot_writer(feature, is_root=declaration_id_for(feature) == slot.root_declaration)
                for feature in features
            ]
            overrides = [slot_writer(d.feature, is_root=False) for d in dotted.get(target, ())]
            result = writer_precedence(writers, overrides, self._writer_scope(scope))
            if len(result.winners) != 1:
                self._unaccounted_value(scope, base, base, "no unique winner")
            winner = result.winners[0].element
            writer = self._value_writers.get((scope, slot))
            if writer is None or SysideAdapter.element_id(writer) != SysideAdapter.element_id(
                winner
            ):
                self._unaccounted_value(scope, base, winner, "wrong or missing writer")
            raw = getattr(winner, "feature_value_expression", None)
            expression = self._without_unit_annotation(raw)
            literal: float | int | str | None = self._enumeration_literal(expression)
            attr = self._graph.attrs.get(target)
            calc_id = NodeId(NodeKind.CALCULATION, scope, slot)
            calc = self._graph.calcs.get(calc_id)
            if self._writes is not None:
                selected = self._write_site(winner)
                counted = (scope, slot) in self._occurrences.count_writers()
                for candidate in (*writers, *overrides):
                    source = candidate.element
                    if getattr(source, "feature_value_expression", None) is None:
                        continue
                    active = SysideAdapter.element_id(source) == SysideAdapter.element_id(winner)
                    self._writes.append(
                        AttributeWrite(
                            self._write_site(source),
                            "effective" if active else "superseded",
                            calc_id if calc is not None else target,
                            selected,
                            counted,
                        )
                    )
            if expression is None or literal is not None or is_literal_node(expression):
                if literal is None and expression is not None:
                    literal = extract_literal_value(expression)
                if (
                    attr is None
                    or attr.is_alias
                    or calc is not None
                    or type(attr.value) is not type(literal)
                    or attr.value != literal
                ):
                    self._unaccounted_value(scope, base, winner, "literal does not match")
                continue
            site = self._site_for_expression(SysideAdapter.element_id(winner), raw)
            if site.role is ExpressionSiteRole.ALIAS:
                if (
                    attr is None
                    or not attr.is_alias
                    or attr.alias_target is None
                    or calc is not None
                    or aliases.get(target) != site
                ):
                    self._unaccounted_value(scope, base, winner, "missing alias or reference")
            elif (
                calc is None
                or not calc.is_computed
                or attr is not None
                or computed.get(calc_id) != site
                or calc.expression_ir is None
                or calc.expression_ir != extract_expression_ir(expression)
            ):
                self._unaccounted_value(scope, base, winner, "computed expression does not match")

    def _unaccounted_value(self, scope: ScopeId, base: Any, writer: Any, detail: str) -> None:
        path = self._display_path(scope, str(getattr(base, "name", None) or "value"))
        raise ElaborationInvariantError(
            ElaborationCode.SI_INTERNAL_DEFECT,
            f"unaccounted value at {path!r} from {self._writer_description(writer)} ({detail})",
            reference=path,
            location=self._source_location(writer),
        )

    def _check_count_writers(self) -> None:
        """Refuse a count read from another writer than its bound attribute's value.

        The count reader and the value builder pick writers by one precedence function,
        but the count reader finds a dotted override's target by its own walk (design D3).
        A difference means the generator disagrees with itself.
        """
        for (scope, slot), counted in sorted(
            self._occurrences.count_writers().items(),
            key=lambda item: (repr(item[0][0]), item[0][1].root_declaration.to_wire()),
        ):
            valued = self._value_writers.get((scope, slot))
            if valued is None:
                continue
            counted_id = SysideAdapter.element_id(counted)
            if counted_id in self._refused_dotted:
                continue
            if counted_id == SysideAdapter.element_id(valued):
                continue
            self._diagnose(
                ElaborationCode.SI_INTERNAL_DEFECT,
                None,
                self._scope_display[scope],
                None,
                f"a count in {self._scope_display[scope]!r} was read from "
                f"{self._writer_description(counted)}, but its bound attribute's value comes "
                f"from {self._writer_description(valued)}; the generator disagrees with "
                "itself about which writer sets this value",
                reference=self._writer_description(valued),
                location=self._source_location(counted),
                reason=SiteReason.ELABORATION_COUNT_WRITER_DISAGREES,
            )

    def _writer_description(self, writer: Any) -> str:
        """Name one value writer for a message: its qualified name, or where a dotted one is."""
        qualified_name = getattr(writer, "qualified_name", None)
        if qualified_name is not None:
            return str(qualified_name)
        owner = str(getattr(semantic_owner(writer), "qualified_name", None) or "<unnamed>")
        return f"the dotted override in {owner} at line {self._source_location(writer)[1]}"

    def _apply_dotted_writers(self, node: AttrNode, dotted: list[_DottedWriter]) -> None:
        """Give one value node its dotted override's value, or refuse two override writers."""
        writer = self._value_writers[(node.scope, node.slot_id)]
        precedence = writer_precedence(
            [
                slot_writer(
                    writer,
                    is_root=declaration_id_for(writer) == node.slot_id.root_declaration,
                )
            ],
            [slot_writer(item.feature, is_root=False) for item in dotted],
            self._writer_scope(node.scope),
        )
        if precedence.conflict is not None:
            self._refused_dotted.update(SysideAdapter.element_id(item.feature) for item in dotted)
            sites = sorted(self._writer_description(item.element) for item in precedence.conflict)
            self._diagnose(
                ElaborationCode.SI_REDEFINITION_INVALID,
                node.node_id,
                node.display_path,
                node.display_name,
                f"value {node.display_path!r} has more than one override writer "
                f"({', '.join(sites)}); the generator does not order a dotted override "
                "against another override of the same value. Write the value once: keep "
                "one override, as a dotted override or as a nested block, and remove the "
                "others",
                reference=node.declaration_qn,
                location=min(self._source_location(item.feature) for item in dotted),
                reason=SiteReason.ELABORATION_DEEP_OVERRIDE_WRITERS_INCOMPARABLE,
            )
            return
        (applied,) = dotted
        expression = getattr(applied.feature, "feature_value_expression", None)
        # Mutating an alias would leave its old reference queued for resolution.
        # Rebuild those nodes via the same path as an expression override.
        if is_literal_node(expression) and not node.is_alias:
            node.value = extract_literal_value(expression)
            node.value_site = ValueSite.OCCURRENCE_OVERRIDE
            self._value_writers[(node.scope, node.slot_id)] = applied.feature
            return
        # Replace the target's node with the node its block form would build. Nothing has
        # read the target node yet (design invariant 8): aliases, computed expressions and
        # bindings all resolve later, by key.
        del self._attrs[(node.scope, node.slot_id)]
        del self._graph.attrs[node.node_id]
        if node.is_alias:
            self._pending_aliases = [
                pending for pending in self._pending_aliases if pending.node is not node
            ]
        base = self._elements[node.slot_id.root_declaration]
        owner_qualified_name = "::".join(
            (
                str(getattr(semantic_owner(applied.feature), "qualified_name", None) or ""),
                applied.path.root.element_name,
                *applied.path.resolved_member_names[:-1],
            )
        )
        self._create_value_node(
            node.scope,
            node.slot_id,
            base,
            applied.feature,
            _ValueDeclaration(
                declaration_id=node.declaration_id,
                owner_qualified_name=owner_qualified_name,
                qualified_name=f"{owner_qualified_name}::{node.display_name}",
                value_site=ValueSite.OCCURRENCE_OVERRIDE,
            ),
            resolution_scope=applied.owner_scope,
        )

    # ---- calculation and constraint population ---------------------------

    def _build_calculation_nodes(self) -> None:
        usages = list(SysideAdapter.elements_of_type(self._model, "CalculationUsage"))
        scopes_by_usage = {
            declaration_id_for(usage): self._scopes_for_owner(semantic_owner(usage))
            for usage in usages
        }
        usages_by_slot: dict[FeatureSlotId, list[Any]] = defaultdict(list)
        for usage in usages:
            usages_by_slot[self._slots.slot_of(declaration_id_for(usage))].append(usage)

        selected: list[tuple[Any, ScopeId, list[Any]]] = []
        refused_results: set[UUID] = set()
        for slot, alternatives in usages_by_slot.items():
            roots = [
                usage
                for usage in alternatives
                if declaration_id_for(usage) == slot.root_declaration
            ]
            if len(roots) != 1:
                reference, location = _group_site(alternatives)
                raise ElaborationInvariantError(
                    ElaborationCode.SI_REDEFINITION_INVALID,
                    f"calculation slot {slot!r} has {len(roots)} exact root declarations "
                    f"among {_group_names(alternatives)}",
                    reference=reference,
                    location=location,
                )
            base = roots[0]
            scopes = {
                scope
                for usage in alternatives
                for scope in scopes_by_usage[declaration_id_for(usage)]
            }
            for scope in scopes:
                applicable = [
                    usage
                    for usage in alternatives
                    if scope in scopes_by_usage[declaration_id_for(usage)]
                ]
                selected.append((self._select_writer(base, alternatives, scope), scope, applicable))

        for usage, scope, applicable in sorted(
            selected,
            key=lambda item: (repr(item[1]), declaration_id_for(item[0]).to_wire()),
        ):
            usage_id = declaration_id_for(usage)
            definition = self._typed_definition(usage, "CalculationDefinition")
            definition_id = declaration_id_for(definition)
            node_id = NodeId(NodeKind.CALCULATION, scope, usage_id)
            calc_data = self._calc_defs.get(definition_id)
            compilation = self._compilation_results.get(definition_id)
            if calc_data is None or compilation is None:
                raise ElaborationInvariantError(
                    ElaborationCode.SI_EDGE_DANGLING,
                    f"calculation definition {definition_id.to_wire()} has no exact payload",
                    reason=SiteReason.ELABORATION_CALC_DEF_PAYLOAD_MISSING,
                )
            outputs, output_names, output_metadata = self._output_ports(
                node_id, definition, calc_data
            )
            name = str(getattr(usage, "name", None) or "calculation")
            definition_qn = str(getattr(definition, "qualified_name", None) or "")
            node = CalcNode(
                node_id=node_id,
                scope=scope,
                declaration_id=usage_id,
                display_path=self._display_path(scope, name),
                display_name=display_name(name),
                calc_def_name=str(getattr(definition, "name", None) or ""),
                calc_def_qualified_name=definition_qn,
                outputs=outputs,
                output_names=output_names,
                output_metadata=output_metadata,
                compilability=compilation.overall_compilability,
                auto_impl_context=self._calculation_auto_impl_context(compilation),
                doc_comment=calc_data.doc_comment,
                calc_expressions=tuple(calc_data.calc_expressions),
                calculation_definition_id=definition_id,
                compilation_definition_id=DeclarationId(compilation.definition_id),
                compiled_output_ids=tuple(
                    DeclarationId(item) for item in compilation.declared_output_ids
                ),
                source_file=str(calc_data.source_file),
                source_line=calc_data.source_line,
            )
            self._graph.calcs[node_id] = node
            for declaration in applicable:
                declaration_id = declaration_id_for(declaration)
                self._calcs[(scope, declaration_id)] = node
                owner_address = build_containment_address(declaration, self._slots)
                for output_id, port_id in outputs.items():
                    record = _CalculationOutputProducer(
                        output_declaration_id=output_id,
                        calculation_usage_id=declaration_id,
                        effective_usage_id=usage_id,
                        calculation_definition_id=definition_id,
                        owner_address=owner_address,
                        scope=scope,
                        node_id=node_id,
                        port_id=port_id,
                    )
                    bucket = self._calculation_output_producers[output_id]
                    full_key = (
                        record.calculation_usage_id,
                        record.scope,
                        record.node_id,
                        record.port_id,
                        record.effective_usage_id,
                    )
                    if any(
                        (
                            item.calculation_usage_id,
                            item.scope,
                            item.node_id,
                            item.port_id,
                            item.effective_usage_id,
                        )
                        == full_key
                        for item in bucket
                    ):
                        producer_reference, producer_location = authored_site(usage)
                        raise ElaborationInvariantError(
                            ElaborationCode.SI_REDEFINITION_INVALID,
                            "duplicate exact calculation-output producer record on "
                            f"{producer_reference or record.calculation_usage_id.to_wire()}",
                            reference=producer_reference,
                            location=producer_location,
                        )
                    bucket.append(record)
            if self._refuse_own_result_expression(applicable, node, refused_results):
                continue
            self._collect_bound_members(usage, definition, node)
            self._collect_unbound_calculation_formals(definition, node)

    def _refuse_own_result_expression(
        self, family: list[Any], node: CalcNode, refused: set[UUID]
    ) -> bool:
        """Refuse a calc usage that owns its own result expression (design D7).

        ``calc m : Twice { in v = x; v * 3.0 }`` gives ``m`` a second result beside its
        definition's ``return``, and SysIDE drops ``m``'s inputs from the member view the
        bound-member loop reads, so building it would lose ``in v = x``. Checked on every
        declaration of the usage's redefinition family that reaches this scope.
        """
        owning = [
            declaration
            for declaration in family
            if (expression := getattr(declaration, "result_expression", None)) is not None
            and (owner := getattr(expression, "owner", None)) is not None
            and SysideAdapter.element_id(owner) == SysideAdapter.element_id(declaration)
        ]
        if not owning:
            return False
        declaration = min(owning, key=lambda item: declaration_id_for(item).to_wire())
        if SysideAdapter.element_id(declaration) not in refused:
            refused.add(SysideAdapter.element_id(declaration))
            reference = str(getattr(declaration, "qualified_name", None) or node.display_path)
            self._diagnose(
                ElaborationCode.SI_EXPRESSION_SOURCE_UNSUPPORTED,
                node.node_id,
                node.display_path,
                None,
                f"calc usage {reference} has its own result expression beside the result of "
                f"its definition {node.calc_def_qualified_name}; the generator does not "
                "build a calc usage with its own result expression. Put the expression in a "
                "calc def and type the usage by it",
                reference=reference,
                location=self._source_location(declaration),
                reason=SiteReason.ELABORATION_CALC_USAGE_RESULT_EXPRESSION,
            )
        return True

    def _build_constraint_nodes(self) -> None:
        for usage in SysideAdapter.elements_of_type(
            self._model, "ConstraintUsage", include_subtypes=True
        ):
            association = self._constraint_association(usage)
            usage_id = association.usage_id
            definition = self._typed_definition(usage, "ConstraintDefinition", required=False)
            scopes, cause = self._attachment(semantic_owner(usage))
            record = self._mint_constraint_usage_record(
                usage, definition, association, cause, len(scopes)
            )
            self._graph.constraint_usages[usage_id] = record
            for scope in scopes:
                node_id = NodeId(NodeKind.CONSTRAINT, scope, usage_id)
                name = str(getattr(usage, "name", None) or "constraint")
                metadata = self._constraint_metadata(usage, definition, association)
                node = ConstraintNode(
                    node_id=node_id,
                    scope=scope,
                    declaration_id=usage_id,
                    display_path=self._display_path(scope, name),
                    display_name=display_name(name),
                    constraint_def_name=str(getattr(definition, "name", None) or ""),
                    **metadata,
                )
                self._graph.constraints[node_id] = node
                if association.decision.eligibility is Eligibility.BLOCK:
                    reasons = _render_block_reasons(association.decision.diagnostics)
                    self._diagnose(
                        ElaborationCode.SI_CONSTRAINT_BLOCKED,
                        node.node_id,
                        node.display_path,
                        None,
                        f"constraint profile blocked execution: {reasons}",
                        reason=SiteReason.CONSTRAINT_PROFILE_BLOCKED,
                    )
                self._collect_bound_members(usage, definition, node)
                if definition is not None and node.source_form == "definition_typed":
                    self._collect_unbound_constraint_formals(definition, node)
                if node.source_form in ("inline", "requirement_constraint"):
                    predicate_expression = getattr(usage, "result_expression", None)
                    if predicate_expression is not None:
                        self._pending_expressions.append(
                            _PendingExpression(
                                node,
                                self._site_for_expression(
                                    declaration_id_for(usage).value,
                                    predicate_expression,
                                ),
                                SysideAdapter.get_source_location(predicate_expression),
                                node.scope,
                            )
                        )
        self._assert_minting_totality()
        self._halt_on_error_dispositions()

    # ---- the usage tier ---------------------------------------------------

    def _mint_constraint_usage_record(
        self,
        usage: Any,
        definition: Any | None,
        association: _ConstraintAssociation,
        cause: str | None,
        occurrence_count: int,
    ) -> ConstraintUsageRecord:
        """One domain member for one authored usage, minted before expansion.

        The form gate runs first and the record is built from identity metadata alone,
        so a usage that reaches no instance still gets a visible carrier however its
        predicate would behave if walked. Only an *asserted* non-reaching usage is
        classified any further, because an asserted gate that cannot be understood is a
        real failure — and even then the failure arrives as this record's disposition
        rather than as a bare error that leaves every other usage without a carrier.

        The same rule governs an unreadable ``@inapplicable:`` marker: it is reported, not
        raised, and becomes this record's error-grade disposition. Invariant 5 admits no
        exception, so nothing on this path may take the model's whole domain down.
        """
        source_form = self._constraint_source_form(usage)
        owner = semantic_owner(usage)
        owner_kind = self._owner_kind(owner)
        source_file, source_line = self._source_location(usage)
        name = str(getattr(usage, "name", None) or "constraint")
        usage_qn = str(getattr(usage, "qualified_name", None) or "<anonymous>")
        annotation = self._read_annotation(usage)
        if annotation.defect is not None:
            # A marker the author wrote but this cannot read. The usage's coverage role is
            # unknowable until the annotation is fixed, so it gets the error-grade
            # disposition the design built for exactly that, and the completeness gate
            # converts it into a named halt.
            disposition = self._disposition(
                "non_reaching",
                "classification_incomplete",
                source_form,
                f"{usage_qn} {annotation.defect}",
            )
        else:
            disposition = self._usage_disposition(
                usage, definition, association, source_form, owner_kind, cause
            )
        return ConstraintUsageRecord(
            declaration_id=association.usage_id,
            usage_qualified_name=str(getattr(usage, "qualified_name", None) or "<anonymous>"),
            display_name=display_name(name),
            source_form=source_form,
            owner_kind=owner_kind,
            owner_qualified_name=str(getattr(owner, "qualified_name", None) or ""),
            membership_kind=self._membership_kind(usage),
            is_negated=bool(getattr(usage, "is_negated", False)),
            source_file=source_file,
            source_line=source_line,
            disposition=disposition,
            occurrence_count=occurrence_count,
            definition_qualified_name=(
                str(getattr(definition, "qualified_name", None) or "")
                if source_form == "definition_typed"
                else None
            ),
            inapplicability=annotation.inapplicability,
        )

    @staticmethod
    def _read_annotation(usage: Any) -> _AnnotationRead:
        """Read an ``@inapplicable: <reason>`` decision off the usage's documentation.

        Read once, here, and recorded on the record — so it travels in the graph and the
        snapshot and no downstream route re-reads the source.

        **It reports a malformed marker; it never raises.** Invariant 5 says minting never
        raises for any form, because a raise during minting leaves *no* usage in the model
        with a disposition — the absence-not-disposition failure this whole item exists to
        end, reached by an authoring typo in one doc comment. The strictness the design
        asks for is preserved and is stronger for being per-usage: the caller turns a
        defect into an error-grade disposition on this record, and the completeness gate
        turns that into a named halt while every other carrier survives.

        The seam is the joined documentation, not "the doc comment": the extractor
        collects every ``Comment`` owned member, trims each body, and joins the survivors
        with newlines (``extraction/extractor.py:803-814``). ``strip("*")`` means a
        ``doc /* … */`` body arrives already trimmed, so "first line" means the first line
        of the join.
        """
        bodies = [
            trimmed
            for member in (getattr(usage, "owned_members", None) or ())
            if SysideAdapter.is_instance(member, "Comment")
            and (raw := getattr(member, "body", None))
            and (trimmed := str(raw).strip().strip("*").strip())
        ]
        if not bodies:
            return _AnnotationRead(None, None)
        lines = "\n".join(bodies).split("\n")
        for later in lines[1:]:
            if later.strip().startswith(_INAPPLICABLE_MARKER):
                return _AnnotationRead(
                    None,
                    f"carries {_INAPPLICABLE_MARKER!r} on a later documentation line; it is "
                    "only read on the first line of the joined documentation",
                )
        first = lines[0].strip()
        if not first.startswith(_INAPPLICABLE_MARKER):
            return _AnnotationRead(None, None)
        reason = first[len(_INAPPLICABLE_MARKER) :]
        if not reason.startswith(":") or not reason[1:].strip():
            return _AnnotationRead(
                None,
                f"has a malformed inapplicability annotation {first!r}; the shape is "
                f"'{_INAPPLICABLE_MARKER}: <reason>'",
            )
        return _AnnotationRead(Inapplicability(reason=reason[1:].strip()), None)

    def _usage_disposition(
        self,
        usage: Any,
        definition: Any | None,
        association: _ConstraintAssociation,
        source_form: str,
        owner_kind: str,
        cause: str | None,
    ) -> UsageDisposition:
        """The ordered precedence rule: form gate, then expansion cause, then profile.

        The causes co-fire — a ``satisfy`` owned by a ``calc def`` matches both the form
        gate and the unattachable-owner rule — so this evaluates in a fixed order and
        stops at the first match. Exactly one disposition comes out, every run.
        """
        usage_qn = str(getattr(usage, "qualified_name", None) or "<anonymous>")
        if source_form == "satisfy_reference":
            return self._disposition(
                "excluded",
                "out_of_scope_satisfy",
                source_form,
                f"{usage_qn} is a satisfy reference, outside the executable scope",
            )
        if owner_kind == "requirement_def":
            return self._disposition(
                "excluded",
                "out_of_profile_owner",
                source_form,
                f"{usage_qn} is owned by the requirement definition "
                f"{semantic_owner(usage).qualified_name}, outside the executable profile",
            )
        if cause is not None:
            reason = self._non_reaching_reason(usage, definition, association, source_form, cause)
            return self._disposition(
                "non_reaching",
                reason,
                source_form,
                f"{usage_qn} reaches no instance: {reason}",
            )
        eligibility = association.decision.eligibility
        kind, reason = _ELIGIBILITY_DISPOSITIONS[eligibility]
        return self._disposition(
            kind, reason, source_form, f"{usage_qn} profile eligibility {eligibility.value}"
        )

    def _non_reaching_reason(
        self,
        usage: Any,
        definition: Any | None,
        association: _ConstraintAssociation,
        source_form: str,
        cause: str,
    ) -> str:
        """The expansion cause, unless an asserted usage cannot be classified at all.

        Classification is attempted only for asserted forms. For every other form the
        mint stops at the gate, which is what makes minting non-raising: the predicate
        walk and the definition cross-check are the only two paths that can fail here, and
        neither runs. (The other way a usage can fail to classify is an unreadable
        ``@inapplicable:`` marker; the mint site handles that one before this is reached,
        and by the same rule — a disposition, never a raise.)
        """
        if source_form not in ASSERTED_SOURCE_FORMS:
            return cause
        try:
            self._constraint_metadata(usage, definition, association)
        except ElaborationInvariantError:
            return "classification_incomplete"
        return cause

    @staticmethod
    def _disposition(kind: str, reason: str, source_form: str, detail: str) -> UsageDisposition:
        return UsageDisposition(
            kind=kind,
            reason=reason,
            severity=expected_severity(reason, source_form),
            detail=detail,
        )

    def _assert_minting_totality(
        self, decisions: dict[DeclarationId, ConstraintUsageRecord] | None = None
    ) -> None:
        """Invariant 1: the domain is the pre-expansion sweep, member for member.

        Asserted here because this is the one place both are in scope. The sweep behind
        ``_constraint_associations`` is already proven equal to the profile's decision
        inventory in both directions (``_index_constraint_associations``), so a member
        missing here is a minting defect and nothing else.
        """
        swept = {association.usage_id for association in self._constraint_associations.values()}
        minted = set(self._graph.constraint_usages)
        changed = sorted(
            key.to_wire()
            for key, record in (decisions or {}).items()
            if record != self._graph.constraint_usages.get(key)
        )
        if swept != minted or changed:
            missing = sorted(item.to_wire() for item in swept - minted)
            unknown = sorted(item.to_wire() for item in minted - swept)
            raise ElaborationInvariantError(
                ElaborationCode.SI_CONSTRAINT_INCOMPLETE,
                "constraint usage domain incomplete: the minted domain disagrees with the "
                f"pre-expansion sweep: unminted={missing}, unswept={unknown}, changed={changed}",
            )

    def _halt_on_error_dispositions(self) -> None:
        """Every error-grade disposition becomes a named halt, one diagnostic per usage.

        Raised as graph diagnostics rather than as an immediate exception so that every
        *other* usage in the model still carries a visible record when one fires — the
        whole point of moving the mint upstream. Strict elaboration turns the diagnostics
        into the halt.

        Two causes reach error grade and they get different codes, because a reader acts on
        them differently. An unattachable owner is invariant 9's structural authoring error:
        nothing could ever run this gate, so the diagnostic names the usage *and* the
        missing attachment. A classification that could not complete is a defect in what
        the author wrote about the usage rather than in where they put it, so it reports
        what it could not read.
        """
        for record in self._graph.constraint_usages.values():
            if record.disposition.severity != "error":
                continue
            if record.disposition.reason == "classification_incomplete":
                self._diagnose(
                    ElaborationCode.SI_CONSTRAINT_INCOMPLETE,
                    None,
                    record.usage_qualified_name,
                    None,
                    f"constraint usage domain incomplete: {record.usage_qualified_name} "
                    f"({record.declaration_id.to_wire()}) cannot be classified: "
                    f"{record.disposition.detail}",
                    reference=record.usage_qualified_name,
                    location=(record.source_file, record.source_line),
                )
                continue
            self._diagnose(
                ElaborationCode.SI_CONSTRAINT_UNATTACHED,
                None,
                record.usage_qualified_name,
                None,
                f"constraint {record.usage_qualified_name} "
                f"({record.declaration_id.to_wire()}) is asserted "
                f"({record.source_form}) but its owner "
                f"{record.owner_qualified_name or '<none>'} ({record.owner_kind}) provides no "
                f"attachment: {record.disposition.reason}",
                reference=record.usage_qualified_name,
                location=(record.source_file, record.source_line),
                reason=SiteReason.ELABORATION_ASSERTED_CONSTRAINT_UNATTACHED,
            )

    @staticmethod
    def _constraint_source_form(usage: Any) -> str:
        """Which of the six authored shapes this usage is, from membership and type alone.

        Total and non-raising by construction — every branch is a type or membership
        test — which is what lets it run over usages that never reached an instance.
        """
        membership = getattr(usage, "owning_feature_membership", None)
        if SysideAdapter.is_instance(membership, "RequirementConstraintMembership"):
            return "requirement_constraint"
        if SysideAdapter.is_instance(usage, "AssertConstraintUsage"):
            asserted = getattr(usage, "asserted_constraint", None)
            if asserted is not usage:
                return "named_usage_reference"
            if getattr(usage, "result_expression", None) is None:
                return "definition_typed"
            return "inline"
        if SysideAdapter.is_instance(usage, "SatisfyRequirementUsage"):
            return "satisfy_reference"
        return "plain_usage"

    @staticmethod
    def _membership_kind(usage: Any) -> str | None:
        membership = getattr(usage, "owning_feature_membership", None)
        if not SysideAdapter.is_instance(membership, "RequirementConstraintMembership"):
            return None
        raw_kind = getattr(membership, "kind", None)
        return str(getattr(raw_kind, "name", raw_kind)).lower()

    @staticmethod
    def _typed_definition(usage: Any, type_name: str, *, required: bool = True) -> Any | None:
        candidates = [
            target
            for relationship, target in (getattr(usage, "heritage", None) or ())
            if SysideAdapter.is_instance(relationship, "FeatureTyping")
            and SysideAdapter.is_instance(target, type_name)
            and getattr(target, "qualified_name", None) is not None
        ]
        if len(candidates) > 1 or (required and not candidates):
            name = (
                getattr(usage, "qualified_name", None)
                or getattr(usage, "name", None)
                or "<unnamed>"
            )
            raise ElaborationInvariantError(
                ElaborationCode.SI_TYPE_INVALID,
                f"{name!s} has {len(candidates)} exact {type_name} typings",
                location=SysideAdapter.get_source_location(usage),
                reason=SiteReason.ELABORATION_USAGE_DEFINITION_TYPING_COUNT,
            )
        return candidates[0] if candidates else None

    @staticmethod
    def _direction(member: Any) -> str:
        return str(getattr(member, "direction", "")).rsplit(".", 1)[-1].lower()

    @staticmethod
    def _calculation_auto_impl_context(compilation: Any) -> AutoImplContext | None:
        """Render the stencil's assignment steps and return values in exact order.

        A compiled member becomes an assignment step when something else consumes
        it: every undeclared intermediate, plus any declared output another
        declared output depends on. Stepped members are then returned by name, so
        the rendered function never forward-references or recomputes a value.

        Return values follow declaration-UUID order because that is the order
        projection renders the module's outputs in (``_Projection._outputs``
        sorts on ``DeclarationId.to_wire()``); the returned tuple has to line up
        with that schema positionally, and rendered member names never decide it.
        """
        if compilation.overall_compilability is not Compilability.FULLY_COMPILABLE:
            return None
        results = {result.output_id: result for result in compilation.output_results}
        consumed_ids = {
            dependency
            for result in compilation.output_results
            for dependency in result.dependency_ids
        }
        execution_steps: list[AutoImplStep] = []
        stepped_ids: set[UUID] = set()
        for member_id in compilation.execution_order:
            result = results.get(member_id)
            if result is None or result.python_expression is None:
                continue
            if not result.is_undeclared_intermediate and member_id not in consumed_ids:
                continue
            execution_steps.append(
                AutoImplStep(name=result.output_name, expression=result.python_expression)
            )
            stepped_ids.add(member_id)

        output_expressions: list[AutoImplOutput] = []
        for output_id in sorted(compilation.declared_output_ids):
            result = results.get(output_id)
            if result is None or result.python_expression is None:
                continue
            output_expressions.append(
                AutoImplOutput(
                    name=result.output_name,
                    expression=(
                        result.output_name if output_id in stepped_ids else result.python_expression
                    ),
                )
            )
        return AutoImplContext(
            execution_steps=execution_steps,
            output_expressions=output_expressions,
            output_count=len(output_expressions),
            single_output_expression=(
                output_expressions[0].expression if len(output_expressions) == 1 else None
            ),
        )

    def _constraint_metadata(
        self,
        usage: Any,
        definition: Any | None,
        association: _ConstraintAssociation,
    ) -> dict[str, Any]:
        source_form = self._constraint_source_form(usage)

        if source_form in ("inline", "requirement_constraint"):
            predicate_source = usage
        elif source_form == "definition_typed":
            predicate_source = definition
        elif source_form == "named_usage_reference":
            asserted = getattr(usage, "asserted_constraint", None)
            predicate_source = getattr(asserted, "constraint_definition", None)
        else:
            predicate_source = None
        usage_qn = str(getattr(usage, "qualified_name", None) or "<anonymous>")
        if source_form == "definition_typed":
            live_definition_id = (
                SysideAdapter.element_id(definition) if definition is not None else None
            )
            selected_definition_id = (
                association.effective_definition_id.value
                if association.effective_definition_id is not None
                else None
            )
            if live_definition_id != selected_definition_id:
                raise ElaborationInvariantError(
                    ElaborationCode.SI_EDGE_DANGLING,
                    f"constraint {usage_qn!r} exact definition association disagrees: "
                    f"live={live_definition_id}, profile={selected_definition_id}",
                    reason=SiteReason.ELABORATION_CONSTRAINT_DEFINITION_DISAGREES,
                )
        decision = association.decision
        predicate_ir = decision.effective_predicate
        if predicate_ir is None:
            predicate_expression = getattr(predicate_source, "result_expression", None)
            if predicate_expression is not None:
                neutral_predicate = extract_expression_ir(predicate_expression)
                if neutral_predicate is None:
                    raise ElaborationInvariantError(
                        ElaborationCode.SI_REDEFINITION_INVALID,
                        f"constraint {usage_qn!r} has no representable predicate IR",
                        reference=usage_qn,
                        location=SysideAdapter.get_source_location(predicate_expression),
                    )
                predicate_ir = neutral_predicate
        owner = semantic_owner(usage)
        owner_kind = self._owner_kind(owner)
        source_file, source_line = self._source_location(usage)
        exclusion_reasons = (
            tuple(diagnostic.reason for diagnostic in decision.diagnostics)
            if decision.eligibility is Eligibility.NON_NUMERICAL
            else ()
        )
        membership_kind = self._membership_kind(usage)
        definition_qn = (
            str(getattr(definition, "qualified_name", None) or "")
            if source_form == "definition_typed"
            else None
        )
        predicate_qn = str(getattr(predicate_source, "qualified_name", None) or "")
        # Exact definition identity stays typed in the graph. Projection owns the
        # model-derived public source key and renders it from definition metadata.
        source_key = (
            ""
            if source_form == "definition_typed"
            else f"inline:{predicate_qn}"
            if source_form in ("inline", "requirement_constraint") and predicate_qn
            else association.usage_id.to_wire()
        )
        return {
            "predicate_ir": predicate_ir,
            "source_form": source_form,
            "owner_kind": owner_kind,
            "owner_qualified_name": str(getattr(owner, "qualified_name", None) or ""),
            "usage_qualified_name": usage_qn,
            "membership_kind": membership_kind,
            "predicate_source_key": source_key,
            "is_negated": bool(getattr(usage, "is_negated", False)),
            "definition_qualified_name": definition_qn,
            "eligibility": decision.eligibility,
            "effective_definition_id": association.effective_definition_id,
            "exclusion_reasons": exclusion_reasons,
            "exclusion_location": (f"{source_file}:{source_line}" if exclusion_reasons else None),
            "source_file": source_file,
            "source_line": source_line,
        }

    def _output_ports(
        self,
        node_id: NodeId,
        definition: Any,
        calc_data: CalculationDefinitionData,
    ) -> tuple[
        dict[DeclarationId, OutputPortId],
        dict[DeclarationId, str],
        dict[DeclarationId, PortMetadata],
    ]:
        outputs: dict[DeclarationId, OutputPortId] = {}
        names: dict[DeclarationId, str] = {}
        metadata: dict[DeclarationId, PortMetadata] = {}
        output_data = {
            DeclarationId(item.element_id): item
            for item in calc_data.output_attributes
            if item.element_id is not None
        }
        for member in getattr(definition, "owned_members", None) or ():
            if self._direction(member) not in ("out", "return"):
                continue
            output_id = declaration_id_for(member)
            outputs[output_id] = OutputPortId(node_id, output_id)
            raw_name = str(getattr(member, "name", None) or "result")
            names[output_id] = display_name(raw_name)
            extracted = output_data.get(output_id)
            if extracted is None:
                raise ElaborationInvariantError(
                    ElaborationCode.SI_EDGE_DANGLING,
                    f"calculation output {output_id.to_wire()} has no exact metadata",
                    reason=SiteReason.ELABORATION_CALC_OUTPUT_METADATA_MISSING,
                )
            metadata[output_id] = PortMetadata(
                python_type=extracted.python_type,
                description=extracted.description,
                default_value=extracted.default_value,
                unit=extracted.unit,
                qualified_name=str(getattr(member, "qualified_name", None) or ""),
            )
        if set(output_data) != set(outputs):
            raise ElaborationInvariantError(
                ElaborationCode.SI_EDGE_DANGLING,
                "extracted output metadata does not match the live output declarations",
            )
        return outputs, names, metadata

    def _collect_bound_members(
        self,
        usage: Any,
        definition: Any | None,
        consumer: CalcNode | ConstraintNode,
    ) -> None:
        unbound: list[DeclarationId] = []
        refused = (
            self._refused_calc_inputs(usage, definition, consumer)
            if isinstance(consumer, CalcNode) and definition is not None
            else set()
        )
        for member in getattr(usage, "owned_members", None) or ():
            if self._direction(member) != "in":
                continue
            if SysideAdapter.element_id(member) in refused:
                continue
            member_id = declaration_id_for(member)
            if definition is None:
                raise ElaborationInvariantError(
                    ElaborationCode.SI_EDGE_DANGLING,
                    f"bound input {member_id.to_wire()} has no selected definition",
                    reason=SiteReason.ELABORATION_BOUND_INPUT_DEFINITION_MISSING,
                )
            effective_formal_id = self._effective_formal_for_member(definition, member_id)
            structural_formal_id = (
                effective_formal_id if isinstance(consumer, ConstraintNode) else member_id
            )
            port = ConsumerPortId(consumer.node_id, structural_formal_id)
            extracted = None
            if isinstance(consumer, CalcNode):
                extracted = self._calculation_input_attribute(consumer, effective_formal_id)
            # A calc input port is named by the formal it binds (design D5), so
            # ``in y redefines b = small;`` feeds the body's ``b``; the key stays the member.
            name = str(
                (extracted.name if extracted is not None else None)
                or getattr(member, "name", None)
                or "input"
            )
            consumer.input_names[port] = display_name(name)
            consumer.input_metadata[port] = PortMetadata(
                python_type=(
                    extracted.python_type
                    if extracted is not None
                    else self._feature_python_type(effective_formal_id)
                ),
                description=(extracted.description if extracted is not None else None),
                default_value=(extracted.default_value if extracted is not None else None),
                qualified_name=str(getattr(member, "qualified_name", None) or ""),
                formal_provenance=(
                    self._formal_provenance(effective_formal_id)
                    if isinstance(consumer, ConstraintNode)
                    else None
                ),
            )
            # The same rule, in the binding lane: `in tol = 0.05 [m];` binds the number.
            # Unwrapped once here rather than inside `_binding_evidence`, because the
            # literal read below wants the same expression the classifier saw — and
            # because a second application site is a second place the rule could drift.
            raw_expression = getattr(member, "feature_value_expression", None)
            expression = self._without_unit_annotation(raw_expression)
            if expression is None:
                unbound.append(structural_formal_id)
                continue
            evidence = self._binding_evidence(
                member,
                expression,
                site=self._site_for_expression(
                    declaration_id_for(member).value,
                    raw_expression,
                ),
            )
            literal = extract_literal_value(expression)
            unsupported = self._unsupported_code(evidence)
            if unsupported is not None:
                self._record_readiness(
                    consumer,
                    port,
                    unsupported,
                    evidence,
                    reason=SiteReason.BINDING_SOURCE_FORM_UNSUPPORTED,
                )
                continue
            self._pending_bindings.append(
                _PendingBinding(
                    consumer,
                    port,
                    evidence,
                    literal,
                    SysideAdapter.get_source_location(expression),
                )
            )
        consumer.unbound_formals = tuple(unbound)

    def _refused_calc_inputs(self, usage: Any, definition: Any, consumer: CalcNode) -> set[UUID]:
        """Refuse the calc inputs whose formal is not one clear parameter (design D5, D6).

        Read before any member's identity: two inputs on one formal, or an unprefixed input
        past the definition's last parameter (SysIDE gives it no redefinition), are each
        reported, all in this one run. Returns the element ids of the refused members,
        which the caller skips.
        """
        inputs = [
            member
            for member in getattr(usage, "owned_members", None) or ()
            if self._direction(member) == "in"
        ]
        usage_name = str(getattr(usage, "qualified_name", None) or consumer.display_path)
        definition_name = str(getattr(definition, "qualified_name", None) or "")
        refused: set[UUID] = set()
        by_formal: dict[FeatureSlotId, list[tuple[Any, Any]]] = defaultdict(list)
        for member in inputs:
            formals = [
                relationship.redefined_feature
                for relationship in getattr(member, "owned_redefinitions", ()) or ()
                if getattr(relationship, "redefined_feature", None) is not None
            ]
            if not formals:
                count = len(self._effective_input_formals(definition))
                self._diagnose(
                    ElaborationCode.SI_BINDING_AMBIGUOUS,
                    consumer.node_id,
                    consumer.display_path,
                    str(getattr(member, "name", None) or "input"),
                    f"calc usage {usage_name} input {getattr(member, 'name', None)!r} has no "
                    f"parameter at its position: {definition_name} has {count} input "
                    "parameters, and an input written without `:>>` binds the parameter at "
                    "its position. Bind an existing parameter by name, `in :>> <parameter> "
                    "= ...;`, or remove the input",
                    reference=usage_name,
                    location=self._source_location(member),
                    reason=SiteReason.ELABORATION_CALC_INPUT_PAST_LAST_FORMAL,
                )
                refused.add(SysideAdapter.element_id(member))
                continue
            for formal in formals:
                by_formal[self._slots.slot_of(declaration_id_for(formal))].append((member, formal))
        # The parameters no input binds, in definition order: what a repeated formal left out.
        unbound = [
            self._feature(formal_id)
            for slot, formal_id in self._effective_input_formals(definition).items()
            if slot not in by_formal
        ]
        for pairs in by_formal.values():
            if len(pairs) < 2:
                continue
            formal_name = str(getattr(pairs[0][1], "qualified_name", None) or "")
            written = ", ".join(
                repr(str(getattr(member, "name", None) or "input")) for member, _ in pairs
            )
            by_member_name = {
                str(getattr(member, "name", None) or ""): member for member, _ in pairs
            }
            forms = []
            for parameter in unbound:
                parameter_name = str(getattr(parameter, "name", None) or "")
                named = by_member_name.get(parameter_name)
                value = self._written_input_value(named) if named is not None else "..."
                forms.append(f"`in :>> {parameter_name} = {value};`")
            if unbound:
                left = ", ".join(
                    str(getattr(parameter, "qualified_name", None) or "") for parameter in unbound
                )
                remedy = f"No input binds {left}. Bind each parameter once, by name: " + ", ".join(
                    forms
                )
            else:
                remedy = "Bind each parameter once, by name: `in :>> <parameter> = ...;`"
            self._diagnose(
                ElaborationCode.SI_BINDING_AMBIGUOUS,
                consumer.node_id,
                consumer.display_path,
                formal_name,
                f"calc usage {usage_name} binds parameter {formal_name} {len(pairs)} times "
                f"(inputs {written}), so its value is not one input. {remedy}",
                reference=usage_name,
                location=max(self._source_location(member) for member, _ in pairs),
                reason=SiteReason.ELABORATION_CALC_INPUT_FORMAL_REPEATED,
            )
            refused.update(SysideAdapter.element_id(member) for member, _ in pairs)
        # An input written without `:>>` binds the parameter at its position (SysIDE marks
        # that redefinition implied). When its name is another parameter's, the model
        # reads two ways, so it is refused rather than built by either.
        for member in inputs:
            if SysideAdapter.element_id(member) in refused:
                continue
            for relationship in getattr(member, "owned_redefinitions", ()) or ():
                formal = getattr(relationship, "redefined_feature", None)
                name = str(getattr(member, "name", None) or "")
                formal_name = str(getattr(formal, "name", None) or "")
                if not getattr(relationship, "is_implied", False) or name == formal_name:
                    continue
                value = self._written_input_value(member)
                formal_reference = str(getattr(formal, "qualified_name", None) or formal_name)
                parameter_names = {
                    str(getattr(self._feature(formal_id), "name", None) or "")
                    for formal_id in self._effective_input_formals(definition).values()
                }
                by_name = (
                    f"To bind by name, write `in :>> {name} = {value};`"
                    if name in parameter_names
                    else f"{definition_name} has no parameter named {name!r}"
                )
                self._diagnose(
                    ElaborationCode.SI_BINDING_AMBIGUOUS,
                    consumer.node_id,
                    consumer.display_path,
                    name,
                    f"calc usage {usage_name} input {name!r} is written without `:>>`, so "
                    f"SysIDE binds {value} to {formal_reference}, the parameter at its "
                    f"position, not to a parameter named {name!r}. To bind {formal_reference}, "
                    f"write the definition's names in its order: `in {formal_name} = "
                    f"{value};`. {by_name}",
                    reference=usage_name,
                    location=self._source_location(member),
                    reason=SiteReason.ELABORATION_CALC_INPUT_NAME_NOT_FORMAL,
                )
                refused.add(SysideAdapter.element_id(member))
                break
        return refused

    def _written_input_value(self, member: Any) -> str:
        """The input's value as written, when it is one plain reference; else ``...``."""
        if getattr(member, "feature_value_expression", None) is None:
            return "..."
        uses = self._inventory.require_exact(
            self._inventory.site_for(SysideAdapter.element_id(member))
        )
        if len(uses) != 1:
            return "..."
        return ".".join(segment.element_name for segment in uses[0].path.segments)

    def _collect_unbound_constraint_formals(
        self, definition: Any, consumer: ConstraintNode
    ) -> None:
        occupied_slots = {
            self._slots.slot_of(port.formal)
            for port in consumer.input_names
            if isinstance(port, ConsumerPortId)
        }
        unbound = list(consumer.unbound_formals)
        for slot, formal_id in self._effective_input_formals(definition).items():
            if slot in occupied_slots:
                continue
            formal = self._feature(formal_id)
            port = ConsumerPortId(consumer.node_id, formal_id)
            name = str(getattr(formal, "name", None) or "input")
            expression = getattr(formal, "feature_value_expression", None)
            serialized_default = None
            if expression is not None:
                default_ir = extract_expression_ir(expression)
                if default_ir is not None:
                    serialized_default = serialize_expression(default_ir)
            resolved_default = resolve_modeled_default(serialized_default)
            consumer.input_names[port] = display_name(name)
            consumer.input_metadata[port] = PortMetadata(
                python_type=self._feature_python_type(formal_id),
                default_value=resolved_default.value,
                unit=resolved_default.unit_text,
                qualified_name=str(getattr(formal, "qualified_name", None) or ""),
                unresolved_default_kind=resolved_default.unresolved_node_kind,
                formal_provenance=self._formal_provenance(formal_id),
            )
            unbound.append(formal_id)
            occupied_slots.add(slot)
        consumer.unbound_formals = tuple(unbound)

    def _collect_unbound_calculation_formals(self, definition: Any, consumer: CalcNode) -> None:
        occupied_slots = {
            self._slots.slot_of(port.formal)
            for port in consumer.input_names
            if isinstance(port, ConsumerPortId)
        }
        unbound = list(consumer.unbound_formals)
        for slot, formal_id in self._effective_input_formals(definition).items():
            if slot in occupied_slots:
                continue
            formal = self._feature(formal_id)
            port = ConsumerPortId(consumer.node_id, formal_id)
            name = str(getattr(formal, "name", None) or "input")
            extracted = self._calculation_input_attribute(consumer, formal_id)
            expression = getattr(formal, "feature_value_expression", None)
            serialized_default = None
            if expression is not None:
                default_ir = extract_expression_ir(expression)
                if default_ir is not None:
                    serialized_default = serialize_expression(default_ir)
            resolved_default = resolve_modeled_default(serialized_default)
            consumer.input_names[port] = display_name(name)
            consumer.input_metadata[port] = PortMetadata(
                python_type=extracted.python_type,
                description=extracted.description,
                default_value=(
                    resolved_default.value if expression is not None else extracted.default_value
                ),
                unit=resolved_default.unit_text,
                qualified_name=str(getattr(formal, "qualified_name", None) or ""),
                unresolved_default_kind=resolved_default.unresolved_node_kind,
            )
            unbound.append(formal_id)
            occupied_slots.add(slot)
        consumer.unbound_formals = tuple(unbound)

    def _calculation_input_attribute(
        self,
        consumer: CalcNode,
        formal_id: DeclarationId,
    ) -> Any:
        definition_id = consumer.calculation_definition_id
        if definition_id is None:
            raise ElaborationInvariantError(
                ElaborationCode.SI_EDGE_DANGLING,
                f"calculation {consumer.display_path!r} has no definition identity",
            )
        calc_data = self._calc_defs.get(definition_id)
        if calc_data is None:
            raise ElaborationInvariantError(
                ElaborationCode.SI_EDGE_DANGLING,
                f"calculation definition {definition_id.to_wire()} has no exact payload",
            )
        matches = [
            item
            for item in calc_data.input_attributes
            if item.element_id is not None and DeclarationId(item.element_id) == formal_id
        ]
        if len(matches) != 1:
            raise ElaborationInvariantError(
                ElaborationCode.SI_EDGE_DANGLING,
                f"formal {formal_id.to_wire()} maps to {len(matches)} exact metadata records",
            )
        return matches[0]

    def _feature_python_type(self, declaration_id: DeclarationId) -> str:
        """Render a public scalar type from one exact feature-typing relationship."""
        # A named return implicitly redefines Performances::Evaluation::result.
        # That library slot is shared by unrelated results. Only a resolved
        # calculation output can supply its own exact return declaration here.
        if declaration_id in self._calculation_output_producers and SysideAdapter.is_instance(
            getattr(self._elements.get(declaration_id), "owning_membership", None),
            "ReturnParameterMembership",
        ):
            root_id = declaration_id
        else:
            root_id = self._slots.slot_of(declaration_id).root_declaration
        feature = self._elements.get(root_id)
        if feature is None:
            raise ElaborationInvariantError(
                ElaborationCode.SI_EDGE_DANGLING,
                f"feature {root_id.to_wire()} has no exact live declaration",
                reason=SiteReason.ELABORATION_FEATURE_DECLARATION_UNINDEXED,
            )
        type_targets = [
            target
            for relationship, target in (getattr(feature, "heritage", None) or ())
            if SysideAdapter.is_instance(relationship, "FeatureTyping")
        ]
        if len(type_targets) != 1:
            raise ElaborationInvariantError(
                ElaborationCode.SI_EDGE_DANGLING,
                f"feature {root_id.to_wire()} has {len(type_targets)} exact typings",
                reason=SiteReason.ELABORATION_FEATURE_TYPING_COUNT,
            )
        type_name = str(getattr(type_targets[0], "qualified_name", None) or "")
        python_type = QUALIFIED_SYSML_TO_PYTHON.get(type_name)
        if python_type is None:
            raise ElaborationInvariantError(
                ElaborationCode.SI_EDGE_DANGLING,
                f"feature {root_id.to_wire()} has unsupported exact type {type_name!r}",
                reason=SiteReason.ELABORATION_FEATURE_TYPE_UNSUPPORTED,
            )
        return cast(str, python_type)

    def _effective_input_formals(self, definition: Any) -> dict[FeatureSlotId, DeclarationId]:
        definition_id = declaration_id_for(definition)
        selected = self._effective_formals_by_definition.get(definition_id)
        if selected is None:
            selected = self._formal_selector.effective_input_formals(definition)
            self._effective_formals_by_definition[definition_id] = selected
        return selected

    def _effective_formal_for_member(
        self, definition: Any, declaration_id: DeclarationId
    ) -> DeclarationId:
        slot = self._slots.slot_of(declaration_id)
        selected = self._effective_input_formals(definition).get(slot)
        if selected is None:
            raise ElaborationInvariantError(
                ElaborationCode.SI_EDGE_DANGLING,
                f"input slot {slot!r} has no effective formal on selected definition "
                f"{declaration_id_for(definition).to_wire()}",
                reason=SiteReason.ELABORATION_BOUND_INPUT_FORMAL_MISSING,
            )
        return selected

    def _feature(self, declaration_id: DeclarationId) -> Any:
        feature = self._elements.get(declaration_id)
        if feature is None or not SysideAdapter.is_instance(feature, "Feature"):
            raise ElaborationInvariantError(
                ElaborationCode.SI_EDGE_DANGLING,
                f"feature {declaration_id.to_wire()} has no exact live declaration",
            )
        return feature

    def _formal_provenance(self, declaration_id: DeclarationId) -> FormalProvenance:
        formal = self._elements.get(declaration_id)
        if formal is None:
            raise ElaborationInvariantError(
                ElaborationCode.SI_EDGE_DANGLING,
                f"constraint formal {declaration_id.to_wire()} has no exact live declaration",
            )
        raw_name = str(getattr(formal, "name", None) or "")
        qualified_name = str(getattr(formal, "qualified_name", None) or "")
        if not raw_name or not qualified_name:
            raise ElaborationInvariantError(
                ElaborationCode.SI_EDGE_DANGLING,
                f"constraint formal {declaration_id.to_wire()} lacks display metadata",
            )
        return FormalProvenance(
            declaration_id=declaration_id,
            raw_name=raw_name,
            qualified_name=qualified_name,
        )

    def _binding_evidence(
        self,
        member: Any,
        expression: Any,
        *,
        site: ExpressionSite | None = None,
    ) -> BindingSourceEvidence:
        """Classify one binding's right-hand side into the closed source union.

        The literal test comes first because a unit-annotated literal (``= 0.05 [m]``) is
        an authored literal wearing an operator: the unwrap already happened at the call
        site, so what arrives here is the number.
        """
        formal = bound_formal(member)
        if is_literal_node(expression):
            return LiteralBindingSource(formal, extract_literal_value(expression))
        if site is None:
            site = self._site_for_expression(declaration_id_for(member).value, expression)
        if site.role is not ExpressionSiteRole.BINDING:
            raise ExpressionInventoryError(
                f"binding declaration {site.declaration_id} was assigned consumer role "
                f"{site.role.value}",
                reference=site.reference,
                location=site.location,
            )
        uses = self._inventory.require(site)
        if len(uses) != 1 or not self._is_reference_expression(expression):
            return ExpressionBindingSource(
                formal,
                binding_evidence.written_reference_text(expression),
                SysideAdapter.get_source_location(expression),
            )
        use = uses[0]
        if isinstance(use, ExactReferenceUse):
            return ExactBindingSource(formal, use)
        if isinstance(use, IndexedReferenceUse):
            return IndexedBindingSource(formal, use)
        raise ExpressionInventoryError(
            f"binding site {site.declaration_id} contains an unknown reference-use variant",
            reference=site.reference,
            location=site.location,
        )

    def _site_for_expression(self, declaration_id: UUID, expression: Any) -> ExpressionSite:
        """Retrieve the assigned role, carrying authored context into invariant failures."""
        try:
            return self._inventory.site_for(declaration_id)
        except ExpressionInventoryError:
            pass
        reference = SysideAdapter.authored_text(expression) if expression is not None else None
        location = SysideAdapter.get_source_location(expression) if expression is not None else None
        return self._inventory.site_for(
            declaration_id,
            reference=reference,
            location=location,
        )

    @staticmethod
    def _unsupported_code(evidence: BindingSourceEvidence) -> ReadinessCode | None:
        """The readiness disposition for a binding this subset cannot execute."""
        if evidence.is_self_binding:
            return ReadinessCode.SI_SELF_BINDING
        if isinstance(evidence, IndexedBindingSource):
            return ReadinessCode.SI_INDEXED_SOURCE_UNSUPPORTED
        if isinstance(evidence, ExpressionBindingSource):
            return ReadinessCode.SI_EXPRESSION_SOURCE_UNSUPPORTED
        return None

    def _record_readiness(
        self,
        consumer: CalcNode | ConstraintNode,
        port: ConsumerPortId,
        code: ReadinessCode,
        evidence: BindingSourceEvidence,
        *,
        reason: SiteReason,
    ) -> None:
        key = (DeclarationId(evidence.formal.element_id), code)
        if key in self._readiness_keys:
            return
        self._readiness_keys.add(key)
        param_name = consumer.input_names[port]
        owner_qn, _separator, _formal_name = evidence.formal.qualified_name.rpartition("::")
        usage_display = display_qualified_name(owner_qn)
        self._readiness.append(
            ReadinessFinding(
                code=code,
                usage_qualified_name=usage_display,
                param_name=param_name,
                detail=(
                    f"unsupported exact source form {binding_source_kind(evidence)} "
                    f"({evidence.written_text or ''!r})"
                ),
                reference=evidence.written_text or evidence.formal.qualified_name,
                source_file=(
                    evidence.use.location[0]
                    if isinstance(evidence, (ExactBindingSource, IndexedBindingSource))
                    and evidence.use.location is not None
                    else evidence.location[0]
                    if isinstance(evidence, ExpressionBindingSource)
                    and evidence.location is not None
                    else None
                ),
                source_line=(
                    evidence.use.location[1]
                    if isinstance(evidence, (ExactBindingSource, IndexedBindingSource))
                    and evidence.use.location is not None
                    else evidence.location[1]
                    if isinstance(evidence, ExpressionBindingSource)
                    and evidence.location is not None
                    else None
                ),
                reason=reason,
            )
        )
        if not self._strict:
            self._graph.diagnostics.append(
                Diagnostic(
                    code=code,
                    consumer=None,
                    consumer_display=usage_display,
                    param_name=param_name,
                    detail=self._readiness[-1].detail,
                    reference=self._readiness[-1].reference,
                    source_file=self._readiness[-1].source_file,
                    source_line=self._readiness[-1].source_line,
                )
            )

    # ---- exact reference resolution --------------------------------------

    def _calc_dependencies(self) -> dict[UUID, tuple[UUID, ...]]:
        """Every calculation-definition member's dependency declarations, from evidence.

        Filtering the standard library is this call site's policy — a reference into the
        SysIDE library is not a modelled dependency — and the tier it reads travels on the
        evidence rather than being re-derived from a name.
        """
        dependencies: dict[UUID, tuple[UUID, ...]] = {}
        for site in self._inventory.sites():
            if site.role is not ExpressionSiteRole.CALC_DEFINITION_DEPENDENCY:
                continue
            ordered: list[UUID] = []
            for use in self._inventory.require_exact(site):
                if is_standard_library_use(use):
                    continue
                if use.path.leaf.element_id not in ordered:
                    ordered.append(use.path.leaf.element_id)
            dependencies[site.declaration_id] = tuple(ordered)
        return dependencies

    @staticmethod
    def _exact_reference(path: ExactSemanticPath) -> ResolvedSemanticReference:
        return ResolvedSemanticReference(
            root_id=DeclarationId(path.root.element_id),
            segment_ids=tuple(DeclarationId(value) for value in path.segment_element_ids),
            leaf_id=DeclarationId(path.leaf.element_id),
        )

    def _resolve_semantic_reference(
        self,
        path: ExactSemanticPath,
        consumer_scope: ScopeId,
        *,
        plural: bool,
        no_prefix: bool,
    ) -> list[NodeRef | ProducerRef]:
        reference = self._exact_reference(path)
        root = self._elements.get(reference.root_id)
        if reference.leaf_id in self._calculation_output_producers:
            usage_filter = (
                reference.root_id
                if root is not None and SysideAdapter.is_instance(root, "CalculationUsage")
                else None
            )
            producer_edges: list[NodeRef | ProducerRef] = list(
                self._resolve_calculation_output(
                    reference,
                    consumer_scope,
                    usage_filter=usage_filter,
                    plural=plural,
                    no_prefix=no_prefix,
                )
            )
            return producer_edges
        leaf = self._elements.get(reference.leaf_id)
        if leaf is None:
            raise _ReferenceResolutionError(
                ElaborationCode.SI_OCCURRENCE_MISSING,
                f"leaf declaration {reference.leaf_id.to_wire()} is absent from the element index",
                reason=SiteReason.ELABORATION_REFERENCE_LEAF_UNINDEXED,
            )
        try:
            address, written_from = self._reference_address(reference, leaf)
        except OccurrenceResolutionError as error:
            raise _ReferenceResolutionError(
                error.code, error.detail, reason=error.reason
            ) from error
        if no_prefix and self._no_prefix_needs_modeled_prefix(address, consumer_scope):
            raise _ReferenceResolutionError(
                ElaborationCode.SI_OCCURRENCE_MISSING,
                "a package-anchored nested target requires its modeled containment prefix",
                reason=SiteReason.ELABORATION_BARE_REFERENCE_PREFIX_REQUIRED,
            )
        try:
            scopes = self._occurrences.resolve_address(
                address,
                self._domain_for_address(address, consumer_scope, explicit=not no_prefix),
                plural=plural,
                written_from=written_from,
            )
            slot = self._slots.slot_of(reference.leaf_id)
        except OccurrenceResolutionError as error:
            raise _ReferenceResolutionError(
                error.code, error.detail, reason=error.reason
            ) from error
        except KeyError:
            raise _ReferenceResolutionError(
                ElaborationCode.SI_OCCURRENCE_MISSING,
                f"leaf declaration {reference.leaf_id.to_wire()} has no feature slot",
            ) from None
        edges = [
            edge for scope in scopes if (edge := self._target_for_slot(scope, slot)) is not None
        ]
        if not edges:
            raise _ReferenceResolutionError(
                ElaborationCode.SI_OCCURRENCE_MISSING,
                f"exact owner address has no target for leaf {reference.leaf_id.to_wire()}",
                reason=SiteReason.ELABORATION_OWNER_ADDRESS_TARGET_MISSING,
            )
        if not plural and len(edges) != 1:
            raise _ReferenceResolutionError(
                ElaborationCode.SI_OCCURRENCE_AMBIGUOUS,
                f"exact owner address has {len(edges)} targets for leaf "
                f"{reference.leaf_id.to_wire()}",
            )
        return edges

    def _domain_for_address(
        self,
        address: ContainmentAddress,
        consumer_scope: ScopeId,
        *,
        explicit: bool,
    ) -> ConsumerDomain:
        domain = self._occurrences.consumer_domain(consumer_scope)
        if explicit and address.anchor_kind == "package":
            return domain.with_explicit_package(address.anchor_id)
        return domain

    @staticmethod
    def _no_prefix_needs_modeled_prefix(
        address: ContainmentAddress, consumer_scope: ScopeId
    ) -> bool:
        if address.anchor_kind != "package" or not address.steps:
            return False
        if not isinstance(consumer_scope, OccurrenceId):
            return True
        consumer_slots = tuple(
            step.containment_slot for step in consumer_scope.steps[: len(address.steps)]
        )
        return consumer_slots != address.steps

    def _reference_address(
        self, reference: ResolvedSemanticReference, leaf: Any
    ) -> tuple[ContainmentAddress, int]:
        """The address of ``reference``'s owner, and the index of its first written step.

        Steps before that index come from where the first written part is declared; the
        reader did not name them. See ``OccurrenceIndex.resolve_address``.
        """
        part_segments = [
            (segment_id, element)
            for segment_id in reference.segment_ids[:-1]
            if (element := self._elements.get(segment_id)) is not None
            and SysideAdapter.is_instance(element, "PartUsage")
        ]
        if not part_segments:
            address = build_containment_address(leaf, self._slots)
            written = 1 if SysideAdapter.is_instance(leaf, "PartUsage") else 0
            return address, len(address.steps) - written
        _root_id, root = part_segments[0]
        address = build_containment_address(root, self._slots)
        written_from = len(address.steps) - 1
        steps = list(address.steps)
        for segment_id, _element in part_segments[1:]:
            slot = self._slots.slot_of(segment_id)
            if not steps or steps[-1] != slot:
                steps.append(slot)
        return (
            ContainmentAddress(address.anchor_kind, address.anchor_id, tuple(steps)),
            written_from,
        )

    def _resolve_calculation_output(
        self,
        reference: ResolvedSemanticReference,
        consumer_scope: ScopeId,
        *,
        usage_filter: DeclarationId | None,
        plural: bool,
        no_prefix: bool,
    ) -> list[ProducerRef]:
        output_id = reference.leaf_id
        part_prefix_scopes: tuple[ScopeId, ...] | None = None
        part_segments = [
            element
            for segment_id in reference.segment_ids[:-1]
            if (element := self._elements.get(segment_id)) is not None
            and SysideAdapter.is_instance(element, "PartUsage")
        ]
        if part_segments:
            # In part.calc.result the part prefix selects the occurrence, and the
            # calculation usage selects one of its producers of the shared result.
            # Only a complete part prefix followed by that usage proves both.
            if usage_filter is None and len(reference.segment_ids) == len(part_segments) + 2:
                usage_id = reference.segment_ids[-2]
                usage = self._elements.get(usage_id)
                if usage is not None and SysideAdapter.is_instance(usage, "CalculationUsage"):
                    usage_filter = usage_id
            try:
                prefix_address, written_from = self._reference_address(reference, part_segments[-1])
                part_prefix_scopes = self._occurrences.resolve_address(
                    prefix_address,
                    self._domain_for_address(
                        prefix_address,
                        consumer_scope,
                        explicit=True,
                    ),
                    plural=plural,
                    written_from=written_from,
                )
            except OccurrenceResolutionError as error:
                raise _ReferenceResolutionError(
                    error.code, error.detail, reason=error.reason
                ) from error
        matches: dict[
            tuple[ScopeId, NodeId, OutputPortId, DeclarationId],
            _CalculationOutputProducer,
        ] = {}
        for record in self._calculation_output_producers.get(output_id, ()):
            if usage_filter is not None and record.calculation_usage_id != usage_filter:
                continue
            if part_prefix_scopes is not None:
                if record.scope not in part_prefix_scopes:
                    continue
                scopes = part_prefix_scopes
            else:
                if no_prefix and self._no_prefix_needs_modeled_prefix(
                    record.owner_address, consumer_scope
                ):
                    continue
                try:
                    scopes = self._occurrences.resolve_address(
                        record.owner_address,
                        self._domain_for_address(
                            record.owner_address,
                            consumer_scope,
                            explicit=not no_prefix,
                        ),
                        plural=plural,
                    )
                except OccurrenceResolutionError:
                    continue
            if record.scope not in scopes:
                continue
            key = (record.scope, record.node_id, record.port_id, record.effective_usage_id)
            matches[key] = record
        records = sorted(
            matches.values(),
            key=lambda item: (
                item.calculation_usage_id.to_wire(),
                repr(item.scope),
                item.node_id.to_wire(),
            ),
        )
        if not records:
            raise _ReferenceResolutionError(
                ElaborationCode.SI_OCCURRENCE_MISSING,
                f"exact output {output_id.to_wire()} has no producer in the consumer domain",
                reason=SiteReason.ELABORATION_CALCULATION_OUTPUT_UNPRODUCED,
            )
        if not plural and len(records) != 1:
            identities = [
                f"{item.calculation_usage_id.to_wire()}@{item.node_id.to_wire()}"
                for item in records
            ]
            raise _ReferenceResolutionError(
                ElaborationCode.SI_OCCURRENCE_AMBIGUOUS,
                f"exact output {output_id.to_wire()} has {len(records)} producers: {identities}",
                reason=SiteReason.ELABORATION_CALCULATION_OUTPUT_AMBIGUOUS,
            )
        return [ProducerRef(item.port_id) for item in records]

    def _target_for_slot(self, scope: ScopeId, slot: FeatureSlotId) -> NodeRef | ProducerRef | None:
        attr = self._attrs.get((scope, slot))
        if attr is not None:
            return NodeRef(attr.node_id)
        computed = self._computed.get((scope, slot))
        if computed is not None:
            return ProducerRef(computed.outputs[computed.declaration_id])
        return None

    # ---- bind aliases, expressions, and consumer ports -------------------

    def _resolve_aliases(self) -> None:
        for pending in self._pending_aliases:
            uses = self._inventory.require_exact(pending.site)
            if len(uses) != 1:
                self._diagnose(
                    ElaborationCode.SI_OCCURRENCE_MISSING,
                    pending.node.node_id,
                    pending.node.display_path,
                    pending.node.display_name,
                    "alias expression does not contain one exact reference",
                    location=pending.location,
                )
                continue
            use = uses[0]
            try:
                edges = self._resolve_semantic_reference(
                    use.path,
                    pending.resolution_scope,
                    plural=use.plural,
                    no_prefix=use.form == "bare",
                )
            except _ReferenceResolutionError as error:
                self._diagnose(
                    error.code,
                    pending.node.node_id,
                    pending.node.display_path,
                    pending.node.display_name,
                    error.detail,
                    reference=use.authored_text,
                    location=use.location,
                    reason=error.reason,
                )
                continue
            pending.node.alias_target = edges[0]

        resolved_aliases: dict[NodeId, InputRef | None] = {}
        for pending in self._pending_aliases:
            if pending.node.alias_target is None:
                continue
            try:
                resolved_aliases[pending.node.node_id] = self._follow_alias(
                    pending.node.alias_target, {pending.node.node_id}
                )
            except _ReferenceResolutionError as error:
                resolved_aliases[pending.node.node_id] = None
                self._diagnose(
                    error.code,
                    pending.node.node_id,
                    pending.node.display_path,
                    pending.node.display_name,
                    error.detail,
                    location=pending.location,
                    reason=error.reason,
                )
        for pending in self._pending_aliases:
            if pending.node.node_id in resolved_aliases:
                pending.node.alias_target = resolved_aliases[pending.node.node_id]

    def _follow_alias(self, edge: InputRef, active: set[NodeId]) -> InputRef:
        if not isinstance(edge, NodeRef):
            return edge
        node = self._graph.attrs.get(edge.target)
        if node is None or not node.is_alias:
            return edge
        if node.alias_target is None:
            raise _ReferenceResolutionError(
                ElaborationCode.SI_OCCURRENCE_MISSING,
                f"typed alias {node.display_path!r} has no resolved target",
            )
        if node.node_id in active:
            raise _ReferenceResolutionError(
                ElaborationCode.SI_ALIAS_CYCLE,
                f"typed alias cycle reaches {node.display_path!r}",
            )
        return self._follow_alias(node.alias_target, active | {node.node_id})

    def _resolve_computed_expressions(self) -> None:
        for pending in self._pending_expressions:
            uses = self._inventory.require_exact(pending.site)
            input_names = (
                _computed_expression_input_names(uses)
                if isinstance(pending.consumer, CalcNode)
                else {}
            )
            aggregation_ordinals: list[int] = []
            for reference_ordinal, use in enumerate(uses):
                path = use.path
                if use.plural:
                    aggregation_ordinals.append(reference_ordinal)
                try:
                    edges = self._resolve_semantic_reference(
                        path,
                        pending.resolution_scope,
                        plural=use.plural,
                        no_prefix=use.form == "bare",
                    )
                except _ReferenceResolutionError as error:
                    self._diagnose(
                        error.code,
                        pending.consumer.node_id,
                        pending.consumer.display_path,
                        None,
                        error.detail,
                        reference=use.authored_text,
                        location=use.location,
                        reason=error.reason,
                    )
                    continue
                leaf_fact = path.leaf
                leaf = DeclarationId(leaf_fact.element_id)
                for edge_ordinal, edge in enumerate(edges):
                    target_scope = (
                        edge.target.scope
                        if isinstance(edge, NodeRef) and isinstance(edge.target.scope, OccurrenceId)
                        else None
                    )
                    port: ConsumerPortId | ExpressionPortId
                    if isinstance(pending.consumer, ConstraintNode):
                        port = ConsumerPortId(pending.consumer.node_id, leaf)
                    else:
                        port = ExpressionPortId(
                            pending.consumer.node_id,
                            reference_ordinal,
                            edge_ordinal,
                            leaf,
                            target_scope,
                        )
                    input_name = input_names.get(
                        reference_ordinal,
                        (
                            path.resolved_member_names[-1]
                            if path.resolved_member_names
                            else leaf_fact.element_name
                        ),
                    )
                    pending.consumer.input_names[port] = input_name
                    pending.consumer.input_metadata[port] = PortMetadata(
                        python_type=self._feature_python_type(leaf),
                        qualified_name=leaf_fact.qualified_name,
                        formal_provenance=(
                            self._formal_provenance(leaf)
                            if isinstance(pending.consumer, ConstraintNode)
                            else None
                        ),
                    )
                    try:
                        pending.consumer.inputs[port] = self._follow_alias(edge, set())
                    except _ReferenceResolutionError as error:
                        self._diagnose(
                            error.code,
                            pending.consumer.node_id,
                            pending.consumer.display_path,
                            pending.consumer.input_names.get(port),
                            error.detail,
                            reference=use.authored_text,
                            location=use.location,
                            reason=error.reason,
                        )
                        continue
            if isinstance(pending.consumer, CalcNode):
                pending.consumer.aggregation_reference_ordinals = tuple(aggregation_ordinals)

    def _local_calc_input(
        self, use: ExactReferenceUse, scope: ScopeId
    ) -> NodeRef | ProducerRef | None:
        """Share the bound producer of a local usage.input with a typed constraint.

        Calculation bindings have already run. A literal or unbound formal
        would get its own entry point at a second consumer. Never copy it.
        """
        ref = self._exact_reference(use.path)
        if use.form != "chain" or use.plural or ref.segment_ids != (ref.root_id, ref.leaf_id):
            return None
        node = self._calcs.get((scope, ref.root_id))
        if node is None or node.declaration_id != ref.root_id:
            return None
        edge = node.inputs.get(ConsumerPortId(node.node_id, ref.leaf_id))
        return edge if isinstance(edge, (NodeRef, ProducerRef)) else None

    def _resolve_bindings(self) -> None:
        """Wire every binding, branching exhaustively over the closed source union.

        There is no "supported reference with no path" arm, because that state cannot be
        constructed: an :class:`ExactBindingSource` carries its exact use, and the other
        three variants carry no path field at all.
        """
        for pending in self._pending_bindings:
            evidence = pending.evidence
            if isinstance(evidence, LiteralBindingSource):
                if evidence.value is None:
                    raise ElaborationInvariantError(
                        ElaborationCode.SI_EDGE_DANGLING,
                        f"authored literal binding {evidence.formal.qualified_name!r} "
                        "reached wiring with no literal value",
                        reason=SiteReason.ELABORATION_LITERAL_BINDING_EMPTY,
                    )
                pending.consumer.inputs[pending.port] = LiteralInput(evidence.value)
                continue
            if isinstance(evidence, IndexedBindingSource):
                require_exact_binding_use(evidence)
                raise AssertionError("indexed binding backstop returned an exact use")
            if isinstance(evidence, ExpressionBindingSource):
                raise ElaborationInvariantError(
                    ElaborationCode.SI_EDGE_DANGLING,
                    f"unsupported binding source {type(evidence).__name__} for "
                    f"{evidence.formal.qualified_name!r} reached wiring; readiness "
                    "screening should have refused it",
                )
            use = require_exact_binding_use(evidence)
            if isinstance(pending.consumer, ConstraintNode):
                shared = self._local_calc_input(use, pending.consumer.scope)
                if shared is not None:
                    pending.consumer.inputs[pending.port] = shared
                    continue
            try:
                edges = self._resolve_semantic_reference(
                    use.path,
                    pending.consumer.scope,
                    plural=False,
                    no_prefix=use.form == "bare",
                )
                edge = self._follow_alias(edges[0], set())
            except _ReferenceResolutionError as error:
                detail = error.detail
                if (
                    error.reason is SiteReason.ELABORATION_CALCULATION_OUTPUT_UNPRODUCED
                    and use.form == "qualified"
                    and len(use.path.segments) == 1
                ):
                    detail += (
                        ". The qualified reference identifies the output declaration only. "
                        "Use a dotted path from a visible part through the calculation usage "
                        "to its output, for example part_name.calc_name.output_name."
                    )
                self._diagnose(
                    error.code,
                    pending.consumer.node_id,
                    pending.consumer.display_path,
                    pending.consumer.input_names[pending.port],
                    detail,
                    reference=use.authored_text,
                    location=pending.location,
                    reason=error.reason,
                )
                continue
            pending.consumer.inputs[pending.port] = edge

    def _collect_definition_defaults(
        self, kind: str, target: dict[DeclarationId, DefinitionDefault] | None
    ) -> None:
        """Enumerate declarations before visiting usages, including types with no instances."""
        if target is None:
            return
        for definition in SysideAdapter.elements_of_type(self._model, kind):
            for member in self._own_inputs(definition):
                raw = getattr(member, "feature_value_expression", None)
                if raw is None:
                    continue
                ir = extract_expression_ir(raw)
                literal = ir.literal.value if isinstance(ir, LiteralNode) else None
                target[declaration_id_for(member)] = DefinitionDefault(
                    self._write_site(member),
                    ir.kind if ir is not None else "unavailable",
                    literal if isinstance(literal, (float, int)) else None,
                )

    def _audit_calculation_inputs(self) -> None:
        """Check the selected usage before trusting its otherwise valid input bindings."""
        self._collect_definition_defaults("CalculationDefinition", self._default_report)
        candidates: dict[tuple[ScopeId, FeatureSlotId], list[Any]] = defaultdict(list)
        for usage in SysideAdapter.elements_of_type(self._model, "CalculationUsage"):
            slot = self._slots.slot_of(declaration_id_for(usage))
            scopes, _ = self._attachment(semantic_owner(usage))
            if not scopes and self._input_report is not None:
                for member in self._own_inputs(usage):
                    self._input_report.append(FormalInput(self._write_site(member), "inactive"))
            for scope in scopes:
                candidates[scope, slot].append(usage)

        for (scope, slot), attached in candidates.items():
            writers = [
                slot_writer(x, is_root=declaration_id_for(x) == slot.root_declaration)
                for x in attached
            ]
            result = writer_precedence(writers, (), self._writer_scope(scope))
            if len(result.winners) != 1:
                self._unaccounted_input(attached[0], scope, "no unique calculation")
            usage = result.winners[0].element
            chosen = declaration_id_for(usage)
            node_id = NodeId(NodeKind.CALCULATION, scope, chosen)
            node = self._graph.calcs.get(node_id)
            if (
                node is None
                or node.node_id != node_id
                or node.scope != scope
                or node.declaration_id != chosen
            ):
                self._unaccounted_input(usage, scope, "wrong or missing calculation")
            definition = self._typed_definition(usage, "CalculationDefinition")
            if node.calculation_definition_id != declaration_id_for(definition):
                self._unaccounted_input(usage, scope, "wrong calculation definition")
            for candidate in attached:
                declaration = declaration_id_for(candidate)
                if self._calcs.get((scope, declaration)) is not node:
                    self._unaccounted_input(candidate, scope, "wrong calculation occurrence")
                if declaration != chosen and self._input_report is not None:
                    for member in self._own_inputs(candidate):
                        self._input_report.append(
                            FormalInput(
                                self._write_site(member),
                                "superseded",
                                node_id,
                                self._write_site(usage),
                            )
                        )
            self._audit_selected_inputs(usage, scope, definition, node)

    def _audit_selected_inputs(
        self, usage: Any, scope: ScopeId, definition: Any, node: CalcNode
    ) -> None:
        expected = {
            self._slots.slot_of(declaration_id_for(member)): member
            for member in self._own_inputs(usage)
        }
        formals = self._effective_input_formals(definition)
        for slot, formal in formals.items():
            member = expected.get(slot)
            source = member if member is not None else self._feature(formal)
            key = declaration_id_for(source)
            port = ConsumerPortId(node.node_id, key)
            extracted = self._calculation_input_attribute(node, formal)
            name = display_name(str(extracted.name or getattr(source, "name", None) or "input"))
            metadata = node.input_metadata.get(port)
            if (
                node.input_names.get(port) != name
                or metadata is None
                or metadata.python_type != extracted.python_type
            ):
                self._unaccounted_input(source, scope, "wrong or missing input port")
                continue
            raw = getattr(source, "feature_value_expression", None)
            if self._input_report is not None:
                declared = self._feature(formal)
                default = getattr(declared, "feature_value_expression", None) is not None
                if self._default_report is not None and default != (formal in self._default_report):
                    self._unaccounted_input(declared, scope, "inconsistent default declaration")
                if member is not None:
                    status = "binding" if raw is not None else "blank"
                else:
                    status = "default" if default else "required"
                self._input_report.append(
                    FormalInput(
                        self._write_site(source),
                        status,
                        node.node_id,
                        self._write_site(usage),
                        name,
                        self._write_site(declared),
                        default,
                        formal,
                    )
                )
            if member is None or raw is None:
                if key not in node.unbound_formals or port in node.inputs:
                    self._unaccounted_input(source, scope, "missing unbound formal")
                if member is None and raw is not None:
                    ir = extract_expression_ir(raw)
                    modeled = resolve_modeled_default(
                        serialize_expression(ir) if ir is not None else None
                    )
                    if (
                        metadata.default_value != modeled.value
                        or type(metadata.default_value) is not type(modeled.value)
                        or metadata.unit != modeled.unit_text
                        or metadata.unresolved_default_kind != modeled.unresolved_node_kind
                    ):
                        self._unaccounted_input(source, scope, "default does not match")
                continue
            self._audit_bound_input(source, scope, raw, node.inputs.get(port))

    def _own_inputs(self, usage: Any) -> list[Any]:
        """The inputs view also lists inherited formals. Retain distinct local writes."""
        members = {
            SysideAdapter.element_id(member): member
            for member in getattr(usage, "owned_members", None) or ()
            if self._direction(member) == "in"
        }
        owner_id = SysideAdapter.element_id(usage)
        for member in getattr(usage, "inputs", None) or ():
            owner = semantic_owner(member)
            if owner is not None and SysideAdapter.element_id(owner) == owner_id:
                members[SysideAdapter.element_id(member)] = member
        return list(members.values())

    def _audit_constraint_inputs(self) -> None:
        """Reconstruct admitted constraint operands independently of the pending queues."""
        report = self._constraint_report
        if report is not None:
            self._collect_definition_defaults("ConstraintDefinition", report.defaults)
        for usage in SysideAdapter.elements_of_type(
            self._model, "ConstraintUsage", include_subtypes=True
        ):
            association = self._constraint_association(usage)
            scopes, _ = self._attachment(semantic_owner(usage))
            if association.decision.eligibility is not Eligibility.ADMIT or not scopes:
                if report is not None:
                    report.inactive[association.usage_id] = [
                        self._write_site(member) for member in self._own_inputs(usage)
                    ]
                continue
            definition = self._typed_definition(usage, "ConstraintDefinition", required=False)
            form = self._constraint_source_form(usage)
            for scope in scopes:
                node_id = NodeId(NodeKind.CONSTRAINT, scope, association.usage_id)
                node = self._graph.constraints.get(node_id)
                if node is None or node.node_id != node_id or node.scope != scope:
                    self._unaccounted_input(usage, scope, "missing constraint occurrence")
                metadata = self._constraint_metadata(usage, definition, association)
                if (
                    node.declaration_id != association.usage_id
                    or node.effective_definition_id != association.effective_definition_id
                    or node.eligibility is not Eligibility.ADMIT
                    or node.source_form != form
                    or node.is_negated != metadata["is_negated"]
                    or node.predicate_ir != metadata["predicate_ir"]
                    or node.predicate_source_key != metadata["predicate_source_key"]
                    or node.definition_qualified_name != metadata["definition_qualified_name"]
                    or node.usage_qualified_name != metadata["usage_qualified_name"]
                ):
                    self._unaccounted_input(
                        usage, scope, "constraint predicate or identity changed"
                    )
                if form == "definition_typed":
                    self._audit_constraint_formals(usage, definition, node)
                elif form in ("inline", "requirement_constraint"):
                    self._audit_inline_constraint(usage, node)

    def _audit_constraint_formals(self, usage: Any, definition: Any, node: ConstraintNode) -> None:
        scope = node.scope
        written: dict[DeclarationId, Any] = {}
        for member in self._own_inputs(usage):
            formal = self._effective_formal_for_member(definition, declaration_id_for(member))
            if formal in written:
                first = written[formal]
                name = str(getattr(self._feature(formal), "qualified_name", None) or "input")
                self._diagnose(
                    ElaborationCode.SI_BINDING_AMBIGUOUS,
                    node.node_id,
                    node.display_path,
                    name,
                    f"constraint {node.usage_qualified_name} binds {name} more than once "
                    f"through {first.name!r} and {member.name!r}. Bind each parameter once "
                    "with `in :>> <parameter> = ...;`",
                    reference=node.usage_qualified_name,
                    location=self._source_location(member),
                    reason=SiteReason.ELABORATION_CONSTRAINT_INPUT_FORMAL_REPEATED,
                )
                return
            written[formal] = member
        ports = set()
        unbound = set()
        for formal in self._effective_input_formals(definition).values():
            source = written.get(formal, self._feature(formal))
            port = ConsumerPortId(node.node_id, formal)
            ports.add(port)
            raw = getattr(source, "feature_value_expression", None)
            default = None
            if formal not in written and raw is not None:
                ir = extract_expression_ir(raw)
                default = resolve_modeled_default(
                    serialize_expression(ir) if ir is not None else None
                )
            expected = PortMetadata(
                python_type=self._feature_python_type(formal),
                qualified_name=str(getattr(source, "qualified_name", None) or ""),
                formal_provenance=self._formal_provenance(formal),
                default_value=default.value if default is not None else None,
                unit=default.unit_text if default is not None else None,
                unresolved_default_kind=default.unresolved_node_kind
                if default is not None
                else None,
            )
            name = display_name(str(getattr(source, "name", None) or "input"))
            actual = node.input_metadata.get(port)
            if (
                node.input_names.get(port) != name
                or actual != expected
                or type(actual.default_value) is not type(expected.default_value)
            ):
                self._unaccounted_input(source, scope, "constraint port or default changed")
            report = self._constraint_report
            if report is not None:
                declared = self._feature(formal)
                has_default = getattr(declared, "feature_value_expression", None) is not None
                if has_default != (formal in report.defaults):
                    self._unaccounted_input(declared, scope, "inconsistent constraint default")
                if formal in written:
                    status = "binding" if raw is not None else "blank"
                else:
                    status = "default" if has_default else "required"
                report.inputs.append(
                    FormalInput(
                        self._write_site(source),
                        status,
                        node.node_id,
                        self._write_site(usage),
                        name,
                        self._write_site(declared),
                        has_default,
                        formal,
                    )
                )
            if formal not in written or raw is None:
                unbound.add(formal)
            else:
                self._audit_bound_input(source, scope, raw, node.inputs.get(port), constraint=True)
        if (
            ports != node.input_names.keys()
            or ports != node.input_metadata.keys()
            or {p for p in ports if p.formal not in unbound} != node.inputs.keys()
            or set(node.unbound_formals) != unbound
            or len(node.unbound_formals) != len(unbound)
        ):
            self._unaccounted_input(usage, scope, "constraint input inventory changed")

    def _audit_inline_constraint(self, usage: Any, node: ConstraintNode) -> None:
        raw = getattr(usage, "result_expression", None)
        if raw is None:
            self._unaccounted_input(usage, node.scope, "missing inline predicate")
        site = self._site_for_expression(node.declaration_id.value, raw)
        ports = set()
        for use in self._inventory.require_exact(site):
            leaf = use.path.leaf
            formal = DeclarationId(leaf.element_id)
            port = ConsumerPortId(node.node_id, formal)
            ports.add(port)
            names = use.path.resolved_member_names
            name = names[-1] if names else leaf.element_name
            expected = PortMetadata(
                python_type=self._feature_python_type(formal),
                qualified_name=leaf.qualified_name,
                formal_provenance=self._formal_provenance(formal),
            )
            if node.input_names.get(port) != name or node.input_metadata.get(port) != expected:
                self._unaccounted_input(usage, node.scope, f"wrong inline operand {name!r}")
            if self._constraint_report is not None:
                origin = self._write_site(usage)
                self._constraint_report.inputs.append(
                    FormalInput(
                        origin,
                        "inline",
                        node.node_id,
                        origin,
                        name,
                        self._write_site(self._feature(formal)),
                        formal_id=formal,
                    )
                )
            self._audit_producer(usage, node.scope, use, node.inputs.get(port))
        if (
            node.unbound_formals
            or ports != node.inputs.keys()
            or ports != node.input_metadata.keys()
            or ports != node.input_names.keys()
        ):
            self._unaccounted_input(usage, node.scope, "inline constraint input inventory changed")

    def _audit_bound_input(
        self,
        source: Any,
        scope: ScopeId,
        raw: Any,
        actual: InputRef | None,
        *,
        constraint: bool = False,
    ) -> None:
        expression = self._without_unit_annotation(raw)
        if is_literal_node(expression):
            value = extract_literal_value(expression)
            if (
                not isinstance(actual, LiteralInput)
                or type(value) is not type(actual.value)
                or actual.value != value
            ):
                self._unaccounted_input(source, scope, "literal does not match")
            return
        site = self._site_for_expression(declaration_id_for(source).value, raw)
        uses = self._inventory.require_exact(site)
        if len(uses) != 1:
            self._unaccounted_input(source, scope, "missing exact binding evidence")
        if constraint:
            shared = self._local_calc_input(uses[0], scope)
            if shared is not None:
                if shared != actual:
                    self._unaccounted_input(source, scope, "wrong calculation input producer")
                return
        self._audit_producer(source, scope, uses[0], actual)

    def _audit_producer(
        self, source: Any, scope: ScopeId, use: ExactReferenceUse, actual: InputRef | None
    ) -> None:
        try:
            edges = self._resolve_semantic_reference(
                use.path, scope, plural=use.plural, no_prefix=use.form == "bare"
            )
            if len(edges) != 1 or actual != self._follow_alias(edges[0], set()):
                self._unaccounted_input(source, scope, "wrong or missing producer")
        except _ReferenceResolutionError:
            self._unaccounted_input(source, scope, "unresolved producer")

    def _unaccounted_input(self, source: Any, scope: ScopeId, detail: str) -> Never:
        reference = self._writer_description(source)
        raise ElaborationInvariantError(
            ElaborationCode.SI_INTERNAL_DEFECT,
            f"unaccounted input {reference!r} in {self._scope_display[scope]!r} ({detail})",
            reference=reference,
            location=self._source_location(source),
        )

    def _finish_readiness(self) -> None:
        self._readiness.sort(
            key=lambda finding: (
                finding.usage_qualified_name,
                finding.param_name,
                finding.code.value,
            )
        )
        if self._strict and self._readiness:
            raise ElaborationError(self._readiness)

    def _diagnose(
        self,
        code: ElaborationCode | ReadinessCode,
        consumer: NodeId | None,
        consumer_display: str,
        param_name: str | None,
        detail: str,
        *,
        reference: str | None = None,
        location: tuple[str, int] | None = None,
        reason: SiteReason | None = None,
    ) -> None:
        diagnostic = Diagnostic(
            code=code,
            consumer=consumer,
            consumer_display=consumer_display,
            param_name=param_name,
            detail=detail,
            reference=reference,
            source_file=location[0] if location is not None else None,
            source_line=location[1] if location is not None else None,
            reason=reason,
        )
        if diagnostic not in self._graph.diagnostics:
            self._graph.diagnostics.append(diagnostic)
