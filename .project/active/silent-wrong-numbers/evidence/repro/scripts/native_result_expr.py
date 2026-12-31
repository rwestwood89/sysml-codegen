"""Native SysIDE on a calc usage's own result expression (method from agentic-mbse b27427da run_phase_r.py:62-69).
usage: native_result_expr.py <models dir> <calc usage qn>"""
import sys, glob, syside
model, _ = syside.load_model(sorted(glob.glob(sys.argv[1] + "/**/*.sysml", recursive=True)))
els = {str(e.qualified_name): e for e in model.elements(syside.Element, include_subtypes=True) if getattr(e, "qualified_name", None) is not None}
u = els[sys.argv[2]]; comp = syside.Compiler()
v, rep = comp.evaluate(u.result_expression, scope=u, stdlib=model.lib)
print("usage result expression ->", v, [str(d.message) for d in rep.diagnostics])
v, rep = comp.evaluate_feature(u.result, scope=u, stdlib=model.lib)
print("definition result with usage as scope ->", v, [str(d.message) for d in rep.diagnostics])
