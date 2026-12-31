# Corpus, dc3 and execution-lane receipt (silent-wrong-numbers, Phase 8)

**The answer.** Across the whole corpus, seven roots that exist on main change, and every one is a change this item set out to make: one count now builds the right number (g2), five calc usages with their own result expression stop generating, and one already-refused case gives a different first reason. Everything else that differs is a new fixture or case added by this item. dc3 is byte-identical. The real-TEAx lane passes 178 of 178.

## How it was run

- Base: `cc6ac4d0` (main), detached worktree `/tmp/claude-1000/swn-base-cc6ac4d0`, run `evidence/corpus/base-a` (Phase 0; a second base run `base-b` was identical).
- Branch: `72042ecf` (Phase 7 commit; Phase 8 changes no `src/` or `tests/`), run `evidence/corpus/final`, from `/tmp/claude-1000/swn-runall.sh final`. Its `sysml_codegen` came from this checkout's `src/` (first line of `final.status.txt`).
- Both sides use this branch's fixture list (`.project/active/named-subset-members/evidence/scripts/corpus_all.py`), so a root added by this item appears only on the branch side.
- `evidence/corpus/diff.txt` is `diff -rq base-a final` (107 lines). The plan's stencil named the folder `branch-final`; it is `final` here, to match `final-vs-base.txt`. `final` is also identical to the Phase 7 run (`phase7-vs-base.txt` and `final-vs-base.txt` agree line for line once the folder name is normalised).
- Root counts: base 478 roots (197 generated, 281 refused, 0 crashed); branch 523 roots (216 generated, 307 refused, 0 crashed). The 45 extra roots are all new (below): 24 generate, 21 refuse. 197 + 24 − 5 = 216 and 281 + 21 + 5 = 307.

## Roots on main whose output changed (7)

| Root | Main | Branch | Phase | Why |
|---|---|---|---|---|
| `refusal_cases__g2__usage_override_of_referenced_bound` | generated, 2 `racks` | generated, 3 `racks` | 3 | The count is read from the usage's override (`part tuned : Site { attribute :>> n default 3; }`) through the shared writer rule, instead of the definition's default 2. 6 files differ (`contracts/model_contract.json`, `contracts/package_contract.json`, `inputs/fx_params.json`, `pipelines/pipeline.yaml`, `schemas/fx_params.py`, `tests/test_implementations_runnable.py`). Main built the wrong number with exit 0. |
| `refusal_cases__calc-usage-result__bare_result__other_expression_site` | generated | refused, `SI_EXPRESSION_SOURCE_UNSUPPORTED` / `elaboration_calc_usage_result_expression` | 5 | A calc usage with its own result expression. Main dropped the expression and the `in v = x` binding; the package failed at run on a null input. |
| `refusal_cases__conditional-expression__conditional_resolved_branches__other_expression_site` | generated | refused, same reason | 5 | Same shape (the result expression is a conditional). |
| `refusal_cases__conditional-expression__conditional_unresolved_branch__other_expression_site` | generated | refused, same reason | 5 | Same shape. |
| `refusal_cases__indexed-reference__indexed_reference__other_expression_site` | generated | refused, same reason | 5 | Same shape (indexed reference). |
| `refusal_cases__invocation-callable__unsupported_callable__other_expression_site` | generated | refused, same reason | 5 | Same shape (unsupported callable). |
| `refusal_cases__calc-usage-binding__undeclared_input` | refused, `SI_EDGE_DANGLING` / `elaboration_bound_input_formal_missing` | refused, `SI_BINDING_AMBIGUOUS` / `elaboration_calc_input_past_last_formal` | 6 | `calc c : Twice { in x = a; in z = a; }`: `in z` is an input past the last parameter, now caught first. Still refused. The old site stays witnessed by the new constraint case `constraint-binding__undeclared_input`. |

In `diff.txt` the five result-expression roots show as ten `Only in base-a/<root>: …` lines each (the generated package) and one `Only in final/<root>: REFUSED.txt` each. The g2 root is the six `Files … differ` lines, and `undeclared_input` is the one `REFUSED.txt differ` line. The control `calc-usage-result__no_bare_result__other_expression_site` still generates, byte-identical.

## New roots (45, branch side only)

Generated (24):

- Phase 2, dotted overrides (14): `dotted_override__{nest_expr, nest_neg, nest_lit, nest_block, xnest_const, xnest_neg, xnest_other, xnest_deep2, xnest_indef, xnest_long, d_shadow_dotted, d_shadow_block, specializing_def_expr, multi_valued}`. Numbers pinned in `tests/execution/test_dotted_override_teax.py`.
- Phase 3, counts (6): `default_count__{default_count_usage, default_count_spec, control_attribute_keyword, two_usages, c_dotted_count, dotted_count_through_named_member}`. Pinned in `tests/execution/test_default_count_teax.py`.
- Phase 4 (1): `membership_list__list_with_subsets` (s7 with the subsetting restated, 35). Pinned in `tests/execution/test_named_subset_members_teax.py`.
- Phase 6 (3): `calc_input_formal__{p_explicit_rename, p_inorder, positional_byname}` (all 7). Pinned in `tests/execution/test_calc_input_formal_teax.py`.

Refused (21), each a new refusal case with a stored answer:

