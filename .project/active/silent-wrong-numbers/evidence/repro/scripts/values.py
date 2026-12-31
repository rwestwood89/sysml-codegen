"""Print each output channel value a TEAx run wrote. usage: values.py <case dir>..."""
import sys, json, glob
from pathlib import Path
for c in sys.argv[1:]:
    files = sorted(f for f in glob.glob(c + "/run/run/**/*.json", recursive=True) if "params" not in f and "manifest" not in Path(f).name)
    vals = {}
    for f in files:
        try: vals[Path(f).stem] = json.load(open(f))
        except Exception: pass
    vals = {k: v for k, v in vals.items() if not isinstance(v, dict)}
    print(Path(c).name, json.dumps(vals))
