# Spec Review: No silent wrong numbers from five model shapes

**Spec:** `.project/active/silent-wrong-numbers/spec.md`
**Contract:** agentic-mbse `.claude/commands/_my_spec.md`
**Review File:** `.project/active/silent-wrong-numbers/spec-review.md`
**Date:** 2026-10-28

---

## Reality Check

Sound. The spec is about the right work item, its Problem table matches `evidence/repro/report.md`, and every code location it cites says what the spec says it does: the qualified-name filter in the value builder (`src/sysml_codegen/elaboration/elaborate.py:908`), the literal-only deep redefinition pass (`elaborate.py:1211-1214`), the `AttributeUsage`-only count writer list (`occurrence.py:1213-1216`), the part-def-only writer filter (`occurrence.py:785-822`), the calc port keyed by the member's own id and name (`elaborate.py:1978-1984`), and the `owned_members` loop (`elaborate.py:1968`). I also confirmed with SysIDE that a keyword-less `:>> cell_count = 3` and a dotted `:>> inner.x = ...` are both `ReferenceUsage`, and the dotted one has no qualified name. The problems below are gaps and one mechanism trap, not a wrong premise.

All probes I ran for this review are in `evidence/spec-review-scratch/` (one folder per model, with `check.txt`, `generate.txt` and `run.txt`).

---

## Audit

### Lens 1 — Faithfulness

**L1-1 · Direct claim:** The spec drops the titled ask of `[POSITIONAL-FORMAL-REDEFINITION]` and then plans to close the row. The row is titled "Improve skipped-formal diagnostics" and asks for "a clearer refusal [that] should identify the skipped formal and corrective declaration order" (`.project/backlog/BACKLOG.md:21-23`). The spec recasts the row as "calc inputs out of order" only. The skipped-formal shape (a usage that binds fewer inputs than the definition) is listed among the variants that must end in "SysIDE's number or a named refusal". Today it already refuses, but with `SI_RENDERING_COLLISION` "distinct inputs on ... render to one parameter name" (probe `p_fewer_other`: `calc diff : Sub { in b = small; }`). That message is what led fusion-tea's ledger to conclude "binding is by name, so no number moves" (`/home/reid/src/fusion-tea/models/stellarator_migration_ledger.md`, hand rows 1-4). So the variant criterion is met today by the very message the row wanted replaced. Either the spec takes on the row's ask (the refusal for a skipped or shifted formal names the formal and the order that works), or the row stays open with its ask intact.

**L1-2 · Direct claim:** Two `[HARD]` tags carry owner product rules, not forced constraints. P-003 (`.project/product/0003-no-workarounds-for-bad-models.md`) and ADR 0004 both have `provenance: "[OWNER]"`. Under the spec contract, `[HARD]` is for something an interface, physics or an existing system forces; an owner rule is `[NEED]` (with the cite) or `[INHERITED: path]`. Low stakes: the content is right and both are owner-grade either way.

**L1-3 · Direct claim:** The hedge on the four other result-expression cases can go. I read all four fixtures under `tests/fixtures/refusal_cases/` (`conditional-expression__conditional_resolved_branches__other_expression_site`, `…__conditional_unresolved_branch__…`, `indexed-reference__indexed_reference__…`, `invocation-callable__unsupported_callable__…`). Each is exactly `calc m : Twice { in v = x; <expression> }`, so each will move to refused. "Or design shows a case does not have that shape" leaves open something already settled by reading the files.

### Lens 2 — Problem & Approach

**L2-1 · If-then tradeoff:** Refusing out-of-order calc inputs leaves a sibling shape with the same cause broken, and the refusal's suggested fix presumes what the modeller meant. Three findings, all from probes run on this branch:

