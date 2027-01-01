"""The seal must describe the Python schema a consumer will actually read."""

import ast

import pytest

from sysml_codegen.cli import GenerationConfig, emit
from sysml_codegen.cli.prepare import Prepared, SnapshotFile, prepare
from sysml_codegen.generation.python_text import doc_content, string_content
from tests.conftest import FIXTURES_DIR


@pytest.fixture(scope="module")
def graphs():
    results = {}
    for name in ("d38_caret", "attr_expr_probe"):
        snap = FIXTURES_DIR / name / "instance_graph_snapshot.json"
        results[name] = prepare(SnapshotFile(snap), "sample")
        assert isinstance(results[name], Prepared)
    return results


PARAM = "schemas/library_params.py"
OUTPUT = "schemas/splitcalc_output.py"
INPUT = "modules/attrexprprobelibrary/splitcalc.py"
QUARTER = '    quarter: float = Field(description="quarter output")'
HALF = '    half: float = Field(description="half output")'


@pytest.mark.parametrize(
    "file,old,new",
    [
        (PARAM, "default=1.0", "default=True"),
        (PARAM, "default=1.0", "default=1"),
        (PARAM, "default=1.0, ", ""),
        (PARAM, "cell[0]", "cell[7]"),
        (PARAM, '"extra": "forbid"', '"extra": "ignore"'),
        (PARAM, '"frozen": True', '"frozen": 1'),
        (OUTPUT, QUARTER, ""),
        (OUTPUT, QUARTER + "\n" + HALF, HALF + "\n" + QUARTER),
        (OUTPUT, "quarter: float = Field(", "quarter: float = Field(default=1, default=2, "),
        (INPUT, "total: float", "total: float = 1\n    total: float"),
        (OUTPUT, QUARTER, QUARTER + "\n" + QUARTER),
        (OUTPUT, "quarter: float", "quarter: int"),
        (OUTPUT, "quarter: float", "alternate: float"),
        (OUTPUT, "quarter: float = Field(", "quarter: float = Field(default=2.0, "),
        (OUTPUT, "quarter output", 'net "AC"'),
        (OUTPUT, "SplitCalcOutput(MultiOutput)", "SplitCalcOutput(BaseModel)"),
        (INPUT, "total: float", "total: bool"),
        (INPUT, "Field(...,", "Field(1.0,"),
        (INPUT, "Field(...,", "Field(..., alias='wrong',"),
        (INPUT, "Field(...,", "Field(..., default_factory=float,"),
    ],
)
def test_schema_drift_prevents_sealing(tmp_path, monkeypatch, graphs, file, old, new):
    graph = graphs["d38_caret" if file == PARAM else "attr_expr_probe"]
    config = GenerationConfig(output_path=tmp_path / "pkg", package_name="sample")
    write = emit._generate_entry_points

    def tamper(*args):
        write(*args)
        path = config.output_path / file
        before = path.read_text()
        assert old in before
        path.write_text(before.replace(old, new, 1))

    monkeypatch.setattr(emit, "_generate_entry_points", tamper)
    failure = emit.emit_package(graph, config)
    assert failure is not None
    assert failure.refusal.items[0].code.value == "SI_INTERNAL_DEFECT"
    assert f"value_mismatch({file})" in failure.message
    assert not (config.output_path / "contracts/package_contract.json").exists()


@pytest.mark.parametrize(
    "text", ['net "AC" bus', 'meter """quoted"""', r"meter\new\t", "kW\nΔT\t\x00"]
)
def test_prose_round_trips(text):

    assert ast.literal_eval(f'"{string_content(text)}"') == text
    assert ast.literal_eval(f'"""{doc_content(text)}\n"""') == text + "\n"
