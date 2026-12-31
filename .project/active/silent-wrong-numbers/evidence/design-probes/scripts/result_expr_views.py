"""For user calc usages, list which views (owned_members, owned_features, features, inputs, parameters, owned_elements, usages) contain the `in v` member.
usage: result_expr_views.py <models dir>"""
import sys, glob, syside
paths = sorted(glob.glob(sys.argv[1] + "/**/*.sysml", recursive=True))
model, diag = syside.load_model(paths)
for cu in model.elements(syside.CalculationUsage, include_subtypes=True):
    if cu.document is None or "/sysml.library/" in str(cu.document.url): continue
    for view in ("owned_members", "owned_features", "owned_elements", "features", "inputs", "parameters", "usages", "directed_features", "owned_relationships"):
        try:
            items = list(getattr(cu, view))
        except Exception as e:
            print(cu.qualified_name, view, "EXC", type(e).__name__); continue
        names = [(type(i).__name__, getattr(i, "name", None), str(getattr(i, "qualified_name", None))) for i in items if "m::" in str(getattr(i, "qualified_name", "")) or type(i).__name__.endswith("Membership")]
        print(cu.qualified_name, view, len(items), names[:6])
