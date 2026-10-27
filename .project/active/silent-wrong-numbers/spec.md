# Spec: No silent wrong numbers from five model shapes

**Status:** Draft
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

**[OWNER-VERBATIM]** priority, carried from the previous items: "no silent wrong numbers". On 2026-10-27 the owner asked to focus on this group and "take on as much as you can". Each row says build-or-refuse is the owner's RG-1 call; the owner delegated it with that request, so each choice below is `[AGENT]`, with its reason, for the owner to reverse.

**Why each shape goes wrong**, briefly (detail and file:line in the report):

- Dotted override: a dotted redefinition has no qualified name, so the value builder skips it (`src/sysml_codegen/elaboration/elaborate.py:908`), and the pass that does read it keeps only literals (`elaborate.py:1211-1214`).
- Default count: the count is read by `_modeled_integer_bound` (`src/sysml_codegen/elaboration/occurrence.py:753`). Its writer list holds only `AttributeUsage` elements (`occurrence.py:1213-1216`), and a keyword-less `:>> cell_count = 3` is a `ReferenceUsage`. When the bound is written in a part def it also keeps only part-def writers (`occurrence.py:785-822`), so a part usage's override is dropped even with the `attribute` keyword. A specializing part def that writes `attribute :>> cell_count = 3` already builds 3.
- Membership list: the list is not read; only multiplicity and subsetting decide members. The form where the listed parts also subset the collection (s7) now gives the right 35, but only because the subsetting says the same thing.
- Calc inputs out of order: SysIDE parses `in b = small` as redefining `Sub::a`, the parameter at the same position (KerML's implied redefinition of parameters by position). A calc consumer's port takes the member's own name instead (`elaborate.py:1978-1984`), so the pipeline wires `b ← small`. Constraint consumers already take the parser's formal and bind by position. The backlog row's premise ("current elaboration follows parser redefinition identity") is not true for calc inputs.
- Result expression: the usage's own expression is ignored and, separately, its `in v = x` binding is lost (suspected cause in the backlog row: the `owned_members` iteration in `_collect_bound_members`, `elaborate.py:1968`).

## Success Criteria

Numbers use the reproducers in `evidence/repro/` and are checked in real TEAx. Where native SysIDE does not expand a multiplicity, the by-hand number is the reference, as in the report.

**Dotted override: builds what the model means** `[AGENT]`
- [ ] `dotted/nest_expr`: `h.inner.x` 16, `h.t.r` 32.
- [ ] `dotted/nest_neg`: -5, -10. `dotted/xnest_const`: 8, 16. `dotted/xnest_neg`: -5, -10. `dotted/xnest_other`: 7, 14.
- [ ] The controls give what they give today: `nest_lit` 5/10, `xnest_deep2` 5/10, `xnest_indef` 5/10, `nest_block` 16/32, `xnest_long` 8/16.
- [ ] A dotted override and the block form of the same override produce the same value in every case above.
- [ ] `test_dotted_override_expression_reaches_package` (`tests/conformance/test_redefinition_forms.py:125`) passes with its `xfail` removed.

**Count from a redefined Integer default: builds the redefined count** `[AGENT]`
- [ ] `default_count/default_count_usage`: 3 cells, `pack.total` 9.6.
- [ ] `default_count/default_count_spec`: 3 cells.
- [ ] `default_count/control_attribute_keyword` (usage writes `attribute :>> cell_count = 3`): 3 cells, 9.6.
- [ ] Two usages of one part def with different counts each build their own count (for example `pack_a : Pack { :>> cell_count = 3; }` and `pack_b : Pack;` build 3 and 2 cells).

**Written-out membership list: read, or refused by name** `[AGENT]`; design picks
- [ ] Either `membership/list_only` builds exactly the members `a` and `b`, no default copies, `total` 35; or it is refused (`check` exit 1) with a named code, and the message names the subsetting form that works (`part a : Server :> servers { ... }`).
- [ ] `membership/list_with_subsets` (s7) still gives 35.
- [ ] Whichever outcome, no membership list builds a total other than the model's. If lists are read, a list that disagrees with the subsetting parts or with the multiplicity gives the model's number or a named refusal, pinned by a case.

**Calc inputs out of order: refused by name** `[AGENT]`
- [ ] `positional/positional_reversed` is refused (`check` exit 1) with a named code. The message names the input, the definition's parameter at that position, and the fix `in :>> b = small;`.
- [ ] `positional/positional_byname` still gives 7.
- [ ] A calc usage whose unprefixed inputs are in the definition's order with the definition's names still builds, unchanged.
- [ ] Every other variant gives SysIDE's number or a named refusal, each pinned by a case: a usage that writes fewer inputs than the definition, an unprefixed name the definition does not have, and a mix of `:>>` and unprefixed inputs.

**Calc usage with its own result expression: refused by name** `[AGENT]` (RG1-3)
- [ ] `result_expression/result_expression` is refused (`check` exit 1) with a named code.
- [ ] Case `calc-usage-result__bare_result__other_expression_site` moves from generated to refused, and its stored answer in `tests/expectations/refusal_cases/cases/` is re-captured. The same holds for the other four `…__other_expression_site` cases whose calc usage ends in its own result expression (`conditional-expression__conditional_resolved_branches__`, `conditional-expression__conditional_unresolved_branch__`, `indexed-reference__indexed_reference__`, `invocation-callable__unsupported_callable__`), or design shows a case does not have that shape.
- [ ] Control `calc-usage-result__no_bare_result__other_expression_site` still generates, unchanged.

**Across all five**
- [ ] **Nothing else that builds today changes.** Whole-corpus byte check by the method of `.project/active/repeated-rollup-collision/evidence/corpus-receipt.md` (every generating root, generated on main and on this branch, `diff -rq`). Every root that differs or newly refuses is listed in a receipt with its reason. A root that newly refuses for calc inputs out of order was building SysIDE's opposite number; the receipt says so.
- [ ] **dc3 unchanged.** Regenerating `/home/reid/src/dc3/models` gives a package byte-identical to `/home/reid/src/dc3/exploration/ac_dc_baseline/dc3_baseline/`, or every difference is explained. dc3 is read-only.
- [ ] **fusion-tea checked.** Regenerate `/home/reid/src/fusion-tea/models` read-only on main and on this branch, and list every usage that newly refuses or whose numbers change. Its migration ledger (`/home/reid/src/fusion-tea/models/stellarator_migration_ledger.md:36-39`) reordered calc inputs on the basis that binding is by name, which this item treats as wrong for out-of-order inputs.
- [ ] **New refusals are written down as product limits** in `docs/architecture/modeling-assumptions.md`, with the form that works for each.
- [ ] **agentic-mbse guidance is corrected, or a cross-repo follow-up is filed before close.** Today it teaches the wrong behaviour for each fixed shape: the dotted override warning ("Value overrides", `project_templates/MODELING_GUIDE.md.template:235`, `skills/sysml-conventions/SKILL.md:302`, and `docs/patterns/semantic-operators.md`); the count warning (`MODELING_GUIDE.md.template:109`, and the same heading in `skills/sysml-conventions/SKILL.md`); and, if the list is refused, `docs/syside/examples/unit_evaluation.md`, which recommends explicit lists. The positional warning (`MODELING_GUIDE.md.template:233`, `L2_POSITIONAL_BINDING`) stays true and gains the refusal.
- [ ] **Backlog rows are closed or rewritten** at close, and `[POSITIONAL-FORMAL-REDEFINITION]`'s premise is corrected to what the report found.

## Known Requirements

- **[NEED]** No model that builds gives a number different from what the model says, with no warning. (Owner-verbatim priority, above.)
- **[HARD]** We follow what KerML, SysML v2 and SysIDE support; no workarounds to accept bad models (`.project/product/0003-no-workarounds-for-bad-models.md`, owner-verbatim).
- **[HARD]** No occurrence or value is chosen by arrival order, first match or proximity; a shape the generator cannot derive exactly is refused by name (ADR 0004).
- **[INFERRED]** General rule, from the orchestrator's brief `[AGENT]`: where SysML's meaning is clear and the generator already has the machinery, build what the model means; otherwise refuse by name, with a message naming the form that works. Never build silently with a different number.
- **[INFERRED]** Calc inputs out of order are refused, not rewired by position. Reason `[AGENT]`: the only packages rewiring would change are the ones that today give the opposite of SysIDE's number, and rewiring would change them with nothing telling the modeller; a refusal tells them and names the fix. Building by position is also defensible (constraints already bind by the parser's position, and it is what KerML says), so the owner can reverse this to "build".
- **[INFERRED]** The positional refusal fires only when an unprefixed input's name differs from the definition's parameter at its position. In-order unprefixed inputs keep building.
- **[INFERRED]** Every refusal goes through the existing refusal machinery: a `SiteReason` member (`src/sysml_codegen/elaboration/diagnostics.py:40`), a case under `tests/fixtures/refusal_cases/` with a stored answer, a site-account row and a mutation witness, as the repo's refusal-site practice requires.
- **[INFERRED]** Every newly accepted shape gets a fixture whose TEAx values are checked against native SysIDE, or against the by-hand number where native does not expand copies.
- **[INFERRED]** A dotted override is held to the same rules as the block form it is equivalent to: any right-hand side the block form refuses, the dotted form refuses with the same code.

