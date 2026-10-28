"""For every calc usage's `in` member: name, each owned redefinition (target QN, is_implied), and the declared redefinition text.
usage: calc_inputs.py <models dir>"""
import sys, glob, syside
paths = sorted(glob.glob(sys.argv[1] + "/**/*.sysml", recursive=True))
model, diag = syside.load_model(paths)
for cu in model.elements(syside.CalculationUsage, include_subtypes=True):
    if cu.document is None or "/sysml.library/" in str(cu.document.url): continue
    print("calc usage", cu.qualified_name, "result_expression", type(getattr(cu, "result_expression", None)).__name__)
    for m in cu.owned_members:
        d = getattr(m, "direction", None)
        reds = []
        for r in getattr(m, "owned_redefinitions", ()) or ():
            attrs = {a: getattr(r, a, "?") for a in ("is_implied", "is_implicit")}
            reds.append((str(getattr(r.redefined_feature, "qualified_name", None)), attrs))
        print("   member", type(m).__name__, repr(m.name), "dir", d, "qn", m.qualified_name, "redefs", reds)
