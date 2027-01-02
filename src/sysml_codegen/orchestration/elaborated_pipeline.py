"""The complete route through the exact-ID elaborator.

This is the shipped authority.  It was Item-5 dual-run evidence while the
string-resolution builder was still in the tree; that builder is retired, so
there is no other route left to compare against.

``elaborate_admitted_sources`` is the front half of the capture route, taken
from an admitted source set rather than from raw caller paths.  The live route
deliberately does not share it (the route-parity comparison needs independent
arms; ``tests/conformance/test_snapshot_v6_routes.py`` pins the split), but both
arms render ``source_file`` the same way: every graph node carries the portable
``root-N/<relpath>`` referent, each route deriving it from the evidence it has —
the caller's model roots live, the sealed admission manifest during capture.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from enum import StrEnum
from pathlib import Path
from typing import TYPE_CHECKING, Any

from agentic_mbse import SemanticEvidenceCode, SemanticEvidenceError
from agentic_mbse.sysml.syside_adapter import get_syside

from sysml_codegen.analysis.source_referent import map_live_source_referent
from sysml_codegen.core.errors import (
    CodeGenerationError,
    GenerationCode,
    ParserIssue,
    SysMLParsingError,
)
from sysml_codegen.elaboration import (
    Diagnostic,
    ElaborationCode,
    ElaborationDiagnosticError,
    ElaborationError,
    GraphValidationError,
    project,
)
from sysml_codegen.elaboration.attribute_writes import (
    AttributeWrite,
    ConstraintInputs,
    DefinitionDefault,
    FormalInput,
    Membership,
    explain,
    explain_constraints,
    explain_inputs,
    explain_memberships,
    explain_projection,
)
from sysml_codegen.elaboration.calculation_members import Body, explain_members
from sysml_codegen.elaboration.diagnostics import ElaborationInvariantError, SiteReason
from sysml_codegen.elaboration.elaborate import (
    _build_instance_graph,
    relay_public_failures,
    unexpected_public_failure,
)
from sysml_codegen.elaboration.expression_evidence import (
    ExpressionInventoryError,
    build_expression_evidence_inventory,
)
from sysml_codegen.elaboration.graph import (
    AttrNode,
    CalcNode,
    ConstraintNode,
    ConstraintUsageRecord,
    InstanceGraph,
)
from sysml_codegen.elaboration.identity import DeclarationId
from sysml_codegen.elaboration.source_values import explain_values
from sysml_codegen.extraction.errors import ExactTypeError
from sysml_codegen.extraction.extractor import SysMLDataExtractor
from sysml_codegen.extraction.source_manifest import SourceAdmission, syside_source_path
from sysml_codegen.resolution.models import ComputationGraph

if TYPE_CHECKING:
    from sysml_codegen.extraction.source_evidence import ReadinessFinding

__all__ = [
    "FailedLoad",
    "LiveLoad",
    "LoadFailureKind",
    "attribute_writes",
    "source_values",
    "constraint_inputs",
    "membership_lists",
    "build_elaborated_pipeline",
    "elaborate_admitted_sources",
    "elaborate_live_load",
    "elaborate_loaded_extractor",
    "elaborate_model_paths",
    "load_live_models",
    "require_executable_content",
]


#: A parser message can carry a whole grammar dump. The refusal keeps the head of
#: it, marked, rather than either dropping the parser's own words or pasting a
#: page of token names into one log line.
_PARSE_MESSAGE_LIMIT = 240
_PARSE_DIAGNOSTIC_LIMIT = 5


def _portable_source(
    raw: str | None,
    *,
    referents: Mapping[str, str],
    model_roots: Sequence[Path],
) -> str | None:
    """Name a parser-reported file the way the rest of the boundary names it."""
    if not raw:
        return None
    mapped = referents.get(raw) or referents.get(str(Path(raw).resolve()))
    if mapped is not None:
        return mapped
    try:
        return map_live_source_referent(raw, list(model_roots))
    except ValueError:
        return Path(raw).name


def _parse_diagnostics(
    diagnostics: Any,
    *,
    referents: Mapping[str, str],
    model_roots: Sequence[Path],
) -> tuple[str, tuple[ParserIssue, ...], int]:
    """Render and record the parser's own error diagnostics, at their own measured sites.

    The parser knows exactly which file and line refused; before this, the
    refusal named only the roots the caller passed and the real site reached the
    user as a bare ``print``. Nothing here is defaulted: a diagnostic without a
    file or line contributes neither.
    """
    errors = list(getattr(diagnostics, "errors", ()) or ())
    rendered: list[str] = []
    issues: list[ParserIssue] = []
    for diagnostic in errors[:_PARSE_DIAGNOSTIC_LIMIT]:
        source = _portable_source(
            getattr(diagnostic, "filename", None),
            referents=referents,
            model_roots=model_roots,
        )
        line = getattr(diagnostic, "line", None)
        column = getattr(diagnostic, "col", None)
        where = source if source is not None else ""
        if source is not None and isinstance(line, int):
            where = f"{source}:{line}" + (f":{column}" if isinstance(column, int) else "")
        message = str(getattr(diagnostic, "message", diagnostic))
        if len(message) > _PARSE_MESSAGE_LIMIT:
            message = message[:_PARSE_MESSAGE_LIMIT] + "…"
        code = getattr(diagnostic, "code", None)
        issues.append(
            ParserIssue(
                str(code) if code else None,
                source,
                line if isinstance(line, int) else None,
                column if isinstance(column, int) else None,
            )
        )
        label = f"({code}) " if code else ""
        rendered.append(f"{where}: {label}{message}" if where else f"{label}{message}")
    omitted = len(errors) - len(issues)
    if omitted:
        rendered.append(f"(+{omitted} more)")
    return "; ".join(rendered), tuple(issues), omitted


def build_elaborated_pipeline(model_paths: list[Path]) -> ComputationGraph:
    """Load, elaborate, and project one model through only the exact-ID route."""
    return project(elaborate_model_paths(model_paths))


@dataclass(frozen=True)
class LiveLoad:
    """Live models SysIDE loaded without errors: what elaboration reads."""

    extractor: SysMLDataExtractor
    model_paths: tuple[Path, ...]
    #: Every loaded document path, raw and resolved, → its portable ``root-N/<path>`` referent.
    source_referents: Mapping[str, str]


class LoadFailureKind(StrEnum):
    #: SysIDE loaded the files and reported error diagnostics.
    PARSE_ERRORS = "parse_errors"
    #: The load itself failed, or a loaded document lies outside the model roots.
    NOT_LOADED = "not_loaded"


@dataclass(frozen=True)
class FailedLoad:
    """Live models that did not load cleanly, carrying the refusal elaboration raises for them."""

    kind: LoadFailureKind
    error: SysMLParsingError | ElaborationDiagnosticError


def load_live_models(model_paths: Sequence[Path]) -> LiveLoad | FailedLoad:
    """Load live models once, without raising.

    The one SysIDE load a command makes. A load that fails is returned as a ``FailedLoad``
    whose error is exactly the refusal ``elaborate_model_paths`` raises for it. It counts as
    parse errors when SysIDE reported error diagnostics, and as not loaded otherwise.
    """
    paths = list(model_paths)
    try:
        extractor = SysMLDataExtractor(paths)
    except Exception as error:
        return _unclassified_load_failure(error)
    try:
        return _load_live_models(extractor, paths)
    except SysMLParsingError as error:
        diagnostics = extractor.diagnostics
        if diagnostics is not None and diagnostics.contains_errors():
            return FailedLoad(LoadFailureKind.PARSE_ERRORS, error)
        return FailedLoad(LoadFailureKind.NOT_LOADED, error)
    except Exception as error:
        return _unclassified_load_failure(error)


def _unclassified_load_failure(error: Exception) -> FailedLoad:
    failure = unexpected_public_failure(error)
    failure.__cause__ = error
    return FailedLoad(LoadFailureKind.NOT_LOADED, failure)


def _load_live_models(extractor: SysMLDataExtractor, model_paths: list[Path]) -> LiveLoad:
    """Implementation under the total load boundary: every refusal raises."""
    try:
        if not extractor.load_models():
            detail, issues, omitted = _parse_diagnostics(
                extractor.diagnostics, referents={}, model_roots=model_paths
            )
            raise SysMLParsingError(
                "Failed to load SysML models: " + detail, issues=issues, omitted=omitted
            )
    except ValueError as error:
        raise SysMLParsingError(f"Failed to load SysML models: {error}") from error
    if extractor.diagnostics is None:
        raise SysMLParsingError("SysML validation diagnostics are unavailable after model loading")

    return LiveLoad(
        extractor=extractor,
        model_paths=tuple(model_paths),
        source_referents=_live_source_referents(extractor.model, tuple(model_paths)),
    )


def elaborate_live_load(loaded: LiveLoad, *, strict: bool = True) -> InstanceGraph:
    """Elaborate an already-loaded live model set through the sole evidence bridge."""
    return elaborate_loaded_extractor(
        loaded.extractor,
        model_paths=loaded.model_paths,
        source_referents=loaded.source_referents,
        strict=strict,
    )


def elaborate_model_paths(model_paths: list[Path], *, strict: bool = True) -> InstanceGraph:
    """Load and elaborate live models, stopping at the exact instance graph.

    The projection half is deliberately not here: a caller that seals the graph
    before projecting (``orchestration/exact_pipeline_context.py``) needs the
    graph itself, and a caller that only wants the public surface takes
    ``build_elaborated_pipeline``. Both reach the elaborator by this one path.
    """
    loaded = load_live_models(model_paths)
    if isinstance(loaded, FailedLoad):
        raise loaded.error
    with relay_public_failures():
        return elaborate_live_load(loaded, strict=strict)


def require_executable_content(graph: InstanceGraph, calc_definitions: Sequence[object]) -> None:
    """Refuse a model that carries nothing this pipeline could ever execute.

    The gate is graph-level emptiness — no calculation, no constraint, and no
    calculation definition — not the presence of a ``calc def`` on its own. That
    follows the B37-01 ruling (recovery plan, Phase 2): modeled aggregation is
    executable, so a model whose only computation is an aggregation expression is
    legitimate even though the legacy pre-elaboration ``calc def`` check refuses
    it. Both routes in this module share this one gate so capture cannot seal
    something the live route would reject.
    """
    if not graph.calcs and not graph.constraints and not calc_definitions:
        raise CodeGenerationError(
            "No calculation, constraint, or calculation definition found in models. "
            "There is nothing to generate: check that the model paths include the "
            "library and design files you meant to load.",
            code=GenerationCode.NOTHING_TO_GENERATE,
            reason=SiteReason.ELABORATION_NO_EXECUTABLE_CONTENT,
        )


def elaborate_admitted_sources(
    admission: SourceAdmission,
    *,
    strict: bool = True,
) -> InstanceGraph:
    """Parse one admitted staged source set and return its exact instance graph.

    SysIDE only ever sees the private staged copies, so a source edited during
    the run cannot slip into the parsed model. After parsing, the admission
    re-checks the stage, the parsed document set, and the original tree; then
    every node's ``source_file`` is rewritten from its staged absolute path to
    the portable referent the manifest names it by.
    """
    with relay_public_failures():
        return _elaborate_admitted_sources(admission, strict=strict)


def _elaborate_admitted_sources(
    admission: SourceAdmission,
    *,
    strict: bool,
) -> InstanceGraph:
    """Implementation under the total admitted/capture API boundary."""
    extractor = SysMLDataExtractor(
        list(admission.staged_files),
        source_referents=admission.staged_to_referent,
    )
    try:
        if not extractor.load_models():
            # The staged copies are a private implementation detail: a refusal
            # names the file the modeller wrote, by its manifest referent.
            detail, issues, omitted = _parse_diagnostics(
                extractor.diagnostics, referents=admission.staged_to_referent, model_roots=()
            )
            raise SysMLParsingError(
                "Failed to load admitted SysML sources: " + detail, issues=issues, omitted=omitted
            )
    except ValueError as error:
        raise SysMLParsingError(f"Failed to load admitted SysML sources: {error}") from error
    if extractor.diagnostics is None:
        raise SysMLParsingError("SysML validation diagnostics are unavailable after model loading")

    graph = elaborate_loaded_extractor(
        extractor,
        model_paths=admission.staged_files,
        source_referents=admission.staged_to_referent,
        strict=strict,
    )
    admission.verify_after_parse(extractor.model)
    return graph


def membership_lists(loaded: LiveLoad) -> dict[str, Any]:
    records: list[Membership] = []
    elaborate_loaded_extractor(
        loaded.extractor,
        model_paths=loaded.model_paths,
        source_referents=loaded.source_referents,
        strict=True,
        memberships=records,
    )
    return explain_memberships(records, lambda raw: _lookup_referent(raw, loaded.source_referents))


def constraint_inputs(
    loaded: LiveLoad,
    *,
    targets: Sequence[str] | None = None,
) -> dict[str, Any]:
    report = ConstraintInputs()
    graph = elaborate_loaded_extractor(
        loaded.extractor,
        model_paths=loaded.model_paths,
        source_referents=loaded.source_referents,
        strict=True,
        constraint_inputs=report,
    )
    return explain_constraints(
        graph, report, lambda raw: _lookup_referent(raw, loaded.source_referents), targets
    )


def source_values(loaded: LiveLoad) -> dict[str, Any]:
    """Return the comparison even if it stops construction of the graph."""
    report: dict[str, Any] = {}
    try:
        elaborate_loaded_extractor(
            loaded.extractor,
            model_paths=loaded.model_paths,
            source_referents=loaded.source_referents,
            strict=True,
            source_report=report,
        )
    except ElaborationDiagnosticError:
        # The bridge supplies this report only after the ordinary graph checks.
        if not report:
            raise
    return report


def _require_accounted(report: dict[str, Any]) -> None:
    """The report already carries portable names and locations from this load."""
    results = report["results"]
    problems = []
    for kind, section in (("assignment", report), ("result", results)):
        for row in section["values"]:
            if row["status"] in {"inconsistent", "unaccounted"}:
                problems.append(
                    (
                        row["status"],
                        kind if row["name"] else f"anonymous {row.get('kind', kind)} {kind}",
                        row["name"] or row.get("owner"),
                        row["file"],
                        row["line"],
                    )
                )
    for missing in results["missing"]:
        problems.append(("missing", "constraint", missing, None, None))
    # Prefer the authored declaration when the same loss is visible from
    # both sides. Inspection includes all errors from both comparisons.
    if not problems:
        problems.extend(
            (issue["problem"], "effective writer", issue["name"], issue["file"], issue["line"])
            for issue in report["targets"]["issues"]
        )
        problems.extend(
            (issue["problem"], "input", issue["name"], issue["file"], issue["line"])
            for issue in report["ports"]["issues"]
        )
    if problems:
        raise ElaborationDiagnosticError(
            tuple(
                Diagnostic(
                    code=ElaborationCode.SI_EVIDENCE_INCOMPLETE,
                    consumer=None,
                    consumer_display="source-values",
                    reason=SiteReason.SOURCE_VALUE_UNACCOUNTED,
                    param_name=None,
                    detail=f"{status} {kind} for {name or '<anonymous>'}",
                    reference=name,
                    source_file=path,
                    source_line=line,
                )
                for status, kind, name, path, line in problems
            )
        )


def attribute_writes(
    loaded: LiveLoad,
    *,
    calculation_inputs: bool = False,
    definition_defaults: bool = False,
    calculation_members: bool = False,
    projected: bool = False,
    targets: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Use the ordinary live route. Publish nothing until strict validation finishes."""
    bodies: dict[DeclarationId, Body] | None = {} if calculation_members else None
    definition_defaults = definition_defaults or calculation_members
    writes: list[AttributeWrite] = []
    records: list[FormalInput] | None = [] if calculation_inputs or definition_defaults else None
    defaults: dict[DeclarationId, DefinitionDefault] | None = {} if definition_defaults else None
    graph = elaborate_loaded_extractor(
        loaded.extractor,
        model_paths=loaded.model_paths,
        source_referents=loaded.source_referents,
        strict=True,
        writes=writes,
        calculation_inputs=records,
        definition_defaults=defaults,
        calculation_members=bodies,
    )
    document = explain(graph, writes, lambda raw: _lookup_referent(raw, loaded.source_referents))
    if projected or targets is not None or records is not None:
        document = explain_projection(document, graph, targets)
    if records is not None:
        document = explain_inputs(
            document,
            records,
            lambda raw: _lookup_referent(raw, loaded.source_referents),
            defaults,
            include_formal_ids=bodies is not None,
        )
    if bodies is not None:
        return explain_members(
            document, graph, bodies, lambda raw: _lookup_referent(raw, loaded.source_referents)
        )
    return document


