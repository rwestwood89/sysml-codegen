"""The same source reconciliation must gate live compilation and snapshot capture."""

import pytest

from sysml_codegen.orchestration import elaborated_pipeline as p
from tests.conformance.test_constraint_reports import design
from tests.conftest import FIXTURES_DIR, requires_license

pytestmark = requires_license


def test_annotation_arguments_are_identified_without_disclosing_contents(tmp_path):
    (tmp_path / "feedback.sysml").write_text("""package Meter {
        private import ScalarValues::*;
        metadata def Feedback { attribute previous : String; }
        calc def Total {
            in opening : Real { @Feedback { :>> previous = "secret-text"; } }
            out closing : Real = opening + 2.0;
        }
        part one { calc total : Total { in :>> opening=1.0; } }
    }""")
    doc = p.source_values(p.load_live_models([tmp_path]))
    assert doc["unaccounted"] == 0
    (row,) = [x for x in doc["values"] if x["records"][0]["role"] == "metadata"]
    assert row["name"] == "Meter::Feedback::previous"
    assert row["owner"] == "Meter::Total::opening"
    assert row["records"] == [dict(role="metadata", status="annotation")]
    assert "secret-text" not in str(doc)
    p.elaborate_model_paths([tmp_path])


@pytest.mark.parametrize("strict", [True, False])
def test_assignment_loss_stops_live_graph(monkeypatch, strict):
    original = p.explain_values

    def discard(model, graph, portable, writes, *others):
        return original(
            model,
            graph,
            portable,
            [w for w in writes if w.source.name != "pack.cell_count"],
            *others,
        )

    monkeypatch.setattr(p, "explain_values", discard)
    folder = FIXTURES_DIR / "default_count/c_dotted_count"
    with pytest.raises(
        p.ElaborationDiagnosticError, match="unaccounted.*pack.cell_count"
    ) as caught:
        p.elaborate_model_paths([folder], strict=strict)
    (item,) = caught.value.diagnostics
    assert item.source_file.startswith("root-0/") and item.source_line > 0
    assert str(folder) not in str(caught.value)


@pytest.mark.parametrize("fault", ["predicate", "declaration"])
def test_predicate_loss_stops_live_graph(tmp_path, monkeypatch, fault):
    design(tmp_path)
    original = p.explain_values

    def discard(model, graph, *args):
        node = next(x for x in graph.constraints.values() if x.source_form == "inline")
        if fault == "predicate":
            node.predicate_ir = None
        else:
            del graph.constraint_usages[node.declaration_id]
        return original(model, graph, *args)

    monkeypatch.setattr(p, "explain_values", discard)
    with pytest.raises(p.ElaborationDiagnosticError, match="twice"):
        p.elaborate_model_paths([tmp_path])


def test_anonymous_attribute_refuses_before_snapshot_or_package(tmp_path):
    from sysml_codegen.cli import CheckRequest, prepare, run_check
    from sysml_codegen.snapshot.capture import capture_instance_graph_snapshot

    folder = FIXTURES_DIR / "refusal_cases/anonymous-declaration__attribute_usage"
    doc = p.source_values(p.load_live_models([folder]))
    assert doc["unaccounted"] == 1
    (lost,) = [r for r in doc["values"] if r["status"] == "unaccounted"]
    assert lost["line"] == 5 and lost["owner"] == "fx::Site"
    checked = run_check(CheckRequest(prepare.LiveModels((folder,)), "generated_code", None))
    assert isinstance(checked, prepare.Refused)
    dest = tmp_path / "graph.json"
    dest.write_text("previous graph")
    with pytest.raises(p.ElaborationDiagnosticError, match="anonymous AttributeUsage") as error:
        capture_instance_graph_snapshot([folder], dest)
    (item,) = error.value.diagnostics
    assert item.reason == p.SiteReason.SOURCE_VALUE_UNACCOUNTED
    assert dest.read_text() == "previous graph"


@pytest.mark.parametrize("owner", ["item", "attribute", "requirement"])
def test_definition_values_are_visible_as_out_of_scope(tmp_path, owner):
    (tmp_path / "def.sysml").write_text(f"""package M {{
        private import ScalarValues::*;
        {owner} def Limits {{ attribute cap : Real = 10.0; }}
        part meter {{ attribute v : Real = 4.0; attribute w : Real = v * 2.0; }}
    }}""")
    doc = p.source_values(p.load_live_models([tmp_path]))
    (row,) = [r for r in doc["values"] if r["status"] == "omitted"]
    assert row["name"] == "M::Limits::cap"
    assert row["records"] == [
        dict(
            role="definition_member", status="not_projected", kind=owner.capitalize() + "Definition"
        )
    ]
    assert doc["recorded"] == 2


def test_assignment_matching_a_manual_return_is_reported(tmp_path):
    from tests.conformance.test_calculation_inventory import write

    write(tmp_path, "return attribute y : Real; y = amount + 1.0;")
    doc = p.source_values(p.load_live_models([tmp_path]))
    (row,) = [r for r in doc["values"] if r["status"] == "omitted"]
    assert row["owner"] == "Balance::Gross"
    assert row["records"][0]["output"] == "y"
    assert row["records"][0]["status"] == "manual_required"
