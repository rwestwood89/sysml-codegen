"""A list must consist entirely of the named members, with no discarded operands."""

import json
import sys
from pathlib import Path

import pytest

from sysml_codegen import cli
from tests.conftest import requires_license

pytestmark = requires_license
BASE = Path(__file__).parents[1] / "fixtures/membership_list/list_with_subsets/model.sysml"


def invoke(monkeypatch, capsys, path, *options, success=True):
    monkeypatch.setattr(sys, "argv", ["sysml-codegen", *options, "--models", str(path)])
    with pytest.raises(SystemExit) as raised:
        cli.main()
    assert raised.value.code == int(not success)
    out = capsys.readouterr().out
    if not success:
        assert not out
        return None
    assert str(path) not in out
    return json.loads(out)


@pytest.mark.parametrize(
    "body",
    [
        "(server_1,server_2,3.0)",
        "(server_1,null,server_2)",
        "(1+server_1,server_2)",
        "(server_1,server_2,server_1)",
    ],
)
def test_nonmember(tmp_path, monkeypatch, capsys, caplog, body):
    (tmp_path / "model.sysml").write_text(BASE.read_text().replace("(server_1, server_2)", body))
    invoke(monkeypatch, capsys, tmp_path, "attribute-writes", success=False)
    assert "SI_MULTIPLICITY_UNSUPPORTED" in caplog.text and "rack::servers" in caplog.text


def test_report_matches_named_members(tmp_path, monkeypatch, capsys):
    (tmp_path / "model.sysml").write_text(BASE.read_text())
    doc = invoke(monkeypatch, capsys, tmp_path, "membership-lists")
    assert doc["format"] == "membership-lists/1"
    (row,) = doc["lists"]
    assert row["source"] == row["effective"]
    assert row["source"]["name"] == "s::rack::servers" and row["source"]["line"] == 7
    assert row["status"] == "matched" and row["parent"] == "s__rack"
    assert [(x["written"], x["path"]) for x in row["members"]] == [
        ("server_1", "s__rack__server_1"),
        ("server_2", "s__rack__server_2"),
    ]
    assert len({x["occurrence"] for x in row["members"]}) == 2


def test_inactive_and_replaced_lists(tmp_path, monkeypatch, capsys):
    (tmp_path / "model.sysml").write_text("""package Racks {
        private import ScalarValues::*;
        private import NumericalFunctions::sum;
        part def Server { attribute power : Real default 6.0; }
        part def Spare { part units : Server[2] = (a,b);
            part a : Server :> units; part b : Server :> units; }
        part def Rack {
            part servers : Server[2] default (a,b);
            part a : Server :> servers; part b : Server :> servers;
            attribute total : Real = sum(servers.power);
        }
        part r : Rack[2];
        part altered : Rack { part :>> servers = (b,a); }
        part keep : Rack { part :>> servers; }
    }""")
    rows = invoke(monkeypatch, capsys, tmp_path, "membership-lists")["lists"]
    assert len(rows) == 6
    (unused,) = [r for r in rows if r["status"] == "inactive"]
    assert unused["source"]["owner"] == "Racks::Spare"
    (replaced,) = [r for r in rows if r["status"] == "superseded"]
    assert replaced["parent"] == "Racks__altered"
    assert replaced["source"]["owner"] == "Racks::Rack"
    assert replaced["effective"]["owner"] == "Racks::altered"
    matched = [r for r in rows if r["status"] == "matched"]
    assert len({m["occurrence"] for r in matched for m in r["members"]}) == 8
    for r in matched:
        assert [x["written"] for x in r["members"]] == (
            ["b", "a"] if r["parent"] == "Racks__altered" else ["a", "b"]
        )


def test_malformed_list_blocks_generation(tmp_path, monkeypatch, capsys, caplog):
    src = tmp_path / "src"
    src.mkdir()
    (src / "model.sysml").write_text(
        BASE.read_text().replace("server_1, server_2", "server_1, server_2, 3.0")
    )
    invoke(monkeypatch, capsys, src, "generate", "--output", str(tmp_path / "build"), success=False)
    assert "server_1, server_2, 3.0" in caplog.text
    assert not (tmp_path / "build/contracts/generation_manifest.json").exists()


@pytest.mark.parametrize("size,body", [(1, "a"), (2, "(a,b)")])
def test_package_roots(tmp_path, monkeypatch, capsys, size, body):
    member = "part b : Server :> servers;" if size == 2 else ""
    (tmp_path / "model.sysml").write_text(f"""package Fleet {{
    private import ScalarValues::*;
    private import NumericalFunctions::sum;
    part def Server {{ attribute power : Real default 10.0; }}
    part servers : Server[{size}] = {body};
    part a : Server :> servers;
    {member}
    attribute total : Real = sum(servers.power);
    }}""")
    (row,) = invoke(monkeypatch, capsys, tmp_path, "membership-lists")["lists"]
    assert row["parent"] == "Fleet"
    assert row["status"] == "matched" and len(row["members"]) == size
    assert row["members"][0]["path"] == "Fleet__a"
