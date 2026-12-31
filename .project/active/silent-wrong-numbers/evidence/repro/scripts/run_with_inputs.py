"""Run a sealed package through real TEAx with a replacement inputs file, leaving the package untouched.
Same calls as tests/execution/real_teax.py:124-142; only the pipeline's entry-point inputs path differs.
usage: run_with_inputs.py <package dir> <name> <inputs json> <scratch root>"""
import sys, json, glob, re
from pathlib import Path
from simkit.core.pipeline import execute_pipeline
from tests.execution.real_teax import load_sealed_package
pkg, name, inputs, root = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]).resolve(), Path(sys.argv[4])
root.mkdir(parents=True, exist_ok=True)
module, _ = load_sealed_package(pkg, name, root / "link")
text = (pkg / "pipelines/pipeline.yaml").read_text()
text, n = re.subn(r"\.\./inputs/\S+\.json", str(inputs), text)
assert n == 1, n
pipe = root / "pipeline.yaml"; pipe.write_text(text)
execute_pipeline(pipe, root / "run", registry=getattr(module, f"create_{name}_registry")(), custom_schema_types=module.CUSTOM_SCHEMA_TYPES)
for f in sorted(glob.glob(str(root / "run" / "**" / "*.json"), recursive=True)):
    if "params" in f or "manifest" in f: continue
    print(Path(f).name, open(f).read().strip()[:200])
