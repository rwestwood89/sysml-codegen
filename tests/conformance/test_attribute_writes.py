"""Check the live report against source lines and exact occurrence identities."""

import json
import sys
from pathlib import Path

import pytest

from sysml_codegen import cli
from tests.conftest import requires_license

pytestmark = requires_license
COUNTS = Path(__file__).parents[1] / "fixtures/default_count/c_dotted_count"


def report(
    folder: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], success=True
):
    monkeypatch.setattr(sys, "argv", ["sysml-codegen", "attribute-writes", "--models", str(folder)])
    with pytest.raises(SystemExit) as caught:
        cli.main()
    assert caught.value.code == int(not success)
    raw = capsys.readouterr().out
    if not success:
        assert raw == ""
        return None
    doc = json.loads(raw)
    assert doc["format"] == "attribute-writes/1"
    assert str(folder) not in raw
    return doc["writes"]


def test_count_winner_and_consumers(monkeypatch, capsys):
    rows = report(COUNTS, monkeypatch, capsys)
    assert len(rows) == 7
    (old,) = [r for r in rows if r["status"] == "superseded"]
    (winner,) = [r for r in rows if r.get("sets_count")]
    assert old["source"]["line"] == 6 and old["source"]["name"] == "cdc::Pack::cell_count"
    assert (
        old["effective"]
        == winner["source"]
        == dict(
            dotted=True,
            name="pack.cell_count",
            owner="cdc::car",
            file="root-0/model.sysml",
            line=11,
        )
    )
    assert winner["node"] == old["node"] and winner["value"] == 3
    assert winner["readers"] == [] and "readers" not in old
    cells = [r for r in rows if r["target"].endswith("__capacity")]
    assert len({r["node"] for r in cells}) == 3
    (total,) = [r for r in rows if r.get("kind") == "computed"]
    (energy,) = [r for r in rows if r.get("kind") == "alias"]
    assert all(r["readers"][0]["node"] == total["node"] for r in cells)
    assert total["readers"] == [dict(node=energy["node"], path=energy["target"], port="alias")]


def test_report_portable_with_anonymous_and_unused_writers(tmp_path, monkeypatch, capsys):
    source = """package Writes {
    private import ScalarValues::*;
    part def Cell { attribute watts : Real default 2.0;
      attribute area : Real = watts * 3.0; }
    part def Pack { part cell : Cell; }
    part a : Pack { :>> cell.watts = 6.0; }
    part b : Pack { part :>> cell { :>> watts = 7.0; } }
    part c : Pack;
    part def Unused { attribute marker : Real = 4.0; }
    part def Parked :> Pack { :>> cell.watts = 9.0; }
}"""
    runs = []
    for name in ("before", "after"):
        d = tmp_path / name
        d.mkdir()
        (d / "model.sysml").write_text(source)
        runs.append(report(d, monkeypatch, capsys))
        assert [p.name for p in d.iterdir()] == ["model.sysml"]
    first, second = runs
    assert first == second
    idle = [r for r in first if r["status"] == "inactive"]
    assert {r["source"]["owner"] for r in idle} == {"Writes::Unused", "Writes::Parked"}
    assert all("node" not in r for r in idle)
    effective = {r["node"]: r for r in first if r["status"] == "effective"}
    assert len(effective) == 6
    superseded = [r for r in first if r["status"] == "superseded"]
    assert len(superseded) == 2
    assert all(effective[r["node"]]["source"] == r["effective"] for r in superseded)
    assert {r["value"] for r in effective.values() if "value" in r} == {2, 6, 7}


@pytest.mark.parametrize(
    "source",
    [
        "package Broken {",
        """package Cycle {
    private import ScalarValues::*;
    attribute x : Real = y;
    attribute y : Real = x;
    attribute result : Real = x + 3.0;
}""",
    ],
)
def test_no_partial_report_when_refused(tmp_path, monkeypatch, capsys, source):
    (tmp_path / "bad.sysml").write_text(source)
    report(tmp_path, monkeypatch, capsys, False)


def projected(folder, monkeypatch, capsys, *options, success=True):
    monkeypatch.setattr(
        sys, "argv", ["sysml-codegen", "attribute-writes", "-m", str(folder), *options]
    )
    with pytest.raises(SystemExit) as caught:
        cli.main()
    assert caught.value.code == int(not success)
    raw = capsys.readouterr().out
    if not success:
        assert raw == ""
        return
    assert str(folder) not in raw
    data = json.loads(raw)
    assert data["format"] == "attribute-writes/2"
    return data