- The cause is that a calc consumer's port takes the member's own id and name (`elaborate.py:1978-1984`), where constraints take the parser's formal. The parser's formal is already computed for calcs on the line above (`_effective_formal_for_member`, `elaborate.py:2181`).
- The same cause makes two more shapes pass `check` ("Generator: builds") and then crash at run with `AttributeError: 'SubInput' object has no attribute 'a'`: unprefixed renamed inputs (`p_renamed`: `in x = big; in y = small;`) and an explicit rename with `redefines` (`p_explicit_rename`: `in y redefines b = small; in x redefines a = big;`). The second is the form agentic-mbse teaches ("rename on purpose with `redefines`", `skills/sysml-conventions/SKILL.md:302`; `MODELING_GUIDE.md.template:233`). The spec's refusal rule covers only unprefixed inputs, so the `redefines` rename would stay "check says it builds, the run crashes".
- The required message names the fix `in :>> b = small;`. That fix gives 7, the by-name reading. As written, the model means -7 (SysIDE binds `b`'s value to `Sub::a`). The message therefore picks the modeller's intent for them. It should state both: what the model means as written, and the `:>>` form if they meant by name.

The tradeoff: **if** fusion-tea and the corpus contain no out-of-order unprefixed calc inputs that build today (the spec's own fusion-tea and corpus criteria will show this), then wiring calcs by the parser's formal, as constraints already do, fixes all three shapes with one change and builds what KerML says, which is what the brief's general rule and "take on as much as you can" point to. **If** such usages do exist, the spec's loudness argument holds and refusal is the safer choice, but the explicit `redefines` rename still needs its own outcome (build or a named refusal). Either way the spec needs a criterion for the `redefines` rename.

**L2-2 · Direct claim:** "Treat the dotted form as its block form" (Open Questions, dotted override mechanism) is not a safe equivalence, and the spec's criterion that the two forms agree holds only because no listed case has a shadowing name. The right-hand side resolves in different scopes. In the dotted form `part h : Host { :>> inner.x = q * 2.0; }`, `q` is `h`'s. In the block form `part h : Host { part :>> inner { :>> x = q * 2.0; } }`, `q` is looked up from inside `inner` first. Probe with `Inner` given its own `attribute q : Real = 100.0` (`d_shadow_dotted`, `d_shadow_block`): native SysIDE gives the dotted redefining feature 16.0 and the block one 200.0, and the generator already builds the block form as `inner.x` 200, `t.r` 400. A design that rewrites dotted into block form would build 200/400 where the model means 16/32, a new silent wrong number. The spec should add a shadowing case to the dotted criteria and either drop the block-form option or state that the right-hand side keeps the dotted feature's own scope.

**L2-3 · Question to the user:** Should "a general check for unread values" be its own backlog item rather than a design question inside this one? This item is already HIGH with five independent fixes. A check that every value the model writes is read or refused touches the whole extraction route and its own refusal set, which is item-sized on its own. My recommendation: file it as a backlog row now (it has a clear owner-grade basis in ADR 0004 and a motivating family in these five shapes), and keep only "does design need any part of it to close these five?" as the Open Question. This changes what design is allowed to take on.

### Lens 3 — Pipeline Risk

**L3-1 · Direct claim:** A shape that combines two of the five is not covered, and both fixes could land with it still wrong. A dotted override of a count, `part car : Car { :>> pack.cell_count = 3; }` over `Pack`'s `cell_count default := 2` and `cells : Cell[cell_count]` (probe `c_dotted_count`), passes `check`, builds 2 cells and gives `car.energy` 6.4 where the model means 3 cells and 9.6 (SysIDE gives the redefining feature 3). The dotted criteria are about the value builder; the count criteria are about a usage's own `:>> cell_count`. The count reader is a separate path (`occurrence.py:1213-1216`) that also requires a qualified name, which a dotted feature lacks. Add a criterion for it.

**L3-2 · Rewrite request:** The dotted criteria have no variant list the way the positional and membership shapes now do. Not checked by me, and each is a plausible next silent number: a dotted expression in a specializing part def (the existing `xnest_indef` control is a literal only), and a dotted override through a multi-valued part (`:>> cells.capacity = q`). Ask the spec agent to add the same "each variant gives the model's number or a named refusal, pinned by a case" criterion for the dotted shape, naming these plus L2-2's shadowing case.

**L3-3 · Rewrite request:** The positional trigger is phrased as "the definition's parameter at its position", which invites design to count positions itself. The parser already resolves which formal each member redefines (`scripts/redefs.py` prints it; the generator reads it through `_effective_formal_for_member`, `elaborate.py:2181`). In the mixed probe `p_mixed` (`in :>> b = small; in a = big;`) SysIDE resolves both members to `Sub::b`. Counting agrees there, but a second place that recomputes what the parser resolved can drift (inherited parameters, a calc def that specializes another). The requirement should say the trigger is "the member's name differs from the name of the formal SysIDE says it redefines".

**L3-4 · Direct claim:** What the positional variants do today, which the spec lists as "not checked": fewer inputs refuses with `SI_RENDERING_COLLISION` (`p_fewer_other`); mixed `in :>> b; in a` refuses with `SI_RENDERING_COLLISION` (`p_mixed`); `in a = big; in :>> a = small;` refuses with `SI_ID_UNSTABLE` "ReferenceUsage has no reload-stable qualified declaration identity" (`p_mixed2`); unprefixed names the definition lacks pass `check` and crash at run (`p_renamed`); in-order unprefixed gives 7, correct (`p_inorder`). So "a named refusal" is already true for three variants, with codes that describe a naming or identity problem rather than the binding. The spec should say whether any existing code satisfies the criterion, or whether each variant's message must name the binding cause and the form that works (which is also L1-1's ask).

**L3-5 · Direct claim:** The documentation criteria miss text that becomes false and point at one file that is not guidance. `docs/architecture/modeling-assumptions.md:242` says a calc usage's own result expression is the one place `check` accepts a conditional, and `:723` describes the result-expression shape as generating; both become false and are not covered by "new refusals are written down". In agentic-mbse, `docs/syside/examples/unit_evaluation.md` is the vendored SysIDE documentation (HTML-converted, under `docs/syside/` beside `api/` and `v0.8.1/`), not agentic-mbse's guidance, so it should not be edited; if the list is refused, the warning belongs in agentic-mbse's own pattern docs. And per L2-1, the "rename on purpose with `redefines`" advice teaches a form that crashes at run today.

**L3-6 · Rewrite request:** The fusion-tea criterion says "regenerate read-only" but not where the output goes or what happens if fusion-tea does not generate on main at all. I did not check whether it does. Ask for the output location (outside fusion-tea) and the fallback (for example, run `check` and list refusals) to be stated.

### Lens 4 — Hygiene

**L4-1 · Direct claim:** The spec sends implementers to the reproducers in `evidence/repro/`, and the report says `scripts/drive.sh <case dir>` rebuilds them. That script runs `rm -rf $c/generated_code $c/run` on a path built from a variable and does not start with `set -euo pipefail`. It does guard the path (`realpath -e` and a pattern check on `*/silent-wrong-numbers/evidence/repro/*`), but after the `/run/user/1000` deletion logged on this branch it should not be the documented way to rebuild cases. Ask for the script to be fixed or for the spec to name a safe route.

### Lens 5 — Reader Comprehension

**L5-1 · Rewrite request:** Several labels are used without saying what they are: "RG-1" and "RG1-3" (the owner's build-or-refuse ruling set and one recommendation in it), "s7", "U2". The Problem section's paragraph on authority ("Each row says build-or-refuse is the owner's RG-1 call; the owner delegated it...") needs one plain sentence on what RG-1 is before it is relied on.

---

## Engagement Summary

**Overall take:** The spec is right about the five shapes and its code claims hold. Its weak points are at the edges: one design option would create a new wrong number, one combined shape escapes both fixes, and the positional part quietly drops the backlog row's own ask while leaving a same-cause shape (the `redefines` rename that agentic-mbse teaches) passing `check` and crashing at run.

**Here's what I need you to weigh in on:**

1. **[L2-1]** Decide whether out-of-order calc inputs are refused (the spec's choice) or wired by the parser's formal as constraints already are. Wiring fixes three shapes at once and builds what KerML says; refusing is safer only if consumer models build today with out-of-order inputs. Either way the explicit `redefines` rename needs an outcome, and the refusal message must state both readings.
2. **[L1-1, L3-4]** Decide whether this item takes on the row's original ask, a skipped-formal refusal that names the formal and the order that works, or leaves `[POSITIONAL-FORMAL-REDEFINITION]` open. Today's `SI_RENDERING_COLLISION` satisfies the spec's criterion as written.
3. **[L2-2]** The dotted override must keep its own scope for the right-hand side; rewriting it to the block form builds 200/400 where the model means 16/32 when the nested part has a same-named feature. Add the case; drop or qualify the option.
4. **[L3-1, L3-2]** Add the dotted count override (`:>> pack.cell_count = 3`, today 6.4 for 9.6) and a dotted variant list to the criteria.
5. **[L2-3]** Decide whether the general unread-values check becomes its own backlog row.
6. **[L3-5]** Correct the two `modeling-assumptions.md` paragraphs that go stale, and leave the vendored SysIDE doc alone.

**What I did not check:** the KerML text on positional redefinition and on a usage's result expression; whether dc3 or fusion-tea contain any of these shapes, or whether fusion-tea generates on main; a corpus scan; membership-list variants (a list in a part def, a list that disagrees with subsets or multiplicity); dotted expressions in a specializing def or through a multi-valued part; whether moving the four `other_expression_site` cases to refused affects any site-account or mutation-witness bookkeeping. I did not re-run the spec's own reproducers; I relied on the report for their numbers and re-checked only the metaclass and redefinition facts.

---

## Resolutions

Resolved 2026-10-28 by the orchestrating session under the owner's delegation ("take on as much as you can"). Each is `[AGENT]` and the owner can reverse it.

- **[L2-1]** Every calc input is wired by the formal SysIDE says it redefines, the way constraint inputs already are. This fixes the explicit `redefines` rename and the renamed inputs that pass `check` and crash at run. One shape is still refused: an input written without `:>>` or `redefines` whose name differs from the formal SysIDE resolves (out of order, or a name the definition lacks). There the modeller's intent is unclear (by position, as SysIDE reads it, or by name, as fusion-tea's ledger assumed). The message states both readings and the form for each (`in :>> b = ...` for by-name; matching the definition's order and names for by-position). Reason: where the model names the formal, building it is what SysML says; where it doesn't, a refusal tells the modeller instead of picking for them.
- **[L1-1, L3-4]** Taken on. Every positional variant's refusal names the binding cause, the formal involved and the form that works. Today's `SI_RENDERING_COLLISION` and `SI_ID_UNSTABLE` messages for these shapes do not meet the criterion. `[POSITIONAL-FORMAL-REDEFINITION]` closes only once that holds.
- **[L2-2]** Accepted. The dotted override's right-hand side keeps the dotted feature's own scope. The block-form rewrite is dropped as an option, with one line saying why. The shadowing case (`d_shadow_dotted`, 16/32) joins the criteria.
- **[L3-1, L3-2]** Accepted. Add the dotted count override (`c_dotted_count`, 3 cells, 9.6) and a dotted variant list: an expression in a specializing part def, an override through a multi-valued part, and the shadowing case. Each gives the model's number or a named refusal, pinned by a case.
- **[L2-3]** The general unread-values check becomes its own backlog row, filed at this item's close. This item keeps only the question of whether design needs any part of it to close the five shapes.
- **[L3-5]** Accepted. `docs/architecture/modeling-assumptions.md:242` and `:723` join the docs criterion. The vendored SysIDE file in agentic-mbse is left alone; if the list is refused, the warning goes in agentic-mbse's own pattern docs.
- **[L1-2]** Accepted. Retag as `[INHERITED: path]`.
- **[L1-3]** Accepted. Drop the hedge; all four cases move to refused.
- **[L3-3]** Accepted. State the trigger against the formal SysIDE resolves, not a counted position.
- **[L3-6]** Accepted. fusion-tea output goes under this item's `evidence/`. If fusion-tea does not generate on main, run `check` on both sides and list the refusals instead.
- **[L4-1]** Fixed in `evidence/repro/scripts/drive.sh`: it no longer deletes anything, starts with `set -euo pipefail`, and stops if an output folder already exists.
- **[L5-1]** Accepted. Say what RG-1, RG1-3, s7 and U2 are the first time each appears.

---

**Verdict:** Revise
**Next Steps:** Once resolutions are recorded, return to the spec-agent session (or re-run `/_my_spec`) and point it at this review to incorporate. The reviewer does not edit the spec.
