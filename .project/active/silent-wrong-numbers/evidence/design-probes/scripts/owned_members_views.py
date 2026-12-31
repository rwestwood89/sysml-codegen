"""For user calc/constraint defs and usages: names in owned_members vs inputs.
usage: owned_members_views.py <models dir>"""
import sys, glob, syside
paths = sorted(glob.glob(sys.argv[1] + "/**/*.sysml", recursive=True))
model, diag = syside.load_model(paths)
for t in (syside.CalculationDefinition, syside.CalculationUsage, syside.ConstraintDefinition, syside.ConstraintUsage):
    for el in model.elements(t, include_subtypes=True):
        if el.document is None or "/sysml.library/" in str(el.document.url): continue
        om = [(type(m).__name__, m.name) for m in el.owned_members]
        ins = [i.name for i in el.inputs]
        print(type(el).__name__, el.qualified_name, "owned_members", om, "inputs", ins)
