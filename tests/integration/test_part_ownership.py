"""An unsupported owner cannot be converted to a top-level package."""

import pytest

from tests.conftest import requires_license
from tests.integration.test_real_functions import cli

pytestmark = requires_license


@pytest.mark.parametrize("route", ["check", "generate", "snapshot"])
@pytest.mark.parametrize(
    "owner, name",
    [
        ("item def Crate { part rack : Rack; }", "Crate"),
        ("part site { item crate { part rack : Rack; } }", "site::crate"),
    ],
)
def test_nested_part_names_the_owner_before_emission(tmp_path, route, owner, name):
    src = tmp_path / "model"
    src.mkdir()
    (src / "store.sysml").write_text("package P {\n part def Rack;\n " + owner + "\n}")
    target = tmp_path / "destination"
    args = [] if route == "check" else ["--output", target]
    result = cli(route, "--models", src, *args)
    assert result.returncode != 0
    assert "SI_PART_OWNER_UNSUPPORTED" in result.stdout, result.stdout
    assert f"P::{name}::rack" in result.stdout
    assert "store.sysml:3" in result.stdout
    assert not target.exists()


def test_regular_child_and_root_parts_still_build(tmp_path):
    (tmp_path / "store.sysml").write_text(
        "package P { private import ScalarValues::*; "
        "part def Rack { attribute power : Real = 3.0; } "
        "part site { part rack : Rack; attribute load : Real = rack.power * 2.0; } }"
    )
    result = cli("check", "--models", tmp_path)
    assert result.returncode == 0, result.stdout
