"""One persisted output per producer even when several names expose it."""

import logging
import shutil
import sys

import pytest
import yaml

from sysml_codegen import cli
from sysml_codegen.snapshot.capture import capture_instance_graph_snapshot
from tests.conftest import FIXTURES_DIR, requires_license


@requires_license
@pytest.mark.parametrize("replay", [False, True], ids=["live", "snapshot"])
def test_check_and_generate_name_the_same_file(tmp_path, monkeypatch, caplog, replay):
    models = tmp_path / "models"
    shutil.copytree(FIXTURES_DIR / "wi014_toy", models, ignore=shutil.ignore_patterns("*.json"))
    plant = models / "toy_plant.sysml"
    cost = "attribute total_cost : Real = cost_calc.cost;"
    plant.write_text(
        plant.read_text().replace(
            cost,
            cost
            + """
        attribute other_cost : Real = cost_calc.cost;
        attribute grand_total : Real = cost_calc.cost;
        attribute size : Real = area_calc.area;""",
        )
    )
    source = ["--models", str(models)]
    if replay:
        snapshot = capture_instance_graph_snapshot([models], tmp_path / "snapshot.json")
        source = ["--from-snapshot", str(snapshot)]
    output = tmp_path / "pkg"
    channel = "toy_plant__demo_plant__cost_calc__cost"
    filename = "demo_plant__grand_total.json"
    for command in ("check", "generate"):
        assert not output.exists()
        caplog.clear()
        caplog.set_level(logging.WARNING)
        monkeypatch.setattr(sys, "argv", ["sysml-codegen", command, *source, "-o", str(output)])
        with pytest.raises(SystemExit) as exit_info:
            cli.main()
        assert exit_info.value.code == 0
        assert [m for m in caplog.messages if "multiple names" in m] == [
            f"Output channel {channel!r} has multiple names. The pipeline uses {filename!r}. "
            "No separate files are written for 'demo_plant__other_cost.json', 'demo_plant__total_cost.json'."
        ]
    pipeline = yaml.safe_load((output / "pipelines/pipeline.yaml").read_text())
    exits = pipeline["modules"]["exit_point"]["outputs"]
    assert exits[channel] == f"RootModel[float] {filename}"
    assert sorted(v for v in exits.values() if " demo_plant__" in v) == [
        "RootModel[float] demo_plant__grand_total.json",
        "RootModel[float] demo_plant__size.json",
    ]
