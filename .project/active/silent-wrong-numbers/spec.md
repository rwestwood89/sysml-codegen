# Spec: No silent wrong numbers from five model shapes

**Status:** Implemented (plan Phases 0-8 done, 2026-10-28; awaiting `/_my_audit`; revised from `spec-review.md`, 2026-10-28)
**Owner:** Reid Westwood
**Created:** 2026-10-27
**Complexity:** HIGH (five independent shapes across occurrence building, value building and calc wiring; each changes what the generator accepts or builds)
**Branch:** `silent-wrong-numbers` (from main `cc6ac4d0`)
**Backlog:** `[DOTTED-OVERRIDE-EXPRESSION-DROPPED]`, `[ATTRIBUTE-MULTIPLICITY-DEFAULT-COUNT]`, `[MEMBERSHIP-LIST-IGNORED]`, `[POSITIONAL-FORMAL-REDEFINITION]`, `[CALC-USAGE-BINDING-LOST-WITH-RESULT-EXPRESSION]` with the result-expression half of `[SILENT-LOSSES-UNREPORTED]`

---

## Problem

Five shapes of valid SysML build a package whose number differs from the model's, with `check` and `generate` both exit 0 and no warning. All five were re-run on main `cc6ac4d0` in real TEAx and against native SysIDE; the numbers and their sources are in `evidence/repro/report.md`.

| Shape | Model writes | Package gives | Model means |
|---|---|---|---|
| Dotted override with an expression | `part h : Host { :>> inner.x = q * 2.0; }` (q 8) | `inner.x` 1.0 (the base default), `t.r` 2.0 | 16, 32 |
| Count read from a redefined Integer default | `part pack : Pack { :>> cell_count = 3; }` over `cell_count default := 2`, `cells : Cell[cell_count]` | 2 cells, `total` 6.4 | 3 cells, 9.6 |
| Written-out membership list | `part :>> servers = (a, b);` (a 15, b 20) | two default copies, `total` 20 | 35 |
| Calc inputs written out of order without `:>>` | `calc diff : Sub { in b = small; in a = big; }`, `r = a - b` | 7 | -7 (SysIDE binds by position) |
| Calc usage with its own result expression | `calc m : Twice { in v = x; v * 3.0 }` | run fails on a null `v`; with `v` filled in by hand, 2.0 | SysIDE gives 3.0 |

This breaks the product's identity: the generator rebuilds the math the model states, or refuses by name (`.project/product/0004-product-identity-parse-walk-emit.md`; ADR 0004, `.project/adr/0004-derive-occurrences-from-exact-evidence-or-refuse.md`, "exactly one concrete occurrence, a modeled plural result, or a named refusal").

**[OWNER-VERBATIM]** priority, carried from the previous items: "no silent wrong numbers". On 2026-10-27 the owner asked to focus on this group and "take on as much as you can". RG-1 is the owner's ground rule that only the owner may change what the generator accepts or refuses (stated in `c381fb00:.project/active/subset-profile-conformance/rg1-recommendations.md`). Each backlog row leaves build-or-refuse to the owner under RG-1; the owner delegated it with that request, so each choice below is `[AGENT]`, with its reason, for the owner to reverse.

**Why each shape goes wrong**, briefly (detail and file:line in the report):

