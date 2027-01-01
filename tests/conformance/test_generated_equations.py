"""The generated wrapper and implementation must agree with the compiled calculation."""

from __future__ import annotations

import pytest

from sysml_codegen.cli import GenerationConfig, emit
from sysml_codegen.cli.prepare import Prepared, SnapshotFile, prepare
from tests.conftest import FIXTURES_DIR


@pytest.fixture(scope="module")
def graphs():
    cases = {}
    for name in ("wi014_toy", "attr_expr_probe"):
        cases[name] = prepare(
            SnapshotFile(FIXTURES_DIR / name / "instance_graph_snapshot.json"), "sample"
        )
        assert isinstance(cases[name], Prepared)
    return cases


ONE = "modules/toy_library/panel_area.py"
BODY = "handwritten/toy_library/panel_area_impl.py"
MULTI = "modules/attrexprprobelibrary/splitcalc.py"
TUPLE = "handwritten/attrexprprobelibrary/splitcalc_impl.py"


@pytest.mark.parametrize(
    "file,old,new",
    [
        (
            ONE,
            "Panel_AreaInput(length=length, width=width)",
            "Panel_AreaInput(length=width, width=length)",
        ),
        (
            ONE,
            "self.validate_and_fill_default(length, width)",
            "self.validate_and_fill_default(width, length)",
        ),
        (ONE, "run_panel_area(validated_inputs)", "run_panel_area(0)"),
        (ONE, "Float(area)", "Float(0.0)"),
        (
            ONE,
            "from sample.handwritten.toy_library.panel_area_impl",
            "from sample.handwritten.toy_library.panel_cost_impl",
        ),
        (ONE, "from sample.primitives import Float", "from other.primitives import Float"),
        (BODY, "inputs.length * inputs.width", "inputs.length + inputs.width"),
        (BODY, "inputs.length * inputs.width", "inputs.length * inputs.length"),
        (BODY, "from sample.modules.", "from other.modules."),
        (BODY, "def run_panel_area(", "def run_other("),
        (BODY, "return (inputs.", "return 0.0\n    return (inputs."),
        (BODY, "return (inputs.", "return ?(inputs."),
        (MULTI, "quarter, half = run_splitcalc", "half, quarter = run_splitcalc"),
        (MULTI, "quarter=quarter", "quarter=half"),
        (MULTI, "data=SplitCalcOutput(", "data=OtherOutput("),
        (TUPLE, "inputs.total / 4.0", "inputs.total / 2.0"),
        (TUPLE, "inputs.total / 4.0", "inputs.total / 4"),
        (TUPLE, "inputs.total / 4.0", "inputs.total / True"),
        (TUPLE, "(inputs.total / 2.0),", ""),
    ],
)
def test_generated_equation_mutation(tmp_path, monkeypatch, graphs, file, old, new):
    prepared = graphs["wi014_toy" if file in (ONE, BODY) else "attr_expr_probe"]
    root = tmp_path / "sample"
    config = GenerationConfig(output_path=root, package_name="sample")
    original = emit._generate_tests

    def change(*args):
        original(*args)
        p = root / file
        text = p.read_text()
        assert old in text
        p.write_text(text.replace(old, new, 1))

    monkeypatch.setattr(emit, "_generate_tests", change)
    failure = emit.emit_package(prepared, config)
    assert failure is not None
    assert failure.refusal.items[0].code.value == "SI_INTERNAL_DEFECT"
    assert f"value_mismatch({file})" in failure.message
    assert not (root / "contracts/package_contract.json").exists()


@pytest.mark.parametrize("mode", ["automatic", "manual", "helper"])
def test_a_bad_template_cannot_certify_its_own_result(tmp_path, monkeypatch, graphs, mode):
    from copy import deepcopy
    from dataclasses import replace

    from sysml_codegen.generation import stencils

    original = graphs["wi014_toy"]
    graph = deepcopy(original.graph)
    prepared = replace(original, graph=graph)
    mod = next(m for m in graph.modules if m.calc_def_name == "Panel_Area")
    ctx = mod.auto_impl_context
    if mode == "manual":
        mod.auto_impl_context = None
    if mode == "helper":
        expr = '_sysml_real("max", inputs.length, inputs.width)'
        mod.auto_impl_context = ctx.model_copy(
            update=dict(
                single_output_expression=expr,
                output_expressions=[
                    ctx.output_expressions[0].model_copy(update=dict(expression=expr))
                ],
            )
        )
    root = tmp_path / "sample"
    config = GenerationConfig(output_path=root, package_name="sample")
    original_writer = stencils.generate_implementation

    def changed(*args):
        text = original_writer(*args)
        if mode == "manual":
            return text.replace("raise NotImplementedError(", "return str(")
        if mode == "helper":
            return text.replace("return max(*arguments)", "return min(*arguments)")
        return text.replace("inputs.length * inputs.width", "inputs.length + inputs.width")

    monkeypatch.setattr("sysml_codegen.generation.generate_implementation", changed)
    failure = emit.emit_package(prepared, config)
    assert failure is not None and f"value_mismatch({BODY})" in failure.message
    assert not (root / "contracts/package_contract.json").exists()
