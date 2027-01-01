"""Inputs, inactive expressions, and assignments read by more than one result."""

import json
import subprocess
import sys

from tests.conftest import requires_license

pytestmark = requires_license

MODEL = """package Balances {
    private import ScalarValues::*;
    calc def Sum {
        in drawn : Real default 6.0;
        in spare : Real default 8.0;
        attribute 'half-power' : Real = drawn / 2.0;
        attribute spare_only : Real = spare * 3.0;
        attribute unused : Real = spare_only + 1.0;
        out half : Real = 'half-power';
        out total : Real = half + drawn;
    }
    calc def Spare {
        in drawn : Real default 10.0;
        out total : Real = drawn;
    }
    part east { calc estimate : Sum; }
    part west { calc estimate : Sum; }
}"""


def inspect(root, *args):
    reply = subprocess.run(
        [
            sys.executable,
            "-m",
            "sysml_codegen",
            "attribute-writes",
            "--models",
            root,
            "--calculation-members",
            *args,
        ],
        capture_output=True,
        text=True,
    )
    assert reply.returncode == 0, reply.stderr
    assert str(root) not in reply.stdout
    doc = json.loads(reply.stdout)
    assert doc["format"] == "attribute-writes/5"
    return doc


def test_report_all_members_by_identity(tmp_path):
    (tmp_path / "case.sysml").write_text(MODEL)
    doc = inspect(tmp_path)
    definitions = {d["name"]: d for d in doc["calculation_members"]}
    assert set(definitions) == {"Balances::Sum", "Balances::Spare"}
    spare = definitions["Balances::Spare"]
    assert spare["uses"] == []
    d = definitions["Balances::Sum"]
    assert len(d["uses"]) == 2 and all(x["selected"] for x in d["uses"])
    assert all(x["module"] in {m["module"] for m in doc["modules"]} for x in d["uses"])
    rows = {x["python_name"]: x for x in d["members"]}
    assert {k: v["role"] for k, v in rows.items()} == dict(
        drawn="input",
        spare="input",
        half_power="intermediate",
        spare_only="intermediate",
        unused="intermediate",
        half="output",
        total="output",
    )
    assert {k for k, x in rows.items() if not x["reaches_output"]} == {
        "spare",
        "spare_only",
        "unused",
    }
    assert rows["spare_only"]["references"] == [rows["spare"]["id"]]
    assert rows["half"]["references"] == [rows["half_power"]["id"]]
    assert rows["total"]["references"] == [rows["half"]["id"], rows["drawn"]["id"]]
    assert rows["half_power"]["source"]["line"] == 6
    assert rows["half_power"]["step"] == 1 and rows["half"]["step"] == 2
    assert rows["total"]["step"] is None
    assert {x["return_position"] for x in rows.values()} == {1, 2, None}
    assert {
        x["id"] for v in definitions.values() for x in v["members"] if x["role"] == "input"
    } == {x["default_id"] for x in doc["definition_defaults"]}
    assert len({x["id"] for v in definitions.values() for x in v["members"]}) == 9
    selected = inspect(tmp_path, "--target", doc["modules"][0]["outputs"][0])
    same = next(x for x in selected["calculation_members"] if x["name"] == d["name"])
    assert same["members"] == d["members"]
    assert sum(x["selected"] for x in same["uses"]) == 1


def test_cycle_has_no_generated_positions(tmp_path):
    (tmp_path / "case.sysml").write_text(MODEL.replace("drawn / 2.0", "'half-power' / 2.0"))
    doc = inspect(tmp_path)
    active = next(d for d in doc["calculation_members"] if d["uses"])
    assert active["compilability"] == "manual_required"
    assert all(x["step"] is None and x["return_position"] is None for x in active["members"])
    assert any(x["reason"] == "circular dependency detected" for x in active["members"])
    assert all(x["reaches_output"] for x in active["members"] if x["python_name"] == "half_power")


def test_unreferenced_collision_stays_distinct(tmp_path):
    (tmp_path / "case.sysml").write_text(MODEL.replace("attribute unused", "attribute half_power"))
    doc = inspect(tmp_path)
    active = next(d for d in doc["calculation_members"] if d["uses"])
    pair = [x for x in active["members"] if x["python_name"] == "half_power"]
    assert len(pair) == 2 and pair[0]["id"] != pair[1]["id"]
    assert {x["step"] for x in pair} == {None, 1}
    assert {x["reaches_output"] for x in pair} == {True, False}


def test_unused_arguments_link_to_checks_by_bound_source(tmp_path):
    (tmp_path / "model.sysml").write_text("""package Plant {
        private import ScalarValues::*;
        calc def Transfer {
            in delivered : Real;
            in spare : Real;
            out total : Real = delivered;
        }
        constraint def Nonnegative { in amount : Real; amount >= 0.0 }
        part site {
            attribute a : Real = 3.0;
            attribute b : Real = 3.0;
            calc east : Transfer { in delivered = a; in spare = b; }
            calc west : Transfer { in delivered = b; in spare = a; }
            assert constraint check_a : Nonnegative { in amount = a; }
        }
    }""")
    doc = inspect(tmp_path)
    (definition,) = doc["calculation_members"]
    formals = {m["python_name"]: m["id"] for m in definition["members"]}
    by_source = {}
    for row in doc["calculation_inputs"]:
        assert row["formal_id"] == formals[row["binding"]["port"]]
        assert "default_id" not in row
        if row["formal_id"] == formals["delivered"]:
            assert "same_source_checks" not in row
        else:
            by_source[row["binding"]["parameter"].split("__")[-1]] = row["same_source_checks"]
    assert by_source["b"] == []
    (linked,) = by_source["a"]
    assert "check_a" in linked["module"] and linked["selected"] and linked["port"] == "amount"
