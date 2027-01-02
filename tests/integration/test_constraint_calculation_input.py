"""A constraint may follow a local, already bound calculation input."""

from pathlib import Path

import pytest

from tests.conftest import requires_license
from tests.integration.test_real_functions import cli

MODEL = """package Charge {
    private import ScalarValues::*;
    calc def DoublePower { in v : Real; return r : Real = 2.0 * v; }
    constraint def Capacity { in measured : Real; measured <= 5.0 }
    part def Bank {
        attribute a : Real default 4.0;
        attribute b : Real default 10.0;
        calc usage_a : DoublePower { in v = a; }
        calc usage_b : DoublePower { in v = b; }
        assert constraint limit_a : Capacity { in measured = usage_a.v; }
        assert constraint limit_b : Capacity { in measured = usage_b.v; }
    }
    part west : Bank;
    part east : Bank { :>> a = 7.0; :>> b = 2.0; }
}
"""
pytestmark = requires_license


@pytest.mark.parametrize("binding", ["a", "usage_b.r"])
def test_exact_attribute_or_output(tmp_path: Path, binding: str):
    (tmp_path / "model.sysml").write_text(MODEL.replace("in v = a;", f"in v = {binding};"))
    result = cli("check", "--models", tmp_path)
    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize("binding", ["in v = 4.0;", "", "in v;"])
def test_no_independent_value_for_literal_or_missing_input(tmp_path: Path, binding: str):
    (tmp_path / "model.sysml").write_text(MODEL.replace("in v = a;", binding))
    result = cli("check", "--models", tmp_path)
    assert result.returncode != 0 and "SI_OCCURRENCE_MISSING" in result.stdout, result.stdout


@pytest.mark.parametrize("swap", ["occurrence", "other_call", "entry", "source_and_guard"])
def test_audit_rejects_rewiring(tmp_path, monkeypatch, swap):
    from sysml_codegen.elaboration import ElaborationDiagnosticError
    from sysml_codegen.elaboration.elaborate import _ExactElaborator
    from sysml_codegen.elaboration.graph import LiteralInput
    from sysml_codegen.extraction.extractor import SysMLDataExtractor
    from tests.helpers.raw_elaboration import elaborate

    (tmp_path / "model.sysml").write_text(MODEL)
    extractor = SysMLDataExtractor([tmp_path])
    assert extractor.load_models()
    original = _ExactElaborator._resolve_bindings

    def reroute(self):
        original(self)
        guards = {node.display_path: node for node in self._graph.constraints.values()}
        guard = guards["Charge__west__limit_a"]
        (key,) = guard.inputs
        other = guards["Charge__east__limit_a" if swap == "occurrence" else "Charge__west__limit_b"]
        (producer,) = other.inputs.values()
        guard.inputs[key] = LiteralInput(4.0) if swap == "entry" else producer
        if swap == "source_and_guard":
            source = self._graph.calc_by_display_path("Charge__west__usage_a")
            (port,) = source.inputs
            source.inputs[port] = producer

    monkeypatch.setattr(_ExactElaborator, "_resolve_bindings", reroute)
    with pytest.raises(ElaborationDiagnosticError, match="unaccounted input"):
        elaborate(extractor.model, extractor.extract_calculation_definitions())
