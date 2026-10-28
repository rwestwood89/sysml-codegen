"""D2's second condition, approximated, over every generating corpus root (read-only).
For each dotted redefinition (no QN, has a value, chained redefinition): the chain's last feature as SysIDE resolves it.
If that feature is owned by a PartUsage and itself redefines something (so it is not the root declaration) and has a value,
the value builder's writer for the target is a usage-level redefinition and D2 would refuse.
Also reports a second writer: another dotted feature with the same owner and chain text.
usage: PYTHONPATH=src:. python dotted_over_usage_writer.py"""
import glob, logging
from collections import Counter
logging.disable(logging.CRITICAL)
import syside
from tests.conftest import FIXTURES_DIR
from tests.helpers.refusal_cases.fixture_classes import FixtureClass, model_roots
keys = sorted(k for k, v in model_roots().items() if v.fixture_class is FixtureClass.GENERATING)
total = hits = 0
for key in keys:
    root = FIXTURES_DIR / key
    paths = sorted(glob.glob(str(root) + "/**/*.sysml", recursive=True)) if root.is_dir() else [str(root)]
    try:
        model, _ = syside.load_model(paths)
    except Exception as e:
        print(key, "LOAD FAILED", type(e).__name__); continue
    seen = Counter()
    for f in model.elements(syside.Feature, include_subtypes=True):
        d = f.document
        if d is None or "/sysml.library/" in str(d.url): continue
        if f.qualified_name is not None or f.feature_value_expression is None: continue
        for r in getattr(f, "owned_redefinitions", ()) or ():
            chain = list(getattr(r.redefined_feature, "chaining_features", None) or ())
            if not chain: continue
            total += 1
            text = ".".join(str(x.name) for x in chain)
            seen[(str(f.owner.qualified_name), text)] += 1
            last = chain[-1]
            owner = getattr(last, "owner", None)
            usage_level = type(owner).__name__ == "PartUsage" and bool(list(getattr(last, "owned_redefinitions", ()) or ())) and last.feature_value_expression is not None
            # Also: a part step in the chain that is itself a usage-level redefinition owning a writer of the last name
            step_writer = False
            for step in chain[:-1]:
                for m in getattr(step, "owned_features", ()) or ():
                    if m.name == last.name and m.feature_value_expression is not None and list(getattr(m, "owned_redefinitions", ()) or ()):
                        step_writer = True
            if usage_level or step_writer:
                hits += 1
                print(f"HIT {key}: owner={f.owner.qualified_name} chain={text} last_owner={getattr(owner,'qualified_name',None)} usage_level={usage_level} step_writer={step_writer}")
    for (o, t), n in seen.items():
        if n > 1: print(f"DUP {key}: owner={o} chain={t} x{n}")
print(f"roots={len(keys)} dotted={total} hits={hits}")
