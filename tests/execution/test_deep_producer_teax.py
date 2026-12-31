"""Dotted paths select the named occurrence even with two producers of one output."""

from pathlib import Path

import pytest

from tests.execution.real_teax import execute_sealed_package, generate_package_from_models

pytestmark = pytest.mark.execution


@pytest.mark.parametrize(("owner", "expected"), [("station", 13.0), ("other", 28.0)])
def test_deep_reference_selects_the_written_producer(tmp_path: Path, owner: str, expected: float):
    models = tmp_path / "models"
    models.mkdir()
    original = Path(__file__).resolve().parents[1] / "fixtures" / "deep_cross_scope_probe"
    for file in original.glob("*.sysml"):
        source = file.read_text().replace(
            "= measurement_system::station::array::sensor::core::metric_value;",
            f"= {owner}.array.sensor.core.metric_value;",
        )
        source = source.replace(
            "part analyzer :",
            """part other : 'Monitoring Station' {
                part :>> array : 'Sensor Array' {
                    part :>> sensor : 'Sensor' { :>> reading = 20.0; }
                }
            }
            part analyzer :""",
        )
        (models / file.name).write_text(source)
    name = "wired_" + owner
    package = generate_package_from_models(models, tmp_path / "pkg", name)
    outputs = execute_sealed_package(package, name, tmp_path / "runner")["result"].outputs
    prefix = "DeepCrossScopeDesign__measurement_system__analyzer__"
    # 1.5 times a reading of 10 or 20, less a baseline of 2. The independent
    # derived producer always doubles the first sensor's metric.
    assert outputs[prefix + "ref_analysis__analysis_result"].root == expected
    assert outputs[prefix + "chain_analysis__analysis_result"].root == 28.0
    assert outputs[prefix + "self_ref_analysis__analysis_result"].root == 2.0
