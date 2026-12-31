"""The generated scalar schema cannot enforce a collection's size."""

import pytest

from tests.conftest import requires_license
from tests.integration.test_real_functions import cli

pytestmark = requires_license
MODEL = """package Power {
    private import ScalarValues::*;
    calc def Double { in x : Real; return r : Real = x * 2.0; }
    part site {
        attribute value : Real;
        calc d : Double { in x = value; }
    }
}"""


@pytest.mark.parametrize("feature", ["in x", "attribute value", "return r"])
@pytest.mark.parametrize("shape", ["[8760] ordered", "[2]", "[0..*]", "[0..1]", "[1..4]"])
def test_no_scalar_for_collection(tmp_path, feature, shape):
    src = tmp_path / "src"
    src.mkdir()
    (src / "load.sysml").write_text(MODEL.replace(feature + " : Real", feature + " : Real" + shape))
    pkg = tmp_path / "out"
    result = cli("generate", "--models", src, "--output", pkg)
    assert result.returncode != 0, result.stdout
    assert "value_multiplicity_unsupported" in result.stdout, result.stdout
    assert "load.sysml:" in result.stdout and "Power::" in result.stdout
    assert not pkg.exists()


@pytest.mark.parametrize("shape", ["[1] ordered nonunique", "[1..1]", ""])
def test_scalar_still_builds(tmp_path, shape):
    (tmp_path / "load.sysml").write_text(MODEL.replace(" : Real", " : Real" + shape))
    result = cli("check", "--models", tmp_path)
    assert result.returncode == 0, result.stdout
