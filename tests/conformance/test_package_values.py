"""Mutate written bytes after preparation and before the real seal."""

from pathlib import Path

import pytest
import yaml

from sysml_codegen.cli import GenerationConfig, emit
from sysml_codegen.cli.prepare import Prepared, SnapshotFile, prepare
from sysml_codegen.cli.refusal import RefusalKind
from sysml_codegen.generation.pipeline import _yaml_key
from tests.conftest import FIXTURES_DIR


@pytest.mark.parametrize(
    "key", ["yes", "on", "No", "OFF", "true", "False", "NULL", "~", "1", "a: b", "valid", "foo[1]"]
)
def test_runtime_key(key):
    assert yaml.safe_load(f"{_yaml_key(key)}: result") == {key: "result"}


@pytest.fixture(scope="module")
def prepared():
    snap = FIXTURES_DIR / "d38_caret/instance_graph_snapshot.json"
    result = prepare(SnapshotFile(snap), "sample")
    assert isinstance(result, Prepared)
    return result


JSON = "inputs/library_params.json"
YAML = "pipelines/custom.yaml"
WIRE = "total_cost_0: float library_params.D38Design__plant__pack__cell_0__base_cost"
VALUE = '"D38Design__plant__noop__x": 1.0,'


@pytest.mark.parametrize(
    "file,old,new,expected",
    [
        (JSON, VALUE, "", "missing"),
        (JSON, VALUE, VALUE + VALUE, "duplicate"),
        (JSON, "1.0", "true", "noop__x"),
        (JSON, "1.0", "null", "noop__x"),
        (JSON, "50.0", "49.0", "cell[0]"),
        (YAML, WIRE, WIRE.replace("cell_0", "cell_1"), "total_cost_0"),
        (YAML, WIRE, WIRE + "\n      " + WIRE, "duplicate"),
        (YAML, WIRE, "", "missing"),
        (YAML, "library_params.json", "other.json", "entry_fusion"),
        (YAML, "noop__result.json", "wrong.json", "exit_point"),
        (YAML, "x: float", "on: float", "bool"),
        (YAML, "root: RootModel", "root: Changed", "root"),
        (YAML, "d38probe.NoopCalcModule\n    inputs", "wrong\n    inputs", "module_type"),
    ],
)
def test_refuse_changed_writer_output(
    tmp_path: Path, monkeypatch, prepared, file, old, new, expected
):
    original = emit._generate_entry_points
    config = GenerationConfig(
        output_path=tmp_path / "pkg", package_name="sample", pipeline_name="custom"
    )

    def tamper(*args):
        original(*args)
        path = config.output_path / file
        before = path.read_text()
        assert old in before
        path.write_text(before.replace(old, new, 1))

    monkeypatch.setattr(emit, "_generate_entry_points", tamper)
    failure = emit.emit_package(prepared, config)
    assert failure is not None
    assert failure.refusal.kind is RefusalKind.DIAGNOSTIC
    assert failure.refusal.items[0].code.value == "SI_INTERNAL_DEFECT"
    assert f"value_mismatch({file})" in failure.message
    assert expected in failure.message
    assert not (config.output_path / "contracts/package_contract.json").exists()
