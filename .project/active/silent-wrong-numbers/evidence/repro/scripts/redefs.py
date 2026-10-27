"""List user features that carry a redefinition, with what they redefine and their value evaluated in their owner's scope.
usage: redefs.py <models dir>"""
import sys, glob, syside
paths = sorted(glob.glob(sys.argv[1] + "/**/*.sysml", recursive=True))
model, diag = syside.load_model(paths)
comp = syside.Compiler()
for el in model.elements(syside.Feature, include_subtypes=True):
    if el.document is None or not str(el.document.url).endswith(".sysml") or "/sysml.library/" in str(el.document.url): continue
    if not el.owned_redefinitions: continue
    reds = []
    for r in el.owned_redefinitions:
        rf = r.redefined_feature
        reds.append(str(getattr(rf, "qualified_name", None) or [str(getattr(f, "name", f)) for f in getattr(rf, "chaining_features", [])]))
    owner = el.owner
    v = None
    try:
        v, rep = comp.evaluate_feature(feature=el, scope=owner, stdlib=model.lib)
        d = [str(x.message) for x in rep.diagnostics]
    except Exception as e:
        d = [f"EXC {type(e).__name__} {e}"]
    print(f"{getattr(owner,'qualified_name',None)} :>> {reds} value_in_owner={v!r} {d if d else ''}")
