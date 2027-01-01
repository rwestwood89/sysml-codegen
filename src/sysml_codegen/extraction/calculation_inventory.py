"""Cross-check extracted calculation bodies against the loaded model's feature index."""

from collections import defaultdict
from collections.abc import Sequence
from typing import Any, NoReturn
from uuid import UUID

from agentic_mbse.sysml.syside_adapter import SysideAdapter

from sysml_codegen.core.qualified_names import sanitize_name
from sysml_codegen.elaboration.diagnostics import (
    ElaborationCode,
    ElaborationInvariantError,
    SiteReason,
)
from sysml_codegen.extraction.data_models import CalculationDefinitionData
from sysml_codegen.extraction.errors import ExactExtractionError


def _unsupported(definition: str, member: Any, issue: str) -> NoReturn:
    name = getattr(member, "name", None) or "<anonymous>"
    raise ExactExtractionError(
        f"Calculation {definition} cannot represent {name!r}: {issue}",
        reference=str(member.qualified_name or f"{definition}::{name}"),
        location=SysideAdapter.get_source_location(member),
        reason=SiteReason.EXTRACTION_CALC_MEMBER_UNSUPPORTED,
    )


def _mismatch(owner: Any, issue: str) -> NoReturn:
    name = str(owner.qualified_name)
    raise ElaborationInvariantError(
        ElaborationCode.SI_INTERNAL_DEFECT,
        f"Extracted calculation {name} disagrees with its declarations: {issue}",
        reference=name,
        location=SysideAdapter.get_source_location(owner),
    )


def _check_body(owner: Any, features: list[Any], data: CalculationDefinitionData) -> None:
    definition = str(owner.qualified_name)
    # A calculation can replace a prefix of its parent's parameters by position.
    # The remaining parameters, local values and defaults are absent from the
    # owned-feature payload. Only the implicit SysML library base is supported.
    for relationship in owner.owned_specializations:
        if not relationship.is_implied:
            parent = getattr(relationship.general, "qualified_name", None)
            _unsupported(
                definition,
                owner,
                f"explicit calculation specialization of {parent} requires inherited "
                "parameters and defaults. Declare a standalone calculation instead.",
            )
    names: dict[UUID, str] = {}
    inputs: dict[UUID, str] = {}
    outputs: dict[UUID, str] = {}
    results: dict[UUID, UUID] = {}
    locals_: dict[UUID, UUID] = {}
    manual = set()
    assignments = []
    for feature in features:
        expr = getattr(feature, "feature_value_expression", None)
        direction = str(getattr(feature, "direction", None)).rsplit(".", 1)[-1]
        attr = SysideAdapter.is_instance(feature, "AttributeUsage")
        ref = SysideAdapter.is_instance(feature, "ReferenceUsage")
        if direction == "Inout":
            _unsupported(definition, feature, "inout needs separate input and output ports")
        if direction == "None" and expr is None and not attr:
            continue
        if not (attr or ref):
            # Unvalued structural ports have separate occurrence and port diagnostics.
            if expr is None:
                continue
            _unsupported(definition, feature, "use a scalar attribute or reference for this value")
        if not feature.qualified_name:
            if direction == "None" and ref and expr is not None:
                assignments.append(feature)
                continue
            _unsupported(definition, feature, "give each member a distinct name")
        key = SysideAdapter.element_id(feature)
        names[key] = sanitize_name(feature.name)
        if direction == "In":
            inputs[key] = names[key]
        elif direction == "Out":
            outputs[key] = names[key]
            if expr is None:
                manual.add(feature.name)
            else:
                results[key] = SysideAdapter.element_id(expr)
        elif expr is not None:
            locals_[key] = SysideAdapter.element_id(expr)

    # An assignment following an unvalued output still requires a manual body.
    # A second value for an already defined result must never disappear.
    for assignment in assignments:
        if assignment.name not in manual:
            _unsupported(
                definition, assignment, "write the expression once on the named declaration"
            )
        manual.remove(assignment.name)

    if names != data.member_names_by_id or set(names) != data.all_member_ids:
        _mismatch(owner, f"expected members {sorted(names.values())}")
    for role, expected, ports in (
        ("input", inputs, data.input_attributes),
        ("output", outputs, data.output_attributes),
    ):
        if len(expected) != len(ports) or {(p.element_id, p.name) for p in ports} != set(
            expected.items()
        ):
            _mismatch(owner, f"expected {role} ports {sorted(expected.values())}")
    for role, wanted, found in (
        ("output", results, data.output_expression_asts_by_id),
        ("local", locals_, data.member_expressions_by_id),
    ):
        # Anonymous expression IDs are load-local. Compare inside this load only.
        if wanted != {k: SysideAdapter.element_id(v) for k, v in found.items()}:
            _mismatch(owner, f"expected {role} expressions for {sorted(names[i] for i in wanted)}")


def check_calculation_extraction(model: Any, payloads: Sequence[CalculationDefinitionData]) -> None:
    """Read all direct features independently of the extractor's owned-member filter."""
    owners = list(SysideAdapter.elements_of_type(model, "CalculationDefinition"))
    if not owners and not payloads:
        return
    features: dict[UUID, list[Any]] = defaultdict(list)
    for feature in SysideAdapter.elements_of_type(model, "Feature", include_subtypes=True):
        owner = getattr(feature, "owning_type", None)
        if owner is not None and SysideAdapter.is_instance(owner, "CalculationDefinition"):
            features[SysideAdapter.element_id(owner)].append(feature)
    by_id = {p.element_id: p for p in payloads}
    for owner in owners:
        key = SysideAdapter.element_id(owner)
        if key not in by_id:
            _mismatch(owner, "missing definition")
        _check_body(owner, features[key], by_id[key])
