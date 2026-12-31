"""Scan model roots for the five shapes, read-only.
For each root: (a) dotted redefinitions (no-QN feature, chained redefinition, has a value) and whether the value is a literal;
(b) composite part usages with a feature value; (c) calc usages owning a result expression;
(d) calc usage `in` members: implied redefinition whose name differs from the formal's, explicit rename (name differs), two members on one formal;
(e) keyword-less or usage-owned redefinitions of an Integer attribute used as a multiplicity bound (reported as any redefinition of a bound referent).
usage: shape_scan.py <label>=<models dir> ...   (prints one block per root)"""
import sys, glob, syside
from collections import defaultdict

def user(el):
    d = el.document
    return d is not None and "/sysml.library/" not in str(d.url)

def literal(expr):
    return type(expr).__name__.startswith("Literal")

for arg in sys.argv[1:]:
    label, root = arg.split("=", 1)
    paths = sorted(glob.glob(root + "/**/*.sysml", recursive=True))
    try:
        model, _ = syside.load_model(paths)
    except Exception as e:
        print(f"## {label}: LOAD FAILED {type(e).__name__}"); continue
    out = []
    bound_referents = set()
    for pu in model.elements(syside.Usage, include_subtypes=True):
        if not user(pu): continue
        m = getattr(pu, "multiplicity", None)
        ub = getattr(m, "upper_bound", None) if m is not None else None
        ref = getattr(ub, "referent", None) if ub is not None else None
        if ref is not None and getattr(ref, "qualified_name", None):
            bound_referents.add(str(ref.qualified_name))
    for f in model.elements(syside.Feature, include_subtypes=True):
        if not user(f): continue
        fve = getattr(f, "feature_value_expression", None)
        reds = list(getattr(f, "owned_redefinitions", ()) or ())
        if f.qualified_name is None and fve is not None:
            chained = [r for r in reds if getattr(r.redefined_feature, "chaining_features", None)]
            if chained:
                chain = [str(x.name) for x in chained[0].redefined_feature.chaining_features]
                out.append(f"dotted owner={getattr(f.owner,'qualified_name',None)} chain={'.'.join(chain)} literal={literal(fve)} value={type(fve).__name__}")
        if type(f).__name__ == "PartUsage" and fve is not None:
            out.append(f"part-value {f.qualified_name} composite={getattr(f,'is_composite',None)} value={type(fve).__name__}")
        if f.qualified_name is not None:
            for r in reds:
                t = getattr(r.redefined_feature, "qualified_name", None)
                if t is not None and str(t) in bound_referents:
                    out.append(f"bound-redef {type(f).__name__} {f.qualified_name} redefines {t} owner={type(f.owner).__name__}")
    for cu in model.elements(syside.CalculationUsage, include_subtypes=True):
        if not user(cu): continue
        re_ = getattr(cu, "result_expression", None)
        if re_ is not None and getattr(re_, "owner", None) is cu:
            out.append(f"result-expr {cu.qualified_name}")
        by_formal = defaultdict(list)
        for m in cu.inputs:
            if getattr(m, "owner", None) is not cu: continue
            for r in getattr(m, "owned_redefinitions", ()) or ():
                formal = r.redefined_feature
                by_formal[str(getattr(formal, "qualified_name", None))].append(m.name)
                if m.name != formal.name:
                    kind = "implied" if r.is_implied else "explicit"
                    out.append(f"calc-input-{kind}-rename {cu.qualified_name}: {m.name} -> {formal.qualified_name}")
        for formal, names in by_formal.items():
            if len(names) > 1:
                out.append(f"calc-input-shared-formal {cu.qualified_name}: {names} -> {formal}")
    print(f"## {label}: {len(out)} hits")
    for line in out:
        print("   ", line)
