"""Match independent feature and value views with the generator's live records."""

import json
import sys

import pytest

from sysml_codegen import cli
from sysml_codegen.elaboration import source_values as census
from sysml_codegen.orchestration import elaborated_pipeline as pipeline
from tests.conformance.test_calculation_members import MODEL
from tests.conformance.test_constraint_reports import design
from tests.conftest import FIXTURES_DIR, requires_license

pytestmark = requires_license
COUNTS = FIXTURES_DIR / "default_count/c_dotted_count"
NESTED = FIXTURES_DIR / "refusal_cases/attribute-member__nested-value"


def inspect(folder, monkeypatch, capsys, exit_code=0):
    monkeypatch.setattr(sys, "argv", ["sysml-codegen", "source-values", "--models", str(folder)])
    with pytest.raises(SystemExit) as stopped:
        cli.main()
    assert stopped.value.code == exit_code
    stream = capsys.readouterr().out
    assert str(folder) not in stream
    doc = json.loads(stream)
    assert doc["format"] == "source-values/1"
    assert doc["relationships"] == doc["operands"] + sum(x["relationships"] for x in doc["values"])
    assert len(doc["values"]) == sum(
        doc[k] for k in ("recorded", "unaccounted", "inconsistent", "omitted")
    )
    return doc


def test_anonymous_and_multiple_occurrences(monkeypatch, capsys):
    a = inspect(COUNTS, monkeypatch, capsys)
    assert a == inspect(COUNTS, monkeypatch, capsys)
    assert (a["relationships"], a["operands"], a["recorded"]) == (8, 3, 5)
    byname = {v["name"]: v["records"] for v in a["values"]}
    assert byname["pack.cell_count"][0]["sets_count"]
    assert byname["cdc::Pack::cell_count"][0]["status"] == "superseded"
    assert len({r["node"] for r in byname["cdc::Cell::capacity"]}) == 3


def test_defaults_members_and_assignment_on_unused_definition(tmp_path, monkeypatch, capsys):
    (tmp_path / "test.sysml").write_text(
        MODEL.replace(
            "part east { calc estimate : Sum; }",
            "part east { calc estimate : Sum { in :>> drawn = 2.0; } }",
        )
    )
    doc = inspect(tmp_path, monkeypatch, capsys)
    assert doc["recorded"] == 10
    table = {item["name"]: item["records"] for item in doc["values"]}
    assert {r["status"] for r in table["Balances::Sum::drawn"]} == {
        "declared",
        "default",
        "overridden",
    }
    assert table["Balances::Spare::drawn"] == [
        {"role": "calculation_default", "status": "declared"}
    ]
    assert table["Balances::Sum::unused"][0]["status"] == "intermediate"
    assert any(row[0]["status"] == "binding" for row in table.values())


def test_constraint_defaults_and_bindings(tmp_path, monkeypatch, capsys):
    design(tmp_path, "in limit redefines b = 4.0;")
    doc = inspect(tmp_path, monkeypatch, capsys)
    rows = {v["name"]: v["records"] for v in doc["values"]}
    assert len(rows["Meter::Bound::b"]) == 3
    assert sum(v["status"] == "overridden" for v in rows["Meter::Bound::b"]) == 2
    assert rows["Meter::Unused::u"] == [dict(role="constraint_default", status="declared")]
    assert any(
        r["role"] == "constraint_input" and r["status"] == "binding"
        for v in rows.values()
        for r in v
    )


def test_membership_and_descriptive_alias(monkeypatch, capsys):
    doc = inspect(FIXTURES_DIR / "membership_list/list_with_subsets", monkeypatch, capsys)
    assert any(r["role"] == "membership" for v in doc["values"] for r in v["records"])
    folder = (
        FIXTURES_DIR
        / "refusal_cases/string-value-omission__string_value__attribute_value__read_by_attribute"
    )
    doc = inspect(folder, monkeypatch, capsys)
    assert sum(r.get("string_metadata", False) for v in doc["values"] for r in v["records"]) == 2


def test_inactive_container_and_behavior(tmp_path, monkeypatch, capsys):
    source = (NESTED / "model.sysml").read_text()
    (tmp_path / "model.sysml").write_text(
        source.replace(
            "part site : Size;",
            """
    part ordinary { attribute x: Real = 2.0; attribute y: Real = x * 3.0; }
    action def Schedule { attribute hours: Real = 8760.0; }
    """,
        )
    )
    doc = inspect(tmp_path, monkeypatch, capsys)
    rows = {v["name"]: v for v in doc["values"]}
    assert rows["Sizes::Size::p::value"]["records"][0]["status"] == "inactive"
    assert doc["omitted"] == 1 and rows["Sizes::Schedule::hours"]["status"] == "omitted"


def test_active_structured_member_stops_live_elaboration(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["sysml-codegen", "source-values", "-m", str(NESTED)])
    with pytest.raises(SystemExit) as stop:
        cli.main()
    assert stop.value.code == 1 and not capsys.readouterr().out


def test_missing_live_record_is_not_credited_by_a_namesake(monkeypatch, capsys):
    real = pipeline.explain_values

    def discard(model, graph, portable, writes, *args):
        return real(
            model, graph, portable, [w for w in writes if w.source.name != "pack.cell_count"], *args
        )

    monkeypatch.setattr(pipeline, "explain_values", discard)
    doc = inspect(COUNTS, monkeypatch, capsys, 1)
    assert [x["name"] for x in doc["values"] if x["status"] == "unaccounted"] == ["pack.cell_count"]


def test_one_sided_parser_record_exits_nonzero(monkeypatch, capsys):
    real = pipeline.explain_values

    def lose(model, graph, *args):
        query = census.SysideAdapter.elements_of_type

        def missing(m, kind, **kw):
            for x in query(m, kind, **kw):
                if (
                    kind == "FeatureValue"
                    and str(x.feature_with_value.qualified_name) == "cdc::Car::energy"
                ):
                    continue
                yield x

        monkeypatch.setattr(census.SysideAdapter, "elements_of_type", staticmethod(missing))
        return real(model, graph, *args)

    monkeypatch.setattr(pipeline, "explain_values", lose)
    doc = inspect(COUNTS, monkeypatch, capsys, 1)
    assert doc["inconsistent"] == 1
    assert any(v["name"] == "cdc::Car::energy" and v["relationships"] == 0 for v in doc["values"])


def test_nested_local_redefinition_keeps_the_same_guard(tmp_path):
    from sysml_codegen.elaboration.elaborate import ElaborationDiagnosticError

    (tmp_path / "site.sysml").write_text("""package Sizes {
        private import ScalarValues::*;
        attribute def Parameter { attribute value : Real; }
        part def Size { attribute p : Parameter; }
        part other { attribute x:Real=2.0; attribute y:Real=x*3.0; }
        part site : Size { :>> p { :>> value = 8.0; } }
    }""")
    with pytest.raises(
        ElaborationDiagnosticError, match="SI_ATTRIBUTE_MEMBER_UNSUPPORTED.*site::p::value"
    ):
        pipeline.elaborate_model_paths([tmp_path])
