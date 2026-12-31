"""Live declaration identity, calc dependencies, computed attributes and v6 replay."""

import subprocess
import sys
from pathlib import Path

import pytest

from sysml_codegen.core.real_functions import scalar_call
from tests.conftest import requires_license

MODEL = """package limits {
    private import ScalarValues::*;
    calc def Dispatch {
        in x : Real;
        in y : Real;
        attribute tmp : Real = RealFunctions::max(x, y);
        return r : Real = RealFunctions::sqrt(RealFunctions::min(tmp, y)) + RealFunctions::floor(x);
    }
    part s {
        attribute a : Real = -1.2;
        attribute b : Real = 9.0;
        attribute big : Real = RealFunctions::max(a,b);
        calc v : Dispatch { in x = a; in y = b; }
    }
}
"""


def cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "sysml_codegen", *args],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )


def test_rendering_is_closed():
    for name, n in [("sqrt", 1), ("floor", 1), ("min", 2), ("max", 2)]:
        assert scalar_call(["RealFunctions", name], n) == name
        assert scalar_call(["RealFunctions", name], n + 1) is None
        assert scalar_call(["ScalarFunctions", name], n) is None
        assert scalar_call(["vendor", "RealFunctions", name], n) is None
    assert scalar_call(["RealFunctions", "cos"], 1) is None
    assert scalar_call(None, 0) is None


@requires_license
def test_real_calculations_survive_snapshot(tmp_path: Path):
    source = tmp_path / "src"
    source.mkdir()
    (source / "test.sysml").write_text(MODEL)
    snap = tmp_path / "sealed.json"
    capture = cli("snapshot", "--models", source, "--output", snap)
    assert capture.returncode == 0, capture.stdout
    packages = []
    for option, path in [("--models", source), ("--from-snapshot", snap)]:
        out = tmp_path / option
        result = cli("generate", option, path, "--output", out, "--package-name", "limit_test")
        assert result.returncode == 0, result.stdout
        impl = out / "handwritten" / "limits"
        assert (
            "tmp = _sysml_real('max', inputs.x, inputs.y)"
            in (impl / "dispatch_impl.py").read_text()
        )
        assert (
            "return _sysml_real('max', inputs.a, inputs.b)" in (impl / "s/big_impl.py").read_text()
        )
        assert "_sysml_real" not in (impl / "s/a_impl.py").read_text()
        packages.append({f.relative_to(impl): f.read_bytes() for f in impl.rglob("*.py")})
    assert packages[0] == packages[1]


@requires_license
@pytest.mark.parametrize(
    "call", ["ScalarFunctions::max(a,b)", "RealFunctions::max(a)", "RealFunctions::round(a)"]
)
def test_unadmitted_invocation_stays_visible(tmp_path, call):
    (tmp_path / "test.sysml").write_text(MODEL.replace("RealFunctions::max(a,b)", call))
    result = cli("check", "--models", tmp_path)
    assert result.returncode != 0
    assert "SI_EXPRESSION_SOURCE_UNSUPPORTED" in result.stdout and call in result.stdout, (
        result.stdout
    )
