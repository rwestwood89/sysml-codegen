"""For each dotted redefinition (no-QN feature with a value and a chained redefinition), print the reference uses agentic's inspect_reference_uses gives for its value: kind, form, plural, leaf qualified name.
usage: dotted_uses.py <models dir>"""
import sys, glob, syside
from agentic_mbse.sysml.reference_use import inspect_reference_uses
paths = sorted(glob.glob(sys.argv[1] + "/**/*.sysml", recursive=True))
model, diag = syside.load_model(paths)
for f in model.elements(syside.Feature, include_subtypes=True):
    if f.document is None or "/sysml.library/" in str(f.document.url): continue
    fve = getattr(f, "feature_value_expression", None)
    if f.qualified_name is not None or fve is None: continue
    reds = [r for r in (f.owned_redefinitions or ()) if getattr(r.redefined_feature, "chaining_features", None)]
    if not reds: continue
    chain = ".".join(str(x.name) for x in reds[0].redefined_feature.chaining_features)
    uses = inspect_reference_uses(fve)
    print("dotted", getattr(f.owner, "qualified_name", None), chain, "element_id_version", syside.Element.__name__ and f.element_id.version if hasattr(f, "element_id") else "?")
    for u in uses:
        print("   use", type(u).__name__, getattr(u, "form", None), "plural", getattr(u, "plural", None), "leaf", getattr(getattr(getattr(u, "path", None), "leaf", None), "qualified_name", None))
