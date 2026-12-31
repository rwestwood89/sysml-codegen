"""Print metaclass, qualified name, redefinitions and value expression kind for redefining user features. usage: metaclass.py <models dir>"""
import sys, glob, syside
paths = sorted(glob.glob(sys.argv[1] + "/**/*.sysml", recursive=True))
model, diag = syside.load_model(paths)
for el in model.elements(syside.Feature, include_subtypes=True):
    if el.document is None or "/sysml.library/" in str(el.document.url): continue
    if not el.owned_redefinitions: continue
    reds = []
    for r in el.owned_redefinitions:
        rf = r.redefined_feature
        reds.append(str(getattr(rf, "qualified_name", None) or [str(getattr(f, "name", f)) for f in getattr(rf, "chaining_features", [])]))
    fve = getattr(el, "feature_value_expression", None)
    print(type(el).__name__, el.qualified_name, "owner", getattr(el.owner, "qualified_name", None), "redefines", reds, "value", type(fve).__name__ if fve is not None else None)
