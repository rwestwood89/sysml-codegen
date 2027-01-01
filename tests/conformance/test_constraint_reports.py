"""Only a checked projection can explain constraint inputs."""

import json
import sys
from collections import Counter

import pytest

from sysml_codegen import cli
from sysml_codegen.elaboration import ProjectionError
from sysml_codegen.elaboration.elaborate import _ExactElaborator
from sysml_codegen.elaboration.project import _Projection
from sysml_codegen.orchestration.elaborated_pipeline import constraint_inputs, load_live_models
from sysml_codegen.resolution.models import ModuleKind
from tests.conftest import FIXTURES_DIR, requires_license

pytestmark = requires_license
INACTIVE = FIXTURES_DIR / "constraint_domain_inapplicable"


def design(folder, extra=""):
    (folder / "model.sysml").write_text(
        """package Meter {
        private import ScalarValues::*;
        constraint def Bound {
            in a : Real; in b : Real default 5.0; in c : Real default 0.0; a + c < b
        }
        constraint def Unused { in u : Real default 8.0; u < 7.0 }
        part def Store {
            attribute x : Real default 3.0;
            attribute doubled : Real = x * 2.0;
            assert constraint test : Bound { in :>> a = x; """
        + extra
        + """ }
            assert constraint twice { x + x < 10.0 }
        }
        part left : Store;
        part right : Store { :>> x = 12.0; }
    }"""
    )
    return load_live_models([folder])


@pytest.mark.parametrize(
    "extra,state,status,value,port",
    [
        ("", "projected", "default", 5.0, "b"),
        ("in :>> b;", "blank", "blank", None, "b"),
        ("in limit redefines b = 4.0;", "overridden", "binding", 4.0, "limit"),
    ],
)
def test_formals_and_inline(tmp_path, extra, state, status, value, port):
    doc = constraint_inputs(design(tmp_path, extra))
    assert str(tmp_path) not in json.dumps(doc)
    assert doc["format"] == "constraint-inputs/1"
    assert doc["targets"] is None
    assert len(doc["usages"]) == 2
    assert all(len(row["occurrences"]) == 2 for row in doc["usages"])
    assert len(doc["inputs"]) == 10
    defaults = {d["source"]["name"]: d for d in doc["definition_defaults"]}
    assert len(defaults) == 3
    assert defaults["Meter::Unused::u"]["uses"] == []
    assert not defaults["Meter::Unused::u"]["active"]
    assert defaults["Meter::Bound::c"]["literal"] == 0.0
    b = defaults["Meter::Bound::b"]
    assert b["literal"] == 5 and b["active"]
    assert Counter(r["status"] for r in b["uses"]) == {state: 2}
    matches = [r for r in doc["inputs"] if r.get("default_id") == b["default_id"]]
    assert {r["node"] for r in matches} == {u["node"] for u in b["uses"]}
    assert len(matches) == 2
    for r in matches:
        assert r["formal"] == b["source"] and r["status"] == status
        assert r["binding"]["port"] == port
        assert r["binding"]["default"] == value
    inline = [r for r in doc["inputs"] if r["status"] == "inline"]
    assert len(inline) == 4
    assert Counter(i["binding"]["default"] for i in inline) == {3: 2, 12: 2}
    assert all(i["formal"]["name"] == "Meter::Store::x" for i in inline)


@pytest.mark.parametrize("target", ["Meter__left__doubled__doubled", "unknown", " "])
def test_cli(tmp_path, monkeypatch, capsys, target):
    design(tmp_path)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "sysml-codegen",
            "constraint-inputs",
            "-m",
            str(tmp_path),
            "--target",
            target,
            "--target",
            target,
        ],
    )
    with pytest.raises(SystemExit) as caught:
        cli.main()
    out = capsys.readouterr().out
    if not target.startswith("Meter"):
        assert caught.value.code == 1 and not out
        return
    assert caught.value.code == 0
    doc = json.loads(out)
    assert doc["targets"] == [target]
    assert len(doc["inputs"]) == 10 and all(r["selected"] for r in doc["inputs"])
    assert all(o["selected"] for u in doc["usages"] for o in u["occurrences"])


def test_inactive():
    doc = constraint_inputs(load_live_models([INACTIVE]))
    (unused,) = [u for u in doc["usages"] if not u["occurrences"]]
    assert unused["reason"] == "owner_has_no_occurrences"
    assert unused["inapplicable"] == "no build of this variant is planned"
    (member,) = unused["inactive_inputs"]
    assert member["name"].endswith("marked_vacuous::v")
    assert member["line"] == 21 and member["file"] == "root-0/model.sysml"
    assert len(doc["inputs"]) == 1


@pytest.mark.parametrize("fault", ["remove", "marker", "count"])
def test_inactive_changed_after_minting(fault, monkeypatch, capsys):
    original = _ExactElaborator._resolve_bindings

    def change(self):
        original(self)
        domain = self._graph.constraint_usages
        (item,) = [u for u in domain.values() if u.inapplicability]
        if fault == "remove":
            del domain[item.declaration_id]
        elif fault == "marker":
            item.inapplicability = None
        else:
            item.occurrence_count += 1

    monkeypatch.setattr(_ExactElaborator, "_resolve_bindings", change)
    monkeypatch.setattr(sys, "argv", ["sysml-codegen", "constraint-inputs", "-m", str(INACTIVE)])
    with pytest.raises(SystemExit) as caught:
        cli.main()
    assert caught.value.code == 1 and capsys.readouterr().out == ""


@pytest.mark.parametrize("fault", ["missing", "swapped"])
def test_identity_after_projection(tmp_path, monkeypatch, fault):
    original = _Projection.run

    def change(self):
        result = original(self)
        for module in result.modules:
            if module.module_kind != ModuleKind.CONSTRAINT:
                continue
            params = {p.param_name: p for p in module.inputs}
            if "a" not in params:
                continue
            a, b = params["a"], params["b"]
            if fault == "swapped":
                a.formal_identity, b.formal_identity = b.formal_identity, a.formal_identity
            else:
                b.formal_identity = None
        return result

    monkeypatch.setattr(_Projection, "run", change)
    with pytest.raises(ProjectionError, match="changed constraint formal"):
        constraint_inputs(design(tmp_path))
