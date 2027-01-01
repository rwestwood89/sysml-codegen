"""An admitted comparison cannot discard a written operand or change its producer."""

from dataclasses import replace
from pathlib import Path

import pytest

from sysml_codegen.elaboration import ElaborationCode, ElaborationDiagnosticError
from sysml_codegen.elaboration.elaborate import _ExactElaborator
from sysml_codegen.elaboration.graph import LiteralInput
from sysml_codegen.extraction.extractor import SysMLDataExtractor
from tests.conftest import requires_license
from tests.helpers.raw_elaboration import elaborate

pytestmark = requires_license


def load(folder: Path, body: str):
    (folder / "model.sysml").write_text(
        """package Meter {
        private import ScalarValues::*;
        constraint def Bound {
            in a : Real; in b : Real default 5.0; in c : Real default 0.0; a + c < b
        }
        part def Store {
            attribute x : Real default 3.0;
            attribute y : Real default 9.0;
            """
        + body
        + """
        }
        part left : Store;
        part right : Store { :>> x = 12.0; }
    }"""
    )
    extractor = SysMLDataExtractor([folder])
    assert extractor.load_models()
    return extractor.model, extractor.extract_calculation_definitions()


@pytest.mark.parametrize("first", ["x", "0.0"])
def test_two_authored_bindings_one_formal(tmp_path, first):
    model, defs = load(
        tmp_path,
        "assert constraint test : Bound { in u redefines a = " + first + "; in :>> a = y; }",
    )
    with pytest.raises(ElaborationDiagnosticError) as error:
        elaborate(model, defs)
    assert len(error.value.diagnostics) == 2
    for diag in error.value.diagnostics:
        assert diag.code == ElaborationCode.SI_BINDING_AMBIGUOUS
        assert diag.reason.value == "elaboration_constraint_input_formal_repeated"
        assert "Meter::Bound::a" in diag.detail and "'u'" in diag.detail and "'a'" in diag.detail


@pytest.mark.parametrize("mode", ["inline", "typed"])
@pytest.mark.parametrize(
    "fault", ["node", "missing", "redirect", "origin", "predicate", "extra", "negation"]
)
def test_constraint_occurrence(tmp_path, monkeypatch, mode, fault):
    body = (
        "assert constraint test { x + x < y }"
        if mode == "inline"
        else "assert constraint test : Bound { in :>> a = x; in :>> b = y; }"
    )
    model, defs = load(tmp_path, body)
    graph = elaborate(model, defs)
    assert len(graph.constraints) == 2
    original = _ExactElaborator._resolve_bindings

    def change(self):
        original(self)
        left, right = self._graph.constraints.values()
        name = "x" if mode == "inline" else "a"
        port = next(k for k, v in left.input_names.items() if v == name)
        other = next(k for k, v in right.input_names.items() if v == name)
        if fault == "node":
            del self._graph.constraints[left.node_id]
        if fault == "missing":
            del left.inputs[port], left.input_metadata[port], left.input_names[port]
        if fault == "redirect":
            left.inputs[port] = right.inputs[other]
        if fault == "origin":
            left.input_metadata[port] = replace(left.input_metadata[port], formal_provenance=None)
        if fault == "predicate":
            left.predicate_ir = None
        if fault == "extra":
            left.inputs[other] = right.inputs[other]
        if fault == "negation":
            left.is_negated = not left.is_negated

    monkeypatch.setattr(_ExactElaborator, "_resolve_bindings", change)
    with pytest.raises(ElaborationDiagnosticError, match="unaccounted input"):
        elaborate(model, defs)


@pytest.mark.parametrize("fault", ["literal", "default", "unbound", "name"])
def test_literal_and_inherited_default(tmp_path, monkeypatch, fault):
    model, defs = load(tmp_path, "assert constraint test : Bound { in :>> a = 0.0; }")
    elaborate(model, defs)
    original = _ExactElaborator._resolve_bindings

    def change(self):
        original(self)
        node = next(iter(self._graph.constraints.values()))
        ports = {v: k for k, v in node.input_names.items()}
        a, b = ports["a"], ports["b"]
        if fault == "literal":
            node.inputs[a] = LiteralInput(False)
        if fault == "default":
            node.input_metadata[b] = replace(node.input_metadata[b], default_value=0.0)
        if fault == "unbound":
            node.unbound_formals = ()
        if fault == "name":
            node.input_names[a] = "other"

    monkeypatch.setattr(_ExactElaborator, "_resolve_bindings", change)
    with pytest.raises(ElaborationDiagnosticError, match="unaccounted input"):
        elaborate(model, defs)