- Dotted override: a dotted redefinition has no qualified name, so the value builder skips it (`src/sysml_codegen/elaboration/elaborate.py:908`), and the pass that does read it keeps only literals (`elaborate.py:1211-1214`).
- Default count: the count is read by `_modeled_integer_bound` (`src/sysml_codegen/elaboration/occurrence.py:753`). Its writer list holds only `AttributeUsage` elements (`occurrence.py:1213-1216`), and a keyword-less `:>> cell_count = 3` is a `ReferenceUsage`. When the bound is written in a part def it also keeps only part-def writers (`occurrence.py:785-822`), so a part usage's override is dropped even with the `attribute` keyword. A specializing part def that writes `attribute :>> cell_count = 3` already builds 3.
- Membership list: the list is not read; only multiplicity and subsetting decide members. The form where the listed parts also subset the collection (finding s7 in `.project/active/repeated-rollup-collision/evidence/double-count/report.md`) now gives the right 35, but only because the subsetting says the same thing.
- Calc inputs: SysIDE parses `in b = small` as redefining `Sub::a`, the parameter at the same position (KerML's implied redefinition of parameters by position). A calc consumer's port takes the member's own name instead (`elaborate.py:1978-1984`), so the pipeline wires `b ← small`. Constraint consumers already take the parser's formal and bind by position; the calc path computes the same formal on the line above and does not use it (`_effective_formal_for_member`, `elaborate.py:2181`). The same cause makes renamed inputs pass `check` and then crash at run with `'SubInput' object has no attribute 'a'`, both unprefixed (`in x = big; in y = small;`) and with an explicit `redefines` (`in y redefines b = small; in x redefines a = big;`), the form agentic-mbse teaches (probes `p_renamed`, `p_explicit_rename` in `evidence/spec-review-scratch/`). The backlog row's premise ("current elaboration follows parser redefinition identity") is not true for calc inputs.
- Result expression: the usage's own expression is ignored and, separately, its `in v = x` binding is lost (suspected cause in the backlog row: the `owned_members` iteration in `_collect_bound_members`, `elaborate.py:1968`).

## Success Criteria

Numbers use the reproducers in `evidence/repro/` and the review probes in `evidence/spec-review-scratch/`, and are checked in real TEAx. Where native SysIDE does not expand a multiplicity, the by-hand number is the reference, as in the report.

**Dotted override: builds what the model means** `[AGENT]`
- [x] `dotted/nest_expr`: `h.inner.x` 16, `h.t.r` 32.
- [x] `dotted/nest_neg`: -5, -10. `dotted/xnest_const`: 8, 16. `dotted/xnest_neg`: -5, -10. `dotted/xnest_other`: 7, 14.
- [x] The controls give what they give today: `nest_lit` 5/10, `xnest_deep2` 5/10, `xnest_indef` 5/10, `nest_block` 16/32, `xnest_long` 8/16.
- [x] A dotted override and the block form of the same override produce the same value in every case above, none of which has a same-named feature in the nested part.
- [x] Shadowing case `d_shadow_dotted` (`Inner` has its own `q` 100): `h.inner.x` 16, `h.t.r` 32. The block form `d_shadow_block` still gives 200/400, which is what that model means.
- [x] Each further dotted variant gives the model's number or a named refusal, pinned by a case: an expression in a specializing part def, and an override through a multi-valued part (`:>> cells.capacity = q`).
- [x] `test_dotted_override_expression_reaches_package` (`tests/conformance/test_redefinition_forms.py:125`) passes with its `xfail` removed and checks that the base-default input is gone and `h.q` is 8.0; a TEAx test pins the computed 16/32 (that test file reads only the generated inputs, and the default lane does not run TEAx).
- [x] Two dotted overrides on one target, and a dotted override combined with a block override on the same target, are refused by name (design D2). Today document order decides them (3.0 and 5.0 for the model's 4.0 and 6.0). This also newly refuses `dotted_outer_block_inner`, which builds the correct 4.0 today; the receipt says so.

**Count from a redefined Integer default: builds the redefined count** `[AGENT]`
- [x] `default_count/default_count_usage`: 3 cells, `pack.total` 9.6.
- [x] `default_count/default_count_spec`: 3 cells.
- [x] `default_count/control_attribute_keyword` (usage writes `attribute :>> cell_count = 3`): 3 cells, 9.6.
- [x] Two usages of one part def with different counts each build their own count (for example `pack_a : Pack { :>> cell_count = 3; }` and `pack_b : Pack;` build 3 and 2 cells).
- [x] Dotted count override `c_dotted_count` (`part car : Car { :>> pack.cell_count = 3; }`): 3 cells, `car.energy` 9.6. Today it builds 2 cells and 6.4.
- [x] Dotted count through a named member, `dotted_count_through_named_member` (`:>> packs.cell_count = 3` beside `part a : Pack :> packs`): 3 cells per pack, total 6. Today it builds 2 per pack, total 4.
- [x] Case `g2__usage_override_of_referenced_bound` (a silent-loss case in the refusal corpus) changes from 2 copies to 3: its stored answer is re-captured, its `loss` entry removed, and its family dropped from `tests/conformance/test_silent_loss_seams.py:26`.

**Written-out membership list: refused by name** `[AGENT]` (design D4)
- [x] `membership/list_only` is refused (`check` exit 1) with a named code, and the message names the subsetting form that works (`part a : Server :> servers { ... }`).
- [x] A package-level list and a dotted list (`:>> rack.servers = (a, b)`) are refused the same way, each with a case. Both build 20 for 35 today. A list with a repeated referent (`(a, a, b)`) is refused, with a case.
- [x] `membership/list_with_subsets` (s7) still gives 35.
- [x] The only list that builds is one naming exactly the parts that subset the collection on its own declaration, with those parts filling its count (s7). A list that disagrees with them is refused, with a case.

**Calc inputs: wired by the formal SysIDE resolves; ambiguous inputs refused by name** `[AGENT]`
- [x] `p_explicit_rename` (`in y redefines b = small; in x redefines a = big;`) builds and gives 7. Today it passes `check` and crashes at run.
- [x] `positional/positional_byname` still gives 7, and in-order unprefixed inputs (`p_inorder`) still give 7.
- [x] `positional/positional_reversed` is refused (`check` exit 1) with a named code. The message states both readings and the form for each: as written, SysIDE binds `small` to `Sub::a` (`in a = small;` says that plainly); if the modeller meant by name, `in :>> b = small;`. It names parameters, not numbers, because the generator does not evaluate the model (amended 2026-10-28, `[AGENT]`; the earlier text asked for -7 and 7). Pinned by `tests/conformance/test_calc_input_name_message.py`.
- [x] Each other positional variant is refused with a message that names the binding cause, the formal involved and the form that works, pinned by a case: renamed unprefixed inputs (`p_renamed`, today crashes at run), fewer inputs than the definition (`p_fewer_other`), a mix of `:>>` and unprefixed inputs (`p_mixed`), an unprefixed and a `:>>` input on the same formal (`p_mixed2`), and an unprefixed input past the definition's last parameter (`k5`). Today's `SI_RENDERING_COLLISION` and `SI_ID_UNSTABLE` refusals for these do not meet this, because they describe a naming or identity problem, not the binding.

**Calc usage with its own result expression: refused by name** `[AGENT]` (RG1-3, the entry in the RG-1 recommendations file that recommends refusing this shape)
- [x] `result_expression/result_expression` is refused (`check` exit 1) with a named code.
- [x] Case `calc-usage-result__bare_result__other_expression_site` and the four other cases of the same shape (`conditional-expression__conditional_resolved_branches__other_expression_site`, `conditional-expression__conditional_unresolved_branch__other_expression_site`, `indexed-reference__indexed_reference__other_expression_site`, `invocation-callable__unsupported_callable__other_expression_site`) move from generated to refused, and their stored answers in `tests/expectations/refusal_cases/cases/` are re-captured.
- [x] Control `calc-usage-result__no_bare_result__other_expression_site` still generates, unchanged.

**Across all five**
- [x] **Nothing else that builds today changes.** Whole-corpus byte check by the method of `.project/active/repeated-rollup-collision/evidence/corpus-receipt.md` (every generating root, generated on main and on this branch, `diff -rq`). Every root that differs or newly refuses is listed in a receipt with its reason. A root that newly refuses for ambiguous calc inputs was building SysIDE's opposite number or crashing at run; the receipt says which.
- [x] **dc3 unchanged.** Regenerating `/home/reid/src/dc3/models` gives a package byte-identical to `/home/reid/src/dc3/exploration/ac_dc_baseline/dc3_baseline/`, or every difference is explained. dc3 is read-only.
- [x] **fusion-tea checked.** Regenerate `/home/reid/src/fusion-tea/models` on main and on this branch, with output under this item's `evidence/` (fusion-tea stays read-only), and list every usage that newly refuses or whose numbers change. Run it once per design folder, with the library: on the whole `models/` tree a refusal ends the run, and on main that tree already stops at an unrelated `SI_RENDERING_COLLISION` (`designs/aries_cs_transfer/nominal_brayton.sysml:60`). Where a folder does not generate on main, run `check` on both sides and list the refusals. Its migration ledger (`/home/reid/src/fusion-tea/models/stellarator_migration_ledger.md:36-39`) reordered calc inputs on the basis that binding is by name, which this item treats as ambiguous for unprefixed inputs.
- [x] **Product limits are written down** in `docs/architecture/modeling-assumptions.md`: each new refusal with the form that works, and the passages this item makes false are corrected: `:242` and `:723` (result expression), `:368-400` (dotted override), `:749-754` (count) and `:758` (positional note).
- [x] **agentic-mbse guidance is corrected, or a cross-repo follow-up is filed before close.** Today it teaches the wrong behaviour for each fixed shape: the dotted override warning ("Value overrides", `project_templates/MODELING_GUIDE.md.template:235`, `skills/sysml-conventions/SKILL.md:302`, and `docs/patterns/semantic-operators.md`); the count warning (`MODELING_GUIDE.md.template:109`, and the same heading in `skills/sysml-conventions/SKILL.md`); and, if the list is refused, a warning in agentic-mbse's own pattern docs (`docs/patterns/`). The positional warning (`MODELING_GUIDE.md.template:233`, `L2_POSITIONAL_BINDING`) stays true and gains the refusal; its "rename on purpose with `redefines`" advice becomes true once that form builds. `docs/syside/examples/unit_evaluation.md` is left alone, because it is vendored SysIDE documentation, not agentic-mbse guidance.
- [x] **Backlog rows are closed or rewritten** at close. `[POSITIONAL-FORMAL-REDEFINITION]`'s premise is corrected to what the report found, and the row closes only once every positional variant's refusal names the binding cause, the formal and the form that works (its original ask). A new row is filed for the general unread-values check (below).

## Known Requirements

- **[NEED]** No model that builds gives a number different from what the model says, with no warning. (Owner-verbatim priority, above.)
- **[INHERITED: `.project/product/0003-no-workarounds-for-bad-models.md`]** We follow what KerML, SysML v2 and SysIDE support; no workarounds to accept bad models.
- **[INHERITED: `.project/adr/0004-derive-occurrences-from-exact-evidence-or-refuse.md`]** No occurrence or value is chosen by arrival order, first match or proximity; a shape the generator cannot derive exactly is refused by name.
- **[INFERRED]** General rule, from the orchestrator's brief `[AGENT]`: where SysML's meaning is clear and the generator already has the machinery, build what the model means; otherwise refuse by name, with a message naming the form that works. Never build silently with a different number.
- **[INFERRED]** Every calc input binds to the formal SysIDE says it redefines, as constraint inputs already do. Reason `[AGENT]` (review resolution, 2026-10-28): where the model names the formal, with `:>>`, `redefines` or an unprefixed input whose name matches, building that formal is what SysML says.
- **[INFERRED]** An input written without `:>>` or `redefines` is refused when its name differs from the name of the formal SysIDE says it redefines (not a position counted by the generator). Reason `[AGENT]`: the modeller's intent is unclear there, by position as SysIDE reads it or by name as fusion-tea's ledger assumed, so a refusal tells them instead of picking for them. The owner can reverse this to "build by position".
- **[INFERRED]** A dotted override's right-hand side is evaluated in the dotted feature's own scope (`h` for `:>> inner.x = q * 2.0`), not from inside the nested part.
- **[INFERRED]** Every refusal goes through the existing refusal machinery: a `SiteReason` member (`src/sysml_codegen/elaboration/diagnostics.py:40`), a case under `tests/fixtures/refusal_cases/` with a stored answer, a site-account row and a mutation witness, as the repo's refusal-site practice requires.
- **[INFERRED]** Every newly accepted shape gets a fixture whose TEAx values are checked against native SysIDE, or against the by-hand number where native does not expand copies.
- **[INFERRED]** A dotted override is held to the same rules as the block form it is equivalent to: any right-hand side the block form refuses, the dotted form refuses with the same code.

## Non-Goals

- String values (the other half of `[SILENT-LOSSES-UNREPORTED]`): out, because they wait on the owner's pending String-value ruling (RG-2) and are not numbers.
- Building ambiguous unprefixed calc inputs by position: out for this item, because the modeller's intent is unclear and a refusal tells them (decision above; reversible).
- Rewriting a dotted override into its block form: out, because the right-hand side would then resolve from inside the nested part, which builds 200/400 where the model means 16/32 when that part has a same-named feature (`d_shadow_dotted`, `d_shadow_block`).
- The general unread-values check as part of this item: out, because it touches the whole extraction route and is item-sized on its own; it is filed as its own backlog row at close.
- Constraint inputs: out, because they already bind by the parser's position (`tests/fixtures/modeled_default_fidelity/PROVENANCE.md:27-32`).
- `[REDEFINITION-DROPS-COUNT]` (a redefinition that does not restate its count): separate row.
- U2 (dc3 finding: nested named subsets): checked in the report and correct (25, 20, 45).

## Open Questions / Deferred to design

- **Membership list: read or refuse.** Both outcomes are acceptable here. Read it only if that is a contained change; otherwise refuse it. If read: what happens when the list disagrees with subsetting parts or with the multiplicity (not checked).
- **Dotted override mechanism:** how the expression reaches the value builder, keeping the dotted feature's scope. Design picks.
- **Native SysIDE is not a full reference for the dotted override.** Native evaluates the dotted redefining feature to the model's value (16.0), but when it evaluates the downstream `t.v = inner.x` in scope `h` it gives 1.0 for every dotted form, including the literal form the generator already builds as 5.0. So acceptance uses the redefining feature's native value and, for cases without shadowing, the block form's native downstream value; for the shadowing case it uses the by-hand number (32). Surfaced here rather than resolved; the brief's rule names "the value native SysIDE and KerML give", and here they part.
- **Default count:** both causes need handling (keyword-less writers are `ReferenceUsage`; a usage's writer is dropped when the bound is written in a part def), and the dotted count override also lacks a qualified name. Whether one change covers all three, and what happens with several writers at the same level, is for design.
- **Result expression refusal site**, and whether the lost `in v = x` binding (`owned_members` iteration, `elaborate.py:1968`) also affects other paths that read `owned_members` the same way.
- **Unread values:** whether design needs any part of a general check (every value the model writes is read into the package or refused by name) to close these five shapes.
- **Result expression meaning:** my reading is that the usage's own expression and the definition's inherited `return r = 2.0 * v` both bind the same result and disagree, so the model has no single value. Not checked against the KerML text. It supports refusing, and does not change the decision.

---

## Related Artifacts

- **Brief:** `.project/active/silent-wrong-numbers/briefs/spec.md`
- **Reproduction:** `.project/active/silent-wrong-numbers/evidence/repro/report.md`
- **Spec review:** `.project/active/silent-wrong-numbers/spec-review.md`; probes in `evidence/spec-review-scratch/`
- **Earlier evidence:** agentic-mbse `.project/execution/evidence/redef-forms-20261024/`; agentic-mbse `b27427da:.project/active/generated-results-guidance/evidence/risk1-reruns.md`; `.project/active/repeated-rollup-collision/evidence/double-count/report.md` (s7)
- **Retained RG-1 recommendations:** `c381fb00:.project/active/subset-profile-conformance/rg1-recommendations.md` (RG1-3)
- **Product lens:** `.project/active/silent-wrong-numbers/product-lens.md`
- **Design:** `.project/active/silent-wrong-numbers/design.md` (to be created)

---

**Next Steps:** After approval, proceed to `/_my_design`.
