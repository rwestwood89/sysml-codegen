"""Check the generated assertion evidence before sealing, without importing it.

Compare the files with the prepared render, then check the values in that render against
the graph and the inputs to the renderer. A faulty template can agree with its own files.
The compiler and the prepared coverage account remain the authorities for their results.
"""

from __future__ import annotations

import ast
from typing import TYPE_CHECKING

from sysml_codegen.cli.package_values import _match, _unique
from sysml_codegen.generation.constraint_catalog import predicate_definition_key
from sysml_codegen.generation.module_paths import module_python_path
from sysml_codegen.generation.predicate_compiler import KLEENE_RUNTIME_SOURCE, function_source_only
from sysml_codegen.resolution.models import ModuleKind, ships_constraint_machinery

if TYPE_CHECKING:
    from pathlib import Path

    from sysml_codegen.cli import GenerationConfig
    from sysml_codegen.generation.constraint_plan import ConstraintGenerationPlan
    from sysml_codegen.resolution.models import ComputationGraph, ConstraintCatalogEntry


def _read(path: Path, planned: str | None = None) -> ast.Module:
    source = path.read_text()
    if planned is not None and source != planned:
        raise ValueError("file differs from prepared render")
    tree = ast.parse(source, filename=str(path))
    compile(tree, str(path), "exec", dont_inherit=True)
    return tree


def _body(node: ast.Module | ast.ClassDef) -> list[ast.stmt]:
    return node.body[1:] if ast.get_docstring(node) is not None else node.body


def _statements(label: str, nodes: list[ast.stmt], expected: str) -> None:
    """Compare syntax, retaining duplicate keys, repeated assignments and literal types."""
    wanted = ast.parse(expected).body
    _match(f"{label} statement count", len(wanted), len(nodes))
    for a, b in zip(wanted, nodes, strict=True):
        if ast.dump(a) != ast.dump(b):
            _match(f"{label} line {b.lineno}", ast.unparse(a), ast.unparse(b))
            raise ValueError(f"{label} unexpected syntax on line {b.lineno}")


def _classes(nodes: list[ast.stmt]) -> dict[str, ast.ClassDef]:
    classes = _unique([(node.name, node) for node in nodes if isinstance(node, ast.ClassDef)])
    _match("class count", len(nodes), len(classes))
    return classes


def _class(cls: ast.ClassDef, base: str) -> list[ast.stmt]:
    _match(cls.name, [base], [ast.unparse(b) for b in cls.bases])
    _match(f"{cls.name} options", [], [*cls.decorator_list, *cls.keywords, *cls.type_params])
    return _body(cls)


def _schemas(tree: ast.Module) -> None:
    imports = _body(tree)
    _statements(
        "imports",
        imports[:2],
        """from typing import Literal, Optional
from pydantic import BaseModel, model_validator""",
    )
    classes = _classes(imports[2:])
    _match("schema count", 3, len(classes))
    _statements(
        "ConstraintEvaluation",
        _class(classes["ConstraintEvaluation"], "BaseModel"),
        """
constraint_id: str
actual_value: Optional[bool] = None
status: Literal['satisfied', 'violated', 'indeterminate']
margin: Optional[float] = None
observed: dict[str, float]
""",
    )
    *fields, validator = _class(classes["CoverageAccount"], "BaseModel")
    _statements(
        "CoverageAccount",
        fields,
        """
authored_usage_total: int
applicable_gate_total: int
assessed_gate_count: int
unassessed_gate_count: int
inapplicable_gate_count: int
unassessed_reasons: dict[str, int]
coverage_state: Literal['complete', 'partial', 'none']
""",
    )
    if not isinstance(validator, ast.FunctionDef) or validator.name != "_identities_hold":
        raise ValueError("missing CoverageAccount validator")
    _match(
        "validator",
        ["model_validator(mode='after')"],
        [ast.unparse(d) for d in validator.decorator_list],
    )
    _statements(
        "ConstraintReport",
        _class(classes["ConstraintReport"], "BaseModel"),
        """
catalog_fingerprint: str
assessed_entry_count: int
headline: Literal[
    'violation', 'indeterminate', 'full_satisfaction', 'partial_coverage', 'not_assessed']
coverage: CoverageAccount
results: list[ConstraintEvaluation]
""",
    )


def _interfaces(nodes: list[ast.stmt], name: str, inputs: str, output: str) -> list[ast.stmt]:
    classes = _classes(nodes)
    _match("wrapper classes", 3, len(classes))
    stem = name.removesuffix("Module")
    _statements(name, _class(classes[stem + "Input"], "BaseModel"), inputs)
    _statements(name, _class(classes[stem + "Output"], "MultiOutput"), output)
    return _class(classes[name], f"ModuleBase[{stem}Input, {stem}Output]")


