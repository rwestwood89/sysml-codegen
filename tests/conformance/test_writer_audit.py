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