| Phase | Cases | Reason |
|---|---|---|
| 2 | `deep-override__two_dotted_writers__{def_and_usage, nested, reordered}`, `deep-override__dotted_under_outer_block`, `deep-override__block_under_outer_dotted` | `SI_REDEFINITION_INVALID` / `elaboration_deep_override_writers_incomparable` |
| 3 | `count-writers__two_dotted_writers` | `SI_REDEFINITION_INVALID` / `occurrence_count_writers_incomparable` |
| 4 | `membership-list__{list_only__part_usage, disagrees_with_subsets, shorter_than_count, repeated_referent, single_value, package_level, dotted}` | `SI_MULTIPLICITY_UNSUPPORTED` / `elaboration_membership_list_unread` |
| 5 | `calc-usage-result__own_result_expression` | `SI_EXPRESSION_SOURCE_UNSUPPORTED` / `elaboration_calc_usage_result_expression` |
| 6 | `calc-input-formal__repeated_formal`, `calc-input-formal__name_not_formal__mixed` | `SI_BINDING_AMBIGUOUS` / `elaboration_calc_input_formal_repeated` |
| 6 | `calc-input-formal__past_last_formal` | `SI_BINDING_AMBIGUOUS` / `elaboration_calc_input_past_last_formal` |
| 6 | `constraint-binding__undeclared_input` | `SI_EDGE_DANGLING` / `elaboration_bound_input_formal_missing` (keeps the old site witnessed; not a new refusal) |
| 7 | `calc-input-formal__name_not_formal__{reversed, renamed, fewer}` | `SI_BINDING_AMBIGUOUS` / `elaboration_calc_input_name_not_formal` |

`deep-override__block_under_outer_dotted` is the design's `dotted_outer_block_inner`: the outer dotted override and the inner block override reach one target with no order between them. Main built 4.0, which happens to be the right number, but only by the order the writers arrived in; it is now refused (design D2, owner Q2).

## Newly refused for ambiguous calc inputs: what main did

The spec asks whether each such root was building SysIDE's opposite number or crashing at run. In the corpus all of them are new cases, so main was run on each case model (`generate`, base `src/`, outputs in `/tmp/claude-1000/swn-main-ambig/`):

| Case | Model | Main | Which |
|---|---|---|---|
| `name_not_formal__reversed` | `in b = small; in a = big;` | generate 0, `diff.r` = 7.0 | SysIDE's opposite number (SysIDE: -7.0; `evidence/repro/positional/positional_reversed/`) |
| `name_not_formal__renamed` | `in x = big; in y = small;` | generate 0, crashes at run: `'SubInput' object has no attribute 'a'` | crash at run (`evidence/spec-review-scratch/p_renamed/run.txt`) |
| `name_not_formal__fewer` | `in b = small;` (b defaulted) | refused, `SI_RENDERING_COLLISION` | already refused on main |
| `name_not_formal__mixed` | `in :>> b = small; in a = big;` | refused, `SI_RENDERING_COLLISION` | already refused on main |
| `past_last_formal` | `in a = big; in b = small; in c = 1.0;` | refused, `SI_EDGE_DANGLING` | already refused on main |
| `repeated_formal` | `in a = big; in :>> a = small;` | refused, `SI_ID_UNSTABLE` | already refused on main |

For fusion-tea, see `evidence/fusion/receipt.md`.

## dc3

`/home/reid/src/dc3` at `8bfdc28`, archived to `/tmp/claude-1000/swn-dc3-8bfdc28/`, generated with `--package-name dc3_baseline` and dc3's own license. Generate exits 0; `diff -rq` against the Phase 0 output is empty (`evidence/dc3/final-vs-base.txt`, empty; `final-generate.txt`). Phase 0's output was itself identical to dc3's committed `exploration/ac_dc_baseline/dc3_baseline` (`evidence/dc3/base-vs-committed.txt`). dc3 was byte-identical at every phase.

## Real-TEAx lane

Run once on the branch commit and once on base, each in a fresh folder, with `.project/active/repeated-rollup-collision/evidence/execution-lane/lane.sh`, adapted: the original starts with `rm -rf "$L"`, which this item's shell rules forbid, so the copy run (`/tmp/claude-1000/swn-lane-tools/lane.sh`) refuses if the folder exists instead. Nothing else changed. agentic-mbse `b719f14d` (wheel), TEAx `8d877460`.

| codegen | archive sha256 | result |
|---|---|---|
| `72042ecf` (branch) | `fa48d85fcb257e01…` | 178 passed, 0 failed, 0 skipped |
| `cc6ac4d0` (base) | `f21c9912cb44bd3c…` | 152 passed, 0 failed, 0 skipped |

The 26 extra are this item's: 16 `test_dotted_override_teax.py`, 6 `test_default_count_teax.py`, 3 `test_calc_input_formal_teax.py` and 1 new row (s7) in `test_named_subset_members_teax.py`. Compared by test ID (junit XML), no base test is missing; six `test_named_subset_members_teax.py` IDs carry a new parameter index (`expected2` to `expected7`) because the s7 row was inserted before them. Manifests: `evidence/execution-lane/provenance-72042ecf.json`, `provenance-cc6ac4d0.json`.

Not checked: the lane does not compare its numbers with native SysIDE; the numbers in the tests were written from the spec and the models.