def elaborate_loaded_extractor(
    extractor: SysMLDataExtractor,
    *,
    model_paths: Sequence[Path],
    source_referents: Mapping[str, str],
    strict: bool,
    writes: list[AttributeWrite] | None = None,
    calculation_inputs: list[FormalInput] | None = None,
    definition_defaults: dict[DeclarationId, DefinitionDefault] | None = None,
    calculation_members: dict[DeclarationId, Body] | None = None,
    constraint_inputs: ConstraintInputs | None = None,
    memberships: list[Membership] | None = None,
    source_report: dict[str, Any] | None = None,
) -> InstanceGraph:
    """Extract and elaborate one loaded model through the sole evidence bridge."""
    if extractor.diagnostics is None:
        raise SysMLParsingError("SysML validation diagnostics are unavailable after model loading")
    try:
        # The inventory is first, and it is the whole point of the ordering. It acquires
        # every production expression site's references and refuses an authored index
        # here — before extraction, before the elaborator, before an instance graph
        # exists. Refusing later would name the defect after whichever check happened to
        # fire first, which is how an unimplemented capability came to be reported as an
        # occurrence problem.
        inventory = build_expression_evidence_inventory(extractor.model)
        calc_definitions = extractor.extract_calculation_definitions()
        # Collect all six kinds on this graph. Preserve explicit empty containers
        # supplied by the more detailed inspection commands.
        writes = [] if writes is None else writes
        calculation_inputs = [] if calculation_inputs is None else calculation_inputs
        calculation_members = {} if calculation_members is None else calculation_members
        definition_defaults = {} if definition_defaults is None else definition_defaults
        constraint_inputs = ConstraintInputs() if constraint_inputs is None else constraint_inputs
        memberships = [] if memberships is None else memberships
        graph = _build_instance_graph(
            extractor.model,
            calc_definitions,
            inventory=inventory,
            validation_diagnostics=extractor.diagnostics.validation,
            writes=writes,
            calculation_inputs=calculation_inputs,
            definition_defaults=definition_defaults,
            calculation_members=calculation_members,
            constraint_inputs=constraint_inputs,
            memberships=memberships,
            strict=strict,
            source_referents=source_referents,
        )
        require_executable_content(graph, calc_definitions)
    except SemanticEvidenceError as error:
        raise ElaborationDiagnosticError(
            (_semantic_evidence_diagnostic(error, source_referents),)
        ) from error
    except ElaborationError as error:
        raise ElaborationError(
            tuple(_readiness_with_referent(item, source_referents) for item in error.findings)
        ) from error
    except ExpressionInventoryError as error:
        raise ElaborationDiagnosticError(
            (
                _diagnostic_with_referent(
                    Diagnostic(
                        code=ElaborationCode.SI_EVIDENCE_INCOMPLETE,
                        consumer=None,
                        consumer_display=error.reference or "<model>",
                        param_name=None,
                        detail=f"expression_evidence: {error.detail}",
                        reference=error.reference,
                        source_file=(error.location[0] if error.location is not None else None),
                        source_line=(error.location[1] if error.location is not None else None),
                        reason=error.reason,
                    ),
                    source_referents,
                ),
            )
        ) from error
    except ExactTypeError as error:
        raise ElaborationDiagnosticError(
            (
                _diagnostic_with_referent(
                    Diagnostic(
                        code=error.code,
                        consumer=None,
                        consumer_display=error.reference or "<model>",
                        param_name=None,
                        detail=f"{error.operation}: {error.detail}",
                        reference=error.reference,
                        source_file=(error.location[0] if error.location is not None else None),
                        source_line=(error.location[1] if error.location is not None else None),
                        reason=error.reason,
                    ),
                    source_referents,
                ),
            )
        ) from error
    except ElaborationInvariantError as error:
        raise ElaborationDiagnosticError(
            (
                _diagnostic_with_referent(
                    Diagnostic(
                        code=error.code,
                        consumer=None,
                        consumer_display="<model>",
                        param_name=None,
                        detail=error.detail,
                        reference=error.reference,
                        source_file=(error.location[0] if error.location is not None else None),
                        source_line=(error.location[1] if error.location is not None else None),
                        reason=error.reason,
                    ),
                    source_referents,
                ),
            )
        ) from error
    except GraphValidationError as error:
        graph_diagnostics = tuple(
            _diagnostic_with_referent(diagnostic, source_referents)
            for diagnostic in error.diagnostics
        )
        raise ElaborationDiagnosticError(graph_diagnostics) from error
    except CodeGenerationError:
        # This is already a formed public refusal (for example the established
        # empty-model error). Preserve its code, type, message, and caller routing.
        raise
    except Exception as error:
        raise unexpected_public_failure(error) from error

    _rewrite_sources_as_referents(graph, source_referents)
    _rewrite_exclusion_locations(graph)
    if not strict and graph.diagnostics:
        # A caller inspecting an already refused partial graph must see its
        # original diagnostics. Its value records need not be complete.
        return graph
    report = explain_values(
        extractor.model,
        graph,
        lambda raw: _lookup_referent(raw, source_referents),
        writes,
        calculation_inputs,
        definition_defaults,
        calculation_members,
        constraint_inputs,
        memberships,
    )
    if source_report is not None:
        source_report.update(report)
    _require_accounted(report)
    return graph