def _assertion(
    nodes: list[ast.stmt],
    name: str,
    inputs: dict[str, str],
    package: str,
    entry: ConstraintCatalogEntry,
    plan: ConstraintGenerationPlan,
) -> None:
    fn, _, args = plan.compiled_predicates[predicate_definition_key(entry)]
    _statements(
        name,
        nodes[:2],
        f"""from {package}.schemas.constraint_types import ConstraintEvaluation
from {package}.modules.constraints.predicates import _finalize_assertion, {fn}""",
    )
    fields = [f"{p}: {kind}" for p, kind in inputs.items()]
    body = _interfaces(nodes[2:], name, "\n".join(fields), "evaluation: ConstraintEvaluation")
    stem = name.removesuffix("Module")
    validate = ", ".join(f"{p}={p}" for p in inputs)
    forward = ", ".join(f"{p}={p}" for p in args)
    observed = ", ".join(f"{p!r}: float({p})" for p in args)
    _statements(
        name,
        body,
        f"""
name: str = {entry.constraint_id.lower()!r}
version: str = 'v0.1'
CONSTRAINT_ID = {entry.constraint_id!r}
def run(self, {", ".join(fields)}) -> ModuleResult[{stem}Output]:
    {stem}Input({validate})
    body = {fn}({forward})
    verdict = _finalize_assertion(body, is_negated={entry.is_negated!r},
                                  expected_value={entry.expected_value!r})
    return ModuleResult(data={stem}Output(evaluation=ConstraintEvaluation(
        constraint_id=self.CONSTRAINT_ID, actual_value=verdict.actual_value,
        status=verdict.status, margin=verdict.margin, observed={{{observed}}})))
""",
    )


def _report(
    nodes: list[ast.stmt],
    name: str,
    inputs: list[str],
    package: str,
    fingerprint: str,
    plan: ConstraintGenerationPlan,
) -> None:
    if plan.coverage is None:
        raise ValueError("missing prepared coverage")
    _statements(
        name,
        nodes[:3],
        f"""
from {package}.schemas.constraint_types import (
    ConstraintEvaluation, ConstraintReport, CoverageAccount)
EXPECTED_IDS = {tuple(inputs)!r}
COVERAGE = {plan.coverage.as_mapping()!r}
""",
    )
    fields = "\n".join(f"{p}: ConstraintEvaluation" for p in inputs) or "pass"
    body = _interfaces(
        nodes[3:],
        name,
        'model_config = {"extra": "forbid"}\n' + fields,
        "constraint_report: ConstraintReport",
    )
    _statements(
        name,
        body[:3],
        f"""
name: str = 'constraint_report_aggregator'
version: str = 'v0.1'
CATALOG_FINGERPRINT = {fingerprint!r}
""",
    )
    _statements(
        name,
        body[3:],
        """
def run(self, **evaluations) -> ModuleResult[ConstraintReportAggregatorOutput]:
    validated = ConstraintReportAggregatorInput(**evaluations)
    results = [getattr(validated, cid) for cid in EXPECTED_IDS]
    statuses = [r.status for r in results]
    coverage = CoverageAccount(**COVERAGE)
    if 'violated' in statuses:
        headline = 'violation'
    elif 'indeterminate' in statuses:
        headline = 'indeterminate'
    elif coverage.unassessed_gate_count == 0 and coverage.assessed_gate_count > 0:
        headline = 'full_satisfaction'
    elif coverage.applicable_gate_total > 0:
        headline = 'partial_coverage'
    else:
        headline = 'not_assessed'
    return ModuleResult(data=ConstraintReportAggregatorOutput(constraint_report=ConstraintReport(
        catalog_fingerprint=self.CATALOG_FINGERPRINT, assessed_entry_count=len(results),
        headline=headline, coverage=coverage, results=results)))
""",
    )


def check_constraint_values(
    graph: ComputationGraph, config: GenerationConfig, plan: ConstraintGenerationPlan | None
) -> None:
    catalog = graph.constraint_catalog
    if catalog is None:
        return
    relative = "modules/constraints/predicates.py"
    root = config.output_path
    try:
        if plan is None or plan.predicates_code is None:
            raise ValueError("missing prepared predicates")
        tree = _read(root / relative, plan.predicates_code)
        sources = [function_source_only(src) for _, src, _ in plan.compiled_predicates.values()]
        _statements("predicates", _body(tree), "\n".join([KLEENE_RUNTIME_SOURCE, *sources]))
        if not ships_constraint_machinery(graph):
            return
        relative = "schemas/constraint_types.py"
        _schemas(_read(root / relative))
        entries = _unique([(e.constraint_id.lower(), e) for e in catalog.concrete_entries])
        for module in graph.modules:
            if module.module_kind not in (ModuleKind.CONSTRAINT, ModuleKind.REPORT_AGGREGATOR):
                continue
            relative = f"modules/{module_python_path(module).full_path}"
            nodes = _body(_read(root / relative, plan.rendered_modules[module.name]))
            _statements(
                "imports",
                nodes[:3],
                """from pydantic import BaseModel
from simkit.config.schema import MultiOutput
from simkit.core.base import ModuleBase, ModuleResult""",
            )
            name = module.module_type.split(".")[-1]
            inputs = [inp.param_name for inp in module.inputs]
            if module.module_kind is ModuleKind.CONSTRAINT:
                types = {inp.param_name: inp.python_type for inp in module.inputs}
                _assertion(nodes[3:], name, types, config.package_name, entries[module.name], plan)
            else:
                _report(nodes[3:], name, inputs, config.package_name, catalog.fingerprint, plan)
    except (KeyError, SyntaxError, ValueError) as error:
        raise ValueError(f"value_mismatch({relative}): {error}") from error
