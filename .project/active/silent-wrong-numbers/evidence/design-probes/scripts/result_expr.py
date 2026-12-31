"""For every user calc usage: its result_expression (type, owner), owned_members (type, name, direction), and owned_features.
usage: result_expr.py <models dir>"""
import sys, glob, syside
paths = sorted(glob.glob(sys.argv[1] + "/**/*.sysml", recursive=True))
model, diag = syside.load_model(paths)
for cu in model.elements(syside.CalculationUsage, include_subtypes=True):
    if cu.document is None or "/sysml.library/" in str(cu.document.url): continue
    re_ = getattr(cu, "result_expression", None)
    print("calc usage", cu.qualified_name, "result_expression", type(re_).__name__, "re.owner", getattr(getattr(re_, "owner", None), "qualified_name", None) if re_ is not None else None)
    print("   owned_members", [(type(m).__name__, m.name, str(getattr(m, "direction", None))) for m in cu.owned_members])
    print("   owned_features", [(type(m).__name__, m.name, str(getattr(m, "direction", None))) for m in cu.owned_features])
    print("   owned_memberships", [type(m).__name__ for m in cu.owned_memberships])
