"""For each calc usage with an unprefixed (implied) input whose name differs from the formal SysIDE binds:
does the by-position reading bind each formal to the same authored value as the by-name reading?
usage: fusion_readings.py <models dir>   (read-only)"""
import sys, glob, syside
paths = sorted(glob.glob(sys.argv[1] + "/**/*.sysml", recursive=True))
model, _ = syside.load_model(paths)
def text(e):
    if e is None: return None
    try:
        return syside.pprint(e)
    except Exception:
        return repr(type(e).__name__)
for cu in model.elements(syside.CalculationUsage, include_subtypes=True):
    d = cu.document
    if d is None or "/sysml.library/" in str(d.url): continue
    members = [m for m in cu.inputs if getattr(m, "owner", None) is cu]
    by_name = {m.name: m for m in members}
    flagged = []
    for m in members:
        for r in getattr(m, "owned_redefinitions", ()) or ():
            if getattr(r, "is_implied", False) and r.redefined_feature.name != m.name:
                flagged.append((m, r.redefined_feature.name))
    if not flagged: continue
    differ = 0; rename = 0; same = 0; detail = []
    for m, formal in flagged:
        pos_value = text(m.feature_value_expression)          # by position: formal <- m's value
        other = by_name.get(formal)                           # by name: formal <- value of the member named formal
        if other is None:
            rename += 1; detail.append(f"{formal}<-{pos_value} (no member named {formal})"); continue
        name_value = text(other.feature_value_expression)
        if pos_value == name_value: same += 1
        else:
            differ += 1; detail.append(f"{formal}: position {pos_value} | name {name_value}")
    print(f"{cu.qualified_name} [{str(d.url).split('/models/')[-1]}]: flagged={len(flagged)} same={same} differ={differ} rename={rename}")
    for x in detail[:4]: print("     ", x)
