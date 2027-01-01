"""The exact source integer must survive every numeric parameter route."""

import json

import pytest

from tests.conftest import requires_license
from tests.integration.test_real_functions import cli

pytestmark = requires_license


def source(tmp_path, literal, kind):
    root = tmp_path / "src"
    root.mkdir()
    default = f"default {literal}" if kind == "definition" else ""
    attr = f"attribute a : Integer = {literal};" if kind == "attribute" else ""
    value = "a" if kind == "attribute" else literal
    binding = "" if default else f"in :>> u = {value};"
    (root / "case.sysml").write_text(f"""package Probe {{
        private import ScalarValues::*;
        calc def Difference {{
            in u : Integer {default};
            return r : Real = u - 9007199254740992;
        }}
        part plant {{
            {attr}
            calc foo : Difference {{ {binding} }}
        }}
    }}""")
    return root


@pytest.mark.parametrize("kind", ["definition", "attribute", "binding"])
def test_rounded_input_cannot_be_sealed(tmp_path, kind):
    root = source(tmp_path, "9007199254740993", kind)
    out = tmp_path / "generated"
    result = cli("generate", "-m", root, "--output", out)
    assert result.returncode != 0, result.stdout
    assert "9007199254740993" in result.stdout and "represented exactly" in result.stdout, (
        result.stdout
    )
    assert "Probe__plant__" in result.stdout
    assert not out.exists()


def test_signed_default_cannot_be_hidden_in_report_or_snapshot(tmp_path):
    root = source(tmp_path, "-9007199254740993", "definition")
    path = tmp_path / "snapshot.json"
    for args in [
        ("attribute-writes", "--calculation-inputs"),
        ("snapshot", "--output", path),
        ("check",),
    ]:
        result = cli(*args, "-m", root)
        assert result.returncode != 0 and "-9007199254740993" in result.stdout, result.stdout
        assert not path.exists()


def test_representable_large_default_still_generates(tmp_path):
    root = source(tmp_path, "9007199254740994", "definition")
    out = tmp_path / "generated"
    result = cli("generate", "-m", root, "--output", out)
    assert result.returncode == 0, result.stdout
    assert (
        json.loads((out / "inputs/case_params.json").read_text())["Probe__plant__foo__u"]
        == 9007199254740994
    )
