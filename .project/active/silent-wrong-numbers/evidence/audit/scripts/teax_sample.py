"""Audit: generate each model folder with this checkout and run it in real TEAx; print every output."""
import sys
from pathlib import Path

from tests.execution.real_teax import generate_package_from_models, package_loader
from simkit.evaluation.evaluator import PreparedEvaluator
from simkit.study.bridge import CandidateBridge

out_root = Path(sys.argv[1])
out_root.mkdir(parents=True, exist_ok=False)
for i, arg in enumerate(sys.argv[2:]):
    models = Path(arg)
    name = f"audit_{i}_{models.name}"
    root = out_root / name
    try:
        package = generate_package_from_models(models, root / "pkg", name)
    except AssertionError as error:
        print(f"== {models}: REFUSED ({error})")
        continue
    evaluator = PreparedEvaluator(
        package_loader(package, name, root / "link"),
        package / "pipelines" / "pipeline.yaml",
        expects_constraint_report=False,
    )
    result = evaluator.evaluate(CandidateBridge(evaluator.entry_models).build({}))
    print(f"== {models}")
    for key, value in sorted(result.outputs.items()):
        print(f"   {key} = {value}")