def _live_source_referents(model: Any, model_paths: Sequence[Path]) -> dict[str, str]:
    """Bind every loaded live document path to its portable caller-root referent."""
    syside = get_syside()
    referents: dict[str, str] = {}
    for raw_source in model.uris(syside.DocumentKind.MODEL):
        raw_text = str(raw_source)
        try:
            referent = map_live_source_referent(raw_text, list(model_paths))
        except ValueError as error:
            raise SysMLParsingError(
                f"elaborated source {raw_text!r} is outside the supplied model roots"
            ) from error
        referents[raw_text] = referent
        referents[str(Path(raw_text).resolve())] = referent
    return referents


#: The closed code mapping. Evidence that could not be acquired is incomplete evidence;
#: an authored index is complete evidence for a capability this subset does not have, and
#: it keeps the existing valid-but-unimplemented name (design D8).
_EVIDENCE_CODES = {
    SemanticEvidenceCode.INDEXED_REFERENCE_UNSUPPORTED: (
        ElaborationCode.SI_INDEXED_SOURCE_UNSUPPORTED
    ),
    SemanticEvidenceCode.EXPRESSION_KIND_UNSUPPORTED: (
        ElaborationCode.SI_EXPRESSION_SOURCE_UNSUPPORTED
    ),
}

#: Total over ``SemanticEvidenceCode``: a relayed agentic-mbse refusal carries no site
#: reason of its own, so its code names it (EXEC-SUBSET-CONTRACT Item 2a D8).
_EVIDENCE_REASONS = {
    SemanticEvidenceCode.METATYPE_CHECK_FAILED: SiteReason.EVIDENCE_METATYPE_CHECK_FAILED,
    SemanticEvidenceCode.EXPRESSION_KIND_UNSUPPORTED: (
        SiteReason.EVIDENCE_EXPRESSION_KIND_UNSUPPORTED
    ),
    SemanticEvidenceCode.OPERAND_ITERATION_FAILED: SiteReason.EVIDENCE_OPERAND_ITERATION_FAILED,
    SemanticEvidenceCode.EXPRESSION_DEPTH_EXHAUSTED: (
        SiteReason.EVIDENCE_EXPRESSION_DEPTH_EXHAUSTED
    ),
    SemanticEvidenceCode.RESOLVED_TARGET_MISSING: SiteReason.EVIDENCE_RESOLVED_TARGET_MISSING,
    SemanticEvidenceCode.DOCUMENT_TIER_MISSING: SiteReason.EVIDENCE_DOCUMENT_TIER_MISSING,
    SemanticEvidenceCode.DOCUMENT_TIER_UNKNOWN: SiteReason.EVIDENCE_DOCUMENT_TIER_UNKNOWN,
    SemanticEvidenceCode.RESOLVED_LEAF_MISSING: SiteReason.EVIDENCE_RESOLVED_LEAF_MISSING,
    SemanticEvidenceCode.INDEXED_REFERENCE_UNSUPPORTED: (
        SiteReason.EVIDENCE_INDEXED_REFERENCE_UNSUPPORTED
    ),
}


