"""Explicit connectors and behavior must not vanish without a diagnostic."""

import pytest
from tests.conftest import requires_license
from tests.integration.test_real_functions import cli

pytestmark = requires_license
MODEL = """package Coverage {
    private import ScalarValues::*;
    calc def Twice { in x : Real default 3.0; return r : Real = x * 2.0; }
    part plant {
        attribute amount : Real = 42.0;
        attribute capacity : Real default 5.0;
        calc scale : Twice;
        BODY
    }
}"""


@pytest.mark.parametrize(
    "body", ["bind scale.x = amount;", "bind capacity = amount;", "bind amount = capacity;"]
)
@pytest.mark.parametrize("mode", ["generate", "snapshot", "check"])
def test_binding_never_leaves_wrong_defaults(tmp_path, body, mode):
    src = tmp_path / "src"
    src.mkdir()
    (src / "plant.sysml").write_text(MODEL.replace("BODY", body))
    dst = tmp_path / "result"
    extra = [] if mode == "check" else ["--output", dst]
    result = cli(mode, "--models", src, *extra)
    assert result.returncode != 0, result.stdout
    assert "SI_BINDING_CONNECTOR_UNSUPPORTED" in result.stdout, result.stdout
    assert "Coverage::plant" in result.stdout and "plant.sysml:8" in result.stdout
    assert not dst.exists()


def test_action_state_and_nested_calculation_are_reported(tmp_path):
    source = MODEL.replace("BODY", "action start { calc nested : Twice; } state on;")
    (tmp_path / "plant.sysml").write_text(source)
    result = cli("check", "--models", tmp_path)
    assert result.returncode == 0, result.stdout
    for key in ["Coverage::plant::start", "Coverage::plant::on", "Coverage::plant::start::nested"]:
        assert any(
            "behavior_omitted" in line and key in line for line in result.stdout.splitlines()
        ), result.stdout
    assert not any(
        "behavior_omitted" in line and "scale" in line for line in result.stdout.splitlines()
    )
