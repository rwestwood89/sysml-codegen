"""Trace two distinct uses of the same calculation result through real execution."""

import pytest

from sysml_codegen.snapshot.capture import capture_instance_graph_snapshot
from tests.execution.real_teax import (
    generate_package_from_models,
    generate_package_from_snapshot,
    package_loader,
)
from tests.integration.test_return_expressions import MODEL


@pytest.mark.execution
@pytest.mark.parametrize("route", ["live", "snapshot"])
def test_distinct_return_expressions(tmp_path, route):
    from simkit.evaluation.evaluator import PreparedEvaluator
    from simkit.study.bridge import CandidateBridge

    src = tmp_path / "model"
    src.mkdir()
    (src / "step.sysml").write_text(MODEL)
    name = f"return_arithmetic_{route}"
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
    for supply, left, right, difference, amplified in [
        (8.0, 6.0, 2.0, 4.0, 16.0),
        (12.0, 9.0, 3.0, 6.0, 36.0),
    ]:
        result = ev.evaluate(bridge.build({"Efficiency__site__supply": supply}))
        assert result.outputs == {
            "Efficiency__site__left_path__delivered": left,
            "Efficiency__site__right_path__delivered": right,
            "Efficiency__site__difference__difference": difference,
            "Efficiency__site__amplified__amplified": amplified,
        }
