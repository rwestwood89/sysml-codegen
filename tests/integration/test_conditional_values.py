"""Guarded division and nested selection need the same semantics on both routes."""

from tests.conftest import requires_license
from tests.integration.test_real_functions import cli

MODEL = """package Storage {
    private import ScalarValues::*;
    calc def Duration {
        in energy : Real;
        in power : Real;
        return hours : Real = if power > 0.0 ? (energy / power) else 0.0;
    }
    part site {
        attribute capacity : Real = 12.0;
        attribute rate : Real = 3.0;
        calc battery : Duration { in energy = capacity; in power = rate; }
        attribute usable : Real = if rate <= 0.0 ? 0.0 else
            (if rate < capacity ? (capacity / rate) else 1.0);
        attribute level : Real = if rate == capacity ? 4.0 else 9.0;
        attribute fixed : Real = if false ? (capacity / rate) else capacity;
        attribute changed : Real = if rate != capacity ? capacity else (rate + 1.0);
        attribute large : Real = if rate >= capacity ? 1.0 else 0.0;
    }
}
"""


@requires_license
def test_guarded_generated_sources(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "guard.sysml").write_text(MODEL)
    out = tmp_path / "storage"
    result = cli("generate", "--models", src, "--output", out, "--package-name", "storage")
    assert result.returncode == 0, result.stdout
    impl = out / "handwritten/storage"
    for path in impl.rglob("*.py"):
        compile(path.read_text(), str(path), "exec")
    assert "if (inputs.power > 0.0) else 0.0" in (impl / "duration_impl.py").read_text()
    assert "if (inputs.rate == inputs.capacity)" in (impl / "site/level_impl.py").read_text()
    assert "if (inputs.rate <= 0.0)" in (impl / "site/usable_impl.py").read_text()
