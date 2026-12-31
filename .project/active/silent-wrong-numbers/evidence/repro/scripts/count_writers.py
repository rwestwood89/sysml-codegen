"""Print what _modeled_integer_bound (elaboration/occurrence.py:753) sees for each multiplicity bound: the result and the writers of the bound's slot. usage: count_writers.py <models dir>"""
import sys, logging
logging.disable(logging.CRITICAL)
import sysml_codegen.elaboration.occurrence as occ
orig = occ._modeled_integer_bound
def wrap(bound, **kw):
    r = orig(bound, **kw)
    ref = getattr(bound, "referent", None)
    slot = None
    try: slot = kw["slots"].slot_of(occ.declaration_id_for(ref))
    except Exception as e: slot = e
    cands = kw["attributes_by_slot"].get(slot, [])
    print("bound", getattr(ref, "qualified_name", None), "parent", getattr(kw["parent"], "display_path", None), "->", r,
          "writers:", [(str(occ.semantic_owner(c).qualified_name), type(occ.semantic_owner(c)).__name__) for c in cands])
    return r
occ._modeled_integer_bound = wrap
from pathlib import Path
from sysml_codegen.extraction.extractor import SysMLDataExtractor
ex = SysMLDataExtractor(sorted(Path(sys.argv[1]).rglob("*.sysml"))); assert ex.load_models()
slots = occ.build_feature_slot_index(ex.model)
occ.build_occurrence_index(ex.model, slots)
