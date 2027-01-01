"""A distinct JSON path cannot rescue a shadowed schema class."""

import shutil
import sys

import pytest

from sysml_codegen import cli
from sysml_codegen.cli import prepare
from sysml_codegen.generation import CodeGenerationError
from sysml_codegen.generation.registry import generate_registry
from sysml_codegen.orchestration.exact_pipeline_context import (
    build_exact_pipeline_context_from_snapshot,
)
from sysml_codegen.snapshot.capture import capture_instance_graph_snapshot
from tests.conftest import FIXTURES_DIR, requires_license

pytestmark = requires_license


def _pair(tmp_path):
    root = tmp_path / "models"
    root.mkdir()
    toy = FIXTURES_DIR / "wi014_toy"
    shutil.copy(toy / "toy_library.sysml", root)
    source = (toy / "toy_plant.sysml").read_text()
    (root / "case1.sysml").write_text(source)
    (root / "case_1.sysml").write_text(
        source.replace("toy_plant", "other_plant")
        .replace("Toy Plant", "Other Plant")
        .replace("demo_plant", "extra_plant")
        .replace("250.0", "135.0")
    )
    return root


def test_shadowed_input_class_refuses_before_writing(tmp_path, monkeypatch, caplog):
    root = _pair(tmp_path)
    snapshot = capture_instance_graph_snapshot([root], tmp_path / "graph.json")
    dest = tmp_path / "generated"
    dest.mkdir()
    (dest / "prior").write_text("untouched")
    for source in (["--models", str(root)], ["--from-snapshot", str(snapshot)]):
        for cmd, options in [("check", []), ("generate", ["--overwrite"])]:
            caplog.clear()
            monkeypatch.setattr(
                sys, "argv", ["sysml-codegen", cmd, *source, "-o", str(dest), *options]
            )
            with pytest.raises(SystemExit) as done:
                cli.main()
            assert done.value.code == 1
            (error,) = [m for m in caplog.messages if "REGISTRY_CLASS_NAME_COLLISION" in m]
            assert "Case1Params" in error
            assert "schemas/case1_params.py" in error
            assert "schemas/case_1_params.py" in error
            assert "Rename a design file" in error
            assert list(dest.iterdir()) == [dest / "prior"]
            assert (dest / "prior").read_text() == "untouched"
    graph = build_exact_pipeline_context_from_snapshot(snapshot).computation_graph
    with pytest.raises(CodeGenerationError, match="Case1Params"):
        generate_registry(graph, "generated", prepare._get_template_env(), dest)
    assert list(dest.iterdir()) == [dest / "prior"]


def test_renamed_design_files_keep_both_schemas(tmp_path):
    root = _pair(tmp_path)
    (root / "case_1.sysml").rename(root / "case_2.sysml")
    dest = tmp_path / "generated"
    assert cli.run_codegen(
        cli.GenerationConfig(models_path=root, output_path=dest, package_name="generated")
    )
    registry = (dest / "__init__.py").read_text()
    assert "schemas.case1_params import Case1Params" in registry
    assert "schemas.case_2_params import Case2Params" in registry
    assert "250.0" in (dest / "inputs/case1_params.json").read_text()
    assert "135.0" in (dest / "inputs/case_2_params.json").read_text()