## Non-Goals

- String values (the other half of `[SILENT-LOSSES-UNREPORTED]`): out, because they wait on the owner's RG-2 String policy and are not numbers.
- Calc inputs re-wired by position: out for this item, because a refusal tells the modeller where a rewire would change their number unseen (decision above; reversible).
- Constraint inputs: out, because they already bind by the parser's position (`tests/fixtures/modeled_default_fidelity/PROVENANCE.md:27-32`).
- `[REDEFINITION-DROPS-COUNT]` (a redefinition that does not restate its count): separate row.
- U2, nested named subsets: checked in the report and correct (25, 20, 45).

## Open Questions / Deferred to design

- **Membership list: read or refuse.** Both outcomes are acceptable here. Read it only if that is a contained change; otherwise refuse it. If read: what happens when the list disagrees with subsetting parts or with the multiplicity (not checked).
- **Dotted override mechanism:** carry the expression through the value builder, or treat the dotted form as its block form. Design picks.
- **Native SysIDE is not a full reference for the dotted override.** Native evaluates the dotted redefining feature to the model's value (16.0), but when it evaluates the downstream `t.v = inner.x` in scope `h` it gives 1.0 for every dotted form, including the literal form the generator already builds as 5.0. So acceptance uses the redefining feature's native value and the block form's native downstream value, not native's read through the chain. Surfaced here rather than resolved; the brief's rule names "the value native SysIDE and KerML give", and here they part.
- **Default count:** both causes need handling (keyword-less writers are `ReferenceUsage`; a usage's writer is dropped when the bound is written in a part def). Whether one change covers both, and what happens with several writers at the same level, is for design.
- **Positional refusal scope:** a usage that writes fewer inputs than the definition, a name the definition does not have, or a mix of `:>>` and unprefixed inputs. Not checked in the report.
- **Result expression refusal site**, and whether the lost `in v = x` binding (`owned_members` iteration, `elaborate.py:1968`) also affects other paths that read `owned_members` the same way.
- **A general check for unread values.** All five shapes are parser evidence the generator never reads. Design considers a check that every value the model writes on a feature is either read into the package or refused by name. If design rules it out, Non-Goals records "out, because ...".
- **Result expression meaning:** my reading is that the usage's own expression and the definition's inherited `return r = 2.0 * v` both bind the same result and disagree, so the model has no single value. Not checked against the KerML text. It supports refusing, and does not change the decision.

---

## Related Artifacts

- **Brief:** `.project/active/silent-wrong-numbers/briefs/spec.md`
- **Reproduction:** `.project/active/silent-wrong-numbers/evidence/repro/report.md`
- **Earlier evidence:** agentic-mbse `.project/execution/evidence/redef-forms-20261024/`; agentic-mbse `b27427da:.project/active/generated-results-guidance/evidence/risk1-reruns.md`; `.project/active/repeated-rollup-collision/evidence/double-count/report.md` (s7)
- **Retained RG-1 recommendations:** `c381fb00:.project/active/subset-profile-conformance/rg1-recommendations.md` (RG1-3)
- **Product lens:** `.project/active/silent-wrong-numbers/product-lens.md`
- **Design:** `.project/active/silent-wrong-numbers/design.md` (to be created)

---

**Next Steps:** After approval, proceed to `/_my_design`.
