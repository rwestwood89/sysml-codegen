"""Is the doubled owned_members entry one element twice? Compare with owned_features, owned_elements, inputs.
usage: owned_members_identity.py <models dir>"""
import sys, glob, syside
paths = sorted(glob.glob(sys.argv[1] + "/**/*.sysml", recursive=True))
model, _ = syside.load_model(paths)
def ids(seq): return [(type(x).__name__, x.name, str(x.element_id)[:8]) for x in seq]
for t in (syside.CalculationUsage, syside.CalculationDefinition, syside.ConstraintUsage):
    for el in model.elements(t, include_subtypes=True):
        if el.document is None or "/sysml.library/" in str(el.document.url): continue
        print(el.qualified_name)
        for view in ("owned_members", "owned_features", "owned_elements", "inputs"):
            try: print("  ", view, ids(getattr(el, view)))
            except Exception as e: print("  ", view, "ERR", type(e).__name__, e)
        re_ = getattr(el, "result_expression", None)
        print("   result_expression", None if re_ is None else str(re_.element_id)[:8])