def _readiness_with_referent(
    finding: ReadinessFinding,
    source_referents: Mapping[str, str],
) -> ReadinessFinding:
    """Return one finding with a portable source referent; every other field is kept."""
    if finding.source_file is None:
        return finding
    return replace(finding, source_file=_lookup_referent(finding.source_file, source_referents))


def _semantic_evidence_diagnostic(
    error: SemanticEvidenceError,
    source_referents: Mapping[str, str],
) -> Diagnostic:
    return _diagnostic_with_referent(
        Diagnostic(
            code=_EVIDENCE_CODES.get(error.code, ElaborationCode.SI_EVIDENCE_INCOMPLETE),
            consumer=None,
            consumer_display=error.reference or "<model>",
            param_name=None,
            detail=f"{error.operation}: {error.detail}",
            reference=error.reference,
            source_file=(error.location[0] if error.location is not None else None),
            source_line=(error.location[1] if error.location is not None else None),
            reason=_EVIDENCE_REASONS[error.code],
        ),
        source_referents,
    )


def _diagnostic_with_referent(
    diagnostic: Diagnostic,
    source_referents: Mapping[str, str],
) -> Diagnostic:
    """Return one diagnostic with a portable source referent, failing closed.

    Every other field, ``reason`` included, is kept.
    """
    if diagnostic.source_file is None:
        return diagnostic
    return replace(
        diagnostic, source_file=_lookup_referent(diagnostic.source_file, source_referents)
    )


