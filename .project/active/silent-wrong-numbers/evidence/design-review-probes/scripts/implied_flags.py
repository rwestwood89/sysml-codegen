"""For every calc usage's `in` member: name, each owned redefinition (target QN, is_implied), and slot-free formal name.
usage: implied_flags.py <models dir>"""
import sys, glob, syside
paths = sorted(glob.glob(sys.argv[1] + "/**/*.sysml", recursive=True))
model, diag = syside.load_model(paths)
for d in diag.all if hasattr(diag, "all") else []:
    print("diag", d)
for cu in model.elements(syside.CalculationUsage, include_subtypes=True):
    if cu.document is None or "/sysml.library/" in str(cu.document.url): continue
    print("calc usage", cu.qualified_name)
    for m in cu.owned_members:
        if getattr(m, "direction", None) is None: continue
        reds = []
        for r in getattr(m, "owned_redefinitions", ()) or ():
            reds.append((str(getattr(r.redefined_feature, "qualified_name", None)), "implied=%s" % getattr(r, "is_implied", "?")))
        print("   ", repr(m.name), "dir", m.direction, "qn", m.qualified_name, reds)
