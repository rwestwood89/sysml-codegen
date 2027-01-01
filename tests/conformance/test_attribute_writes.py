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