def test_projection_separates_counts_from_runtime_values(monkeypatch, capsys):
    doc = projected(COUNTS, monkeypatch, capsys, "--project")
    assert doc["targets"] is None
    (module,) = doc["modules"]
    rows = doc["writes"]
    assert module["selected"]
    assert all("projection" not in row for row in rows if row["status"] != "effective")
    (count,) = [r for r in rows if r.get("sets_count")]
    assert count["projection"] == dict(role="no_parameter", selected=False)
    keys = {r["projection"]["parameter"] for r in rows if r.get("value") == 3.2}
    assert len(keys) == 3
    assert keys == {p["parameter"] for p in module["inputs"]}
    (alias,) = [r for r in rows if r.get("kind") == "alias"]
    assert alias["projection"] == dict(
        role="output_alias", selected=True, channel=module["outputs"][0]
    )
    (total,) = [r for r in rows if r.get("kind") == "computed"]
    assert total["node"] == module["node"] and total["projection"]["module"] == module["module"]


@pytest.fixture
def branches(tmp_path):
    (tmp_path / "branches.sysml").write_text("""
package Branches {
    private import ScalarValues::*;
    calc def Scale {
        in attribute x : Real;
        in attribute multiplier : Real default := 2.0;
        out attribute y : Real = x * multiplier;
    }
    attribute used : Real = 7.0;
    attribute linked : Real = used;
    attribute ignored : Real = 9.0;
    attribute spare : Real = 11.0;
    attribute check_only : Real = 10.0;
    assert constraint enough { check_only >= 1.0 }
    calc lhs : Scale { in x = linked; }
    calc rhs : Scale { in x = spare; in multiplier = 5.0; }
    attribute right : Real = rhs.y;
    attribute doubled : Real = lhs.y * 2.0;
}
""")
    return tmp_path


def test_selection_tracks_inputs_and_keeps_unrelated_checks(branches, monkeypatch, capsys):
    output = "Branches__doubled__doubled"
    doc = projected(branches, monkeypatch, capsys, "--target", output)
    assert doc["targets"] == [output]
    rows = {r["target"].split("__")[-1]: r for r in doc["writes"]}
    p = {name: r["projection"] for name, r in rows.items()}
    assert p["used"] == dict(role="parameter", selected=True, parameter="Branches__used")
    assert p["linked"] == dict(
        role="input_alias",
        alias_of=rows["used"]["node"],
        target_selected=True,
        parameter="Branches__used",
    )
    assert p["ignored"] == dict(role="no_parameter", selected=False)
    assert p["spare"] == dict(role="parameter", selected=False, parameter="Branches__spare")
    assert p["check_only"]["selected"]
    assert p["right"] == dict(role="output_alias", selected=False, channel="Branches__rhs__y")
    assert p["doubled"]["selected"]
    modules = {m["module"]: m for m in doc["modules"]}
    assert {k for k, m in modules.items() if not m["selected"]} == {"branches__rhs"}
    assert {m["kind"] for m in modules.values()} == {
        "calculation",
        "formula",
        "constraint",
        "report_aggregator",
    }
    assert {m["kind"] for m in modules.values() if m["node"] is None} == {"report_aggregator"}
    for name, src, expected in (("lhs", "library_default", 2.0), ("rhs", "usage_literal", 5.0)):
        (port,) = [i for i in modules["branches__" + name]["inputs"] if i["port"] == "multiplier"]
        assert (port["source"], port["default"], port["group"]) == (
            src,
            expected,
            "branches_params",
        )
    assert modules["branches__doubled"]["inputs"] == [
        dict(source="module_output", channel="Branches__lhs__y", port="y")
    ]
    right = "branches__rhs.root"
    both = projected(
        branches, monkeypatch, capsys, "--target", right, "--target", output, "--target", right
    )
    assert both["targets"] == sorted([output, right])
    assert all(m["selected"] for m in both["modules"])
    assert next(r for r in both["writes"] if r["target"] == "Branches__right")["projection"][
        "selected"
    ]


@pytest.mark.parametrize("name,expected", [("bad.output", "SI_EDGE_DANGLING"), ("  ", "nonempty")])
def test_bad_target_produces_no_report(branches, monkeypatch, capsys, caplog, name, expected):
    projected(branches, monkeypatch, capsys, "--target", name, success=False)
    assert expected in caplog.text
    assert "SI_INTERNAL_DEFECT" not in caplog.text


def test_incomplete_selection_produces_no_report(branches, monkeypatch, capsys):
    from sysml_codegen.elaboration.project import _Projection

    original = _Projection.select

    def omit(self, targets):
        result = original(self, targets)
        result.entry_point_groups.clear()
        return result

    monkeypatch.setattr(_Projection, "select", omit)
    projected(branches, monkeypatch, capsys, "--target", "branches__rhs.y", success=False)


def test_report_does_not_depend_on_mutable_mint_tables(branches, monkeypatch, capsys):
    from sysml_codegen.elaboration.project import _Projection

    expected = projected(branches, monkeypatch, capsys, "--project")
    original = _Projection.run

    def forget(self):
        result = original(self)
        self.public_module_names.clear()
        self.output_channels.clear()
        self.entry_semantics.clear()
        return result

    monkeypatch.setattr(_Projection, "run", forget)
    assert expected == projected(branches, monkeypatch, capsys, "--project")
