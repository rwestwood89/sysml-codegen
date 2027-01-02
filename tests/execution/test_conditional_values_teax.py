"""TEAx must evaluate only the selected local branch, even after snapshot capture."""

import pytest

from sysml_codegen.snapshot.capture import capture_instance_graph_snapshot
from tests.execution.real_teax import (
    generate_package_from_models,
    generate_package_from_snapshot,
    package_loader,
)
from tests.integration.test_conditional_values import MODEL


@pytest.mark.execution
@pytest.mark.parametrize("route", ["live", "snapshot"])
def test_conditional_values(tmp_path, route):
    from simkit.evaluation.evaluator import PreparedEvaluator
    from simkit.study.bridge import CandidateBridge

    src = tmp_path / "model"
    src.mkdir()
    (src / "guard.sysml").write_text(MODEL)
    name = f"guarded_{route}"
    out = tmp_path / name
    if route == "live":
        generate_package_from_models(src, out, name)
    else:
        snap = capture_instance_graph_snapshot([src], tmp_path / "model.json")
        generate_package_from_snapshot(snap, out, name)
    ev = PreparedEvaluator(
        package_loader(out, name, tmp_path / "link"),
        out / "pipelines/pipeline.yaml",
        expects_constraint_report=False,
    )
    bridge = CandidateBridge(ev.entry_models)
    for rate, hours, usable, level in [
        (3.0, 4.0, 4.0, 9.0),
        (0.0, 0.0, 0.0, 9.0),
        (-1.0, 0.0, 0.0, 9.0),
        (12.0, 1.0, 1.0, 4.0),
        (24.0, 0.5, 1.0, 9.0),
    ]:
        result = ev.evaluate(bridge.build({"Storage__site__rate": rate}))
        assert result.outputs == {
            "Storage__site__battery__hours": hours,
            "Storage__site__usable__usable": usable,
            "Storage__site__level__level": level,
            "Storage__site__fixed__fixed": 12.0,
            "Storage__site__changed__changed": 13.0 if rate == 12.0 else 12.0,
            "Storage__site__large__large": float(rate >= 12.0),
        }
