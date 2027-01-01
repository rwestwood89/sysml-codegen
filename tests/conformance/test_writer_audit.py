"""Mutation tests. Retaining a valid default can silently lose a model value."""

from pathlib import Path

import pytest

from sysml_codegen.elaboration import ElaborationDiagnosticError
from sysml_codegen.elaboration.elaborate import _ExactElaborator
from sysml_codegen.extraction.extractor import SysMLDataExtractor
from tests.conftest import requires_license
from tests.helpers.raw_elaboration import elaborate

pytestmark = requires_license


@pytest.mark.parametrize(
    "mistake",
    ["skip_dotted", "wrong_literal", "skip_block", "drop_node", "wrong_expression", "alias_site"],
)
def test_lost_write_is_named(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mistake: str) -> None:
    override = {
        "skip_block": "part :>> inner { :>> x = 5.0; }",
        "wrong_expression": ":>> inner.x = q * 2.0;",
        "alias_site": ":>> inner.x = q;",
    }.get(mistake, ":>> inner.x = 5.0;")
    (tmp_path / "model.sysml").write_text(
        """package WriterAudit {
        private import ScalarValues::*;
        part def Inner { attribute x : Real default 1.0; }
        part def Host { attribute q : Real = 3.0; part inner : Inner; }
        part control : Host;
        part h : Host { """
        + override
        + """ }
    }"""
    )
    extractor = SysMLDataExtractor([tmp_path])
    assert extractor.load_models()
    definitions = extractor.extract_calculation_definitions()
    elaborate(extractor.model, definitions)
    if mistake == "skip_dotted":
        monkeypatch.setattr(_ExactElaborator, "_apply_dotted_writers", lambda *args: None)
    elif mistake == "skip_block":
        monkeypatch.setattr(
            _ExactElaborator, "_select_writer", lambda self, base, writers, scope: base
        )
    else:
        original = _ExactElaborator._resolve_bindings

        def change(self):
            original(self)
            if mistake == "wrong_expression":
                next(iter(self._computed.values())).expression_ir = None
            elif mistake == "alias_site":
                self._pending_aliases.clear()
            else:
                attr = next(a for a in self._graph.attrs.values() if a.value == 5.0)
                if mistake == "drop_node":
                    del self._graph.attrs[attr.node_id]
                else:
                    attr.value = 1.0

        monkeypatch.setattr(_ExactElaborator, "_resolve_bindings", change)
    with pytest.raises(ElaborationDiagnosticError, match="unaccounted value") as caught:
        elaborate(extractor.model, definitions)
    assert "inner" in str(caught.value) and "x" in str(caught.value)


@pytest.mark.parametrize(
    "fault", ["skip", "redirect", "literal", "rename", "metadata", "node", "default"]
)
def test_port_consumption(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fault: str) -> None:
    (tmp_path / "model.sysml").write_text("""package PortAudit {
        private import ScalarValues::*;
        calc def Diff { in a : Real; in b : Real; in c : Real default 9.0;
            return r : Real = a - b + c; }
        part def Device {
            attribute x : Real default 6.0;
            calc op : Diff { in y redefines b = 0.0; in z redefines a = x; }
        }
        part left : Device;
        part right : Device { :>> x = 8.0; }
    }""")
    extractor = SysMLDataExtractor([tmp_path])
    assert extractor.load_models()
    definitions = extractor.extract_calculation_definitions()
    elaborate(extractor.model, definitions)
    original = _ExactElaborator._resolve_bindings

    def change(self):
        from sysml_codegen.elaboration.graph import LiteralInput

        original(self)
        first, second = self._graph.calcs.values()
        ports = {name: p for p, name in first.input_names.items()}
        port = ports["a"]
        if fault == "skip":
            del first.inputs[port]
            del first.input_metadata[port]
            del first.input_names[port]
        if fault == "literal":
            first.inputs[ports["b"]] = LiteralInput(6.0)
        if fault == "redirect":
            other = next(p for p, v in second.input_names.items() if v == "a")
            first.inputs[port] = second.inputs[other]
        if fault == "rename":
            first.input_names[port] = "z"
        if fault == "default":
            from dataclasses import replace

            p = ports["c"]
            first.input_metadata[p] = replace(first.input_metadata[p], default_value=0.0)
        if fault == "metadata":
            del first.input_metadata[port]
        if fault == "node":
            del self._graph.calcs[first.node_id]

    monkeypatch.setattr(_ExactElaborator, "_resolve_bindings", change)
    with pytest.raises(ElaborationDiagnosticError, match="unaccounted input"):
        elaborate(extractor.model, definitions)


@pytest.mark.parametrize("mistake", ["omit", "partial", "duplicate", "redirect"])
def test_dotted_targets_checked_against_source_not_just_applied_list(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mistake: str
) -> None:
    (tmp_path / "model.sysml").write_text("""package SourceTargets {
        private import ScalarValues::*;
        part def Cell { attribute power : Real default 2.0; }
        part def Pack { part cells : Cell[3]; }
        part pack : Pack { :>> cells.power = 5.0; }
        part spare : Pack;
    }""")
    extractor = SysMLDataExtractor([tmp_path])
    assert extractor.load_models()
    definitions = extractor.extract_calculation_definitions()
    graph = elaborate(extractor.model, definitions)
    assert sorted(a.value for a in graph.attrs.values()) == [2.0] * 3 + [5.0] * 3
    apply = _ExactElaborator._apply_dotted_redefinitions
    resolve = _ExactElaborator._resolve_semantic_reference

    def damage(self):
        if mistake == "omit":
            return {}
        rows = apply(self)
        if mistake == "duplicate":
            first = next(iter(rows.values()))
            first.append(first[0])
        return rows

    def change(self, *args, **kwargs):
        edges = resolve(self, *args, **kwargs)
        if mistake == "partial":
            return edges[1:]
        if mistake == "redirect":
            from sysml_codegen.elaboration.graph import NodeRef

            target = next(a for a in self._graph.attrs.values() if "spare" in a.display_path)
            return edges[1:] + [NodeRef(target.node_id)]
        return edges

    monkeypatch.setattr(_ExactElaborator, "_apply_dotted_redefinitions", damage)
    monkeypatch.setattr(_ExactElaborator, "_resolve_semantic_reference", change)
    with pytest.raises(ElaborationDiagnosticError, match="dotted target") as caught:
        elaborate(extractor.model, definitions)
    assert "power" in str(caught.value)