def _rewrite_sources_as_referents(
    graph: InstanceGraph,
    source_referents: Mapping[str, str],
) -> None:
    for nodes in (graph.attrs, graph.calcs, graph.constraints):
        for node in nodes.values():
            node.source_file = _referent_for(node, source_referents)
    # The usage tier carries a source location too, and it is sealed into the snapshot
    # and the catalog. Left as the staged absolute path it would make the captured bytes
    # vary by capture machine and disagree with the live route on the same model.
    for record in graph.constraint_usages.values():
        record.source_file = _referent_for(record, source_referents)
    graph.diagnostics = [
        _diagnostic_with_referent(diagnostic, source_referents) for diagnostic in graph.diagnostics
    ]


def _rewrite_exclusion_locations(graph: InstanceGraph) -> None:
    """Re-render every excluded constraint's location against a portable referent.

    ``exclusion_location`` carries a source path into the sealed constraint
    catalog, and the elaborator builds it from the raw parser path it happened
    to be handed — the checkout directory live, and the private staging
    directory during a capture. Both are absolute, both reach the catalog
    fingerprint and through it the model contract's semantic fingerprint, so a
    package built at a different path authenticated as a different model. Both
    routes rewrite ``source_file`` to the portable referent first, so the
    location is re-rendered from it here.
    """
    for node in graph.constraints.values():
        if node.exclusion_location is None:
            continue
        node.exclusion_location = f"{node.source_file}:{node.source_line}"


def _referent_for(
    node: AttrNode | CalcNode | ConstraintNode | ConstraintUsageRecord,
    source_referents: Mapping[str, str],
) -> str:
    return _lookup_referent(node.source_file, source_referents)


def _lookup_referent(raw_source: str, source_referents: Mapping[str, str]) -> str:
    path = syside_source_path(raw_source)
    referent = source_referents.get(path)
    if referent is None:
        referent = source_referents.get(str(Path(path).resolve()))
    if referent is None:
        raise SysMLParsingError(
            f"elaborated source {raw_source!r} is outside the declared source set"
        )
    return referent
