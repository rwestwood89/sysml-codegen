"""Print load diagnostics and each owned member's authored text and operator for user calc usages.
usage: result_expr_detail.py <models dir>"""
import sys, glob, syside
paths = sorted(glob.glob(sys.argv[1] + "/**/*.sysml", recursive=True))
model, diag = syside.load_model(paths)
print("diagnostics:", [str(getattr(d, "message", d)) for d in getattr(diag, "all", lambda: [])()] if callable(getattr(diag, "all", None)) else diag)
for cu in model.elements(syside.CalculationUsage, include_subtypes=True):
    if cu.document is None or "/sysml.library/" in str(cu.document.url): continue
    for m in cu.owned_members:
        op = getattr(m, "operator", None)
        args = []
        for a in getattr(m, "arguments", None) or []:
            args.append((type(a).__name__, str(getattr(getattr(a, "referent", None), "qualified_name", None))))
        print(cu.qualified_name, type(m).__name__, "operator", op, "args", args)
