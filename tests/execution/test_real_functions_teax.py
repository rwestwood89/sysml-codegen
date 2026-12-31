"""Execute both scalar rendering paths through the sealed package loader."""

from types import SimpleNamespace

import pytest

from tests.execution.real_teax import generate_package_from_models, package_loader
from tests.integration.test_real_functions import MODEL


@pytest.mark.execution
def test_dispatch_scalars(tmp_path):
    from simkit.evaluation.evaluator import PreparedEvaluator
    from simkit.study.bridge import CandidateBridge

    src = tmp_path / "models"
    src.mkdir()
    (src / "test.sysml").write_text(MODEL)
    name = "dispatch_scalars"
    package = generate_package_from_models(src, tmp_path / "out", name)
    ev = PreparedEvaluator(
        package_loader(package, name, tmp_path / "link"),
        package / "pipelines/pipeline.yaml",
        expects_constraint_report=False,
    )
    result = ev.evaluate(CandidateBridge(ev.entry_models).build({}))
    assert result.outputs["limits__s__big__big"] == 9
    assert result.outputs["limits__s__v__r"] == 1
    from dispatch_scalars.handwritten.limits.dispatch_impl import run_dispatch

    assert run_dispatch(SimpleNamespace(x=1.5, y=0.0)) == 1
    with pytest.raises(ValueError, match="nonnegative"):
        run_dispatch(SimpleNamespace(x=2.0, y=-1.0))
    for y in (True, float("nan"), float("inf")):
        with pytest.raises(ValueError, match="finite real"):
            run_dispatch(SimpleNamespace(x=2.0, y=y))
