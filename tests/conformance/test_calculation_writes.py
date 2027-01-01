"""Edits that leave a coherent calculation can still erase the intended input."""

from pathlib import Path

import pytest

from sysml_codegen.elaboration import ElaborationDiagnosticError
from sysml_codegen.elaboration.elaborate import _ExactElaborator
from sysml_codegen.extraction.extractor import SysMLDataExtractor
from tests.conftest import requires_license
from tests.helpers.raw_elaboration import elaborate

pytestmark = requires_license

SOURCE = """package Providers {
    private import ScalarValues::*;
    calc def Ratio {
        in a : Real default 6.0;
        in b : Real default 3.0;
        return r : Real = a / b;
    }
    part def Plant {
        attribute x : Real = 9.0;
        calc rate : Ratio { in amount redefines a = x; }
    }
    part west : Plant;
    part east : Plant { calc :>> rate : Ratio { in :>> b = 4.0; } }
    part def Spare { calc rate : Ratio { in :>> a = 1.0; } }
}
"""


@pytest.mark.parametrize("fault", ["default", "winner", "map", "type"])
def test_exact_usage(tmp_path: Path, monkeypatch, fault):
    (tmp_path / "model.sysml").write_text(SOURCE)
    extractor = SysMLDataExtractor([tmp_path])
    assert extractor.load_models()
    definitions = extractor.extract_calculation_definitions()
    elaborate(extractor.model, definitions)
    choose = _ExactElaborator._select_writer
    resolve = _ExactElaborator._resolve_bindings

    def change(self, base, writers, scope):
        if base.name == "rate":
            return base
        return choose(self, base, writers, scope)

    def redirect(self):
        from dataclasses import replace

        resolve(self)
        west = next(c for c in self._graph.calcs.values() if "west" in c.display_path)
        if fault == "map":
            for key, node in self._calcs.items():
                if "east" in node.display_path:
                    self._calcs[key] = west
        elif fault == "type":
            west.calculation_definition_id = None
        else:
            port = next(p for p in west.input_names if p not in west.inputs)
            west.input_metadata[port] = replace(west.input_metadata[port], default_value=3)

    if fault == "winner":
        monkeypatch.setattr(_ExactElaborator, "_select_writer", change)
    else:
        monkeypatch.setattr(_ExactElaborator, "_resolve_bindings", redirect)
    with pytest.raises(ElaborationDiagnosticError, match="unaccounted input"):
        elaborate(extractor.model, definitions)


def report(tmp_path, monkeypatch, capsys, *args, ok=True):
    import json
    import sys

    from sysml_codegen import cli

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "sysml-codegen",
            "attribute-writes",
            "--models",
            str(tmp_path),
            "--calculation-inputs",
            *args,
        ],
    )
    with pytest.raises(SystemExit) as exit:
        cli.main()
    assert exit.value.code == int(not ok)
    data = capsys.readouterr().out
    if not ok:
        assert not data
        return
    doc = json.loads(data)
    assert doc["format"] == "attribute-writes/3"
    assert str(tmp_path) not in data
    return doc


def test_effective_and_replaced_bindings(tmp_path, monkeypatch, capsys):
    (tmp_path / "model.sysml").write_text(SOURCE)
    doc = report(tmp_path, monkeypatch, capsys)
    rows = doc["calculation_inputs"]
    assert len(rows) == 6
    (inactive,) = [r for r in rows if r["status"] == "inactive"]
    assert "node" not in inactive and "Spare" in inactive["source"]["name"]
    (replaced,) = [r for r in rows if r["status"] == "superseded"]
    assert replaced["source"]["name"] == "Providers::Plant::rate::amount"
    assert replaced["usage"]["name"] == "Providers::east::rate"
    assert "binding" not in replaced
    (live,) = [r for r in rows if r["source"] == replaced["source"] and r["status"] == "binding"]
    assert live["binding"]["default"] == 9 and live["binding"]["port"] == "a"
    assert live["formal"]["name"] == "Providers::Ratio::a" and live["default_written"]
    (east,) = [r for r in rows if r.get("node") == replaced["node"] and r["status"] == "binding"]
    assert east["binding"]["default"] == 4 and east["binding"]["port"] == "b"
    assert sorted(r["binding"]["default"] for r in rows if r["status"] == "default") == [3, 6]
    target = next(m["outputs"][0] for m in doc["modules"] if m["node"] == east["node"])
    subset = report(tmp_path, monkeypatch, capsys, "--target", target)
    for r in subset["calculation_inputs"]:
        if "node" in r:
            assert r["selected"] == (r["node"] == east["node"])
    report(tmp_path, monkeypatch, capsys, "--target", "missing", ok=False)


def test_unresolved_defaults_are_not_blank_or_absent(tmp_path, monkeypatch, capsys):
    (tmp_path / "model.sysml").write_text("""package Missing {
    private import ScalarValues::*;
    calc def Ratio {
        in a : Real;
        in b : Real default 4.0 * 2.0;
        return r : Real = a / b;
    }
    part plant { calc c : Ratio { in :>> a; }
    calc d : Ratio; }
    }""")
    rows = report(tmp_path, monkeypatch, capsys)["calculation_inputs"]
    assert sorted(r["status"] for r in rows) == ["blank", "default", "default", "required"]
    for r in rows:
        assert r["binding"]["default"] is None
        assert r["default_written"] == (r["binding"]["unresolved_default"] == "operator")
