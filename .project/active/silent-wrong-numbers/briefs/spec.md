# Brief: reproduce and spec, silent-wrong-numbers

Run as a subagent by the orchestrating session on 2026-10-27.

## Task

Work in `/home/reid/src/sysml-codegen` on branch `silent-wrong-numbers` (already checked out; never switch the main checkout's branch). Two parts:

1. **Reproduce on current main (`cc6ac4d0`).** For each backlog row below, re-run its reproducer and record: `check` and `generate` exit codes, the generated package's value from a real TEAx run (`PYTHONPATH=src:/home/reid/src/teax/packages/teax-simkit /home/reid/src/dc3/.venv/bin/python`), native SysIDE's value, and the value worked out by hand from KerML/SysML. Put models and outputs under `.project/active/silent-wrong-numbers/evidence/repro/<row>/` and a table in `evidence/repro/report.md`. If a row no longer reproduces, say so and drop it from the spec.
2. **Write `spec.md`** beside this brief, following `~/.claude/commands/_my_spec.md` (if absent, `/home/reid/src/agentic-mbse/.claude/commands/_my_spec.md`).

Rows, all in `.project/backlog/BACKLOG.md`, each naming its reproducer:
- `[DOTTED-OVERRIDE-EXPRESSION-DROPPED]` (reproducer in agentic-mbse `.project/execution/evidence/redef-forms-20261024/`, `xnest_*`)
- `[ATTRIBUTE-MULTIPLICITY-DEFAULT-COUNT]` (agentic-mbse `git show b27427da:.project/active/generated-results-guidance/evidence/probes/default_count_{usage,spec}/model.sysml`)
- `[MEMBERSHIP-LIST-IGNORED]` (both the subsetting and the plain-list forms)
- `[POSITIONAL-FORMAL-REDEFINITION]` (`positional_reversed`, control `positional_byname`, same commit)
- `[CALC-USAGE-BINDING-LOST-WITH-RESULT-EXPRESSION]` / the result-expression half of `[SILENT-LOSSES-UNREPORTED]` (`result_expression`, same commit). Also record what the package gives once `v` is filled in by hand, which no one has checked.

Also, separately: dc3 finding U2. `/tmp/claude-1000/-home-reid-src-agentic-mbse/9366fe1c-453c-484d-b30e-782bbdd1390c/scratchpad/u2/m.sysml` (nested named subsets) now passes `check`. Generate it, run it in TEAx and compare with native and by hand (expected `site.racks` totals 25 and 20, site total 45). Record it in the report as a finding only; it is not in the spec unless the numbers are wrong.

## Intent

[OWNER-VERBATIM] priority, from the previous items: no silent wrong numbers. The owner asked on 2026-10-27 to focus on this group and "take on as much as you can".

## Decisions to carry into the spec [AGENT, orchestrator; the owner has not ruled on these]

The rows say each fix (build or refuse) is the owner's call under RG-1. The owner delegated it by asking to take this on; record each choice as `[AGENT]` with its reason so the owner can reverse it.

- General rule: where SysML's meaning is clear and the generator already has the machinery, build what the model means (the value native SysIDE and KerML give). Otherwise refuse by name, with a message naming the form that works. Never build silently with a different number.
- Dotted override with an expression: build it, the same as the block form `part :>> inner { :>> x = ...; }`, which already works.
- Count read from a redefined Integer default: build the redefined count.
- Written-out membership list (`part :>> servers = (a, b);`): read it if that is a contained change; otherwise refuse it, naming the subsetting form. Let the design decide; the spec states both outcomes as acceptable.
- Calc-usage input written out of order without `:>>`: refuse when the input's name differs from the definition's parameter at that position, naming `in :>> b = ...` as the fix. Do not switch wiring to by-position: that would silently change existing packages.
- Calc usage with its own result expression: refuse (RG1-3).

Every refusal goes through the existing refusal machinery with a `SiteReason` and a case under `tests/fixtures/refusal_cases/`. Every acceptance gets a fixture with TEAx values checked against native.

Don't change `src/`. Commit the evidence and spec on the branch (explicit paths, trailer `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`). Don't push. dc3 is read-only. End with `ARTIFACT: <path>`.
