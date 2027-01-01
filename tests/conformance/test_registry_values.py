"""A correct YAML module name is useful only if TEAx loads the right class."""

import pytest

from sysml_codegen.cli import GenerationConfig, emit
from sysml_codegen.cli.prepare import Prepared, SnapshotFile, prepare
from tests.conftest import FIXTURES_DIR


@pytest.fixture(scope="module")
def graph():
    snap = FIXTURES_DIR / "attr_expr_probe" / "instance_graph_snapshot.json"
    prepared = prepare(SnapshotFile(snap), "sample")
    assert isinstance(prepared, Prepared)
    return prepared


def altered(tmp_path, monkeypatch, graph, change):
    config = GenerationConfig(output_path=tmp_path / "pkg", package_name="sample")
    write = emit._generate_entry_points

    def tamper(*args):
        write(*args)
        path = config.output_path / "__init__.py"
        before = path.read_text()
        after = change(before)
        assert before != after
        path.write_text(after)

    monkeypatch.setattr(emit, "_generate_entry_points", tamper)
    return emit.emit_package(graph, config)


@pytest.mark.parametrize(
    "old,new",
    [
        ("import SplitCalcModule", "import SplitCalcModule as ScaleCalcModule"),
        ("import SplitCalcModule", "import Other as SplitCalcModule"),
        ("sample.modules.attrexprprobelibrary.splitcalc", "sample.modules.other"),
        ("import ScaleCalcModule", "import ScaleCalcModule, Other as Unused"),
        ("SplitCalcModule,", ""),
        ("SplitCalcModule,", "ScaleCalcModule,"),
        ("SplitCalcModule,", "SplitCalcModule, SplitCalcModule,"),
        ('SplitCalcModule: "', 'ScaleCalcModule: "'),
        ('SplitCalcModule: "', 'SplitCalcModule: "wrong.'),
        ('SplitCalcModule: "', 'SplitCalcModule: "old", SplitCalcModule: "'),
        ("module_type_override=", "other="),
        ("sample.schemas.design_params", "sample.schemas.bad"),
        ("DesignParams,", "Float,"),
        ("Float,", ""),
        ("simkit.core.registry_builder", "simkit.core.other"),
        ("def create_sample_registry()", "def create_sample_registry(create_registry)"),
        ("return create_registry(", "raise ValueError()\n    return create_registry("),
        ("CUSTOM_SCHEMA_TYPES = [", "CUSTOM_SCHEMA_TYPES = [missing,"),
        ("CUSTOM_SCHEMA_TYPES = [", "CUSTOM_SCHEMA_TYPES = ("),
    ],
)
def test_changed_registration_is_refused_before_manifest(tmp_path, monkeypatch, graph, old, new):
    result = altered(tmp_path, monkeypatch, graph, lambda text: text.replace(old, new, 1))
    assert result is not None
    assert result.refusal.items[0].code.value == "SI_INTERNAL_DEFECT"
    assert "value_mismatch(__init__.py)" in result.message
    assert not (tmp_path / "pkg/contracts").exists()


def test_alias_may_change_but_not_its_target(tmp_path, monkeypatch, graph):
    def change(text):
        return (
            text.replace("import SplitCalcModule", "import SplitCalcModule as Local")
            .replace("SplitCalcModule,", "Local,")
            .replace("SplitCalcModule:", "Local:")
        )

    assert altered(tmp_path, monkeypatch, graph, change) is None


def test_exchanged_classes_are_refused(tmp_path, monkeypatch, graph):
    def change(text):
        return text.replace(
            "import SplitCalcModule", "import SplitCalcModule as ScaleCalcModule"
        ).replace("import ScaleCalcModule\n", "import ScaleCalcModule as SplitCalcModule\n")

    result = altered(tmp_path, monkeypatch, graph, change)
    assert result is not None
    assert "module_type_override" in result.message


def test_no_execution(tmp_path, monkeypatch, graph):
    marker = tmp_path / "called"
    result = altered(
        tmp_path, monkeypatch, graph, lambda text: text + f"open({str(marker)!r}, 'w').close()\n"
    )
    assert result is not None
    assert "value_mismatch(__init__.py)" in result.message
    assert not marker.exists()
