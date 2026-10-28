# Audit TEAx sample (HEAD 7604c1c5)

Run with `scripts/teax_sample.sh <new out dir> <model dir>...` (generates each folder through `run_codegen` from this checkout's `src/`, then evaluates in real TEAx with the dc3 venv). Models are the spec's own reproducers, read from `evidence/repro/`, `evidence/spec-review-scratch/` and `evidence/design-review-probes/`, not the test fixtures. The fixture copies under `tests/fixtures/{dotted_override,default_count,membership_list,calc_input_formal}/` were also diffed against these sources: all identical.

## Spec numbers

| Shape | Model | Spec | TEAx on HEAD |
|---|---|---|---|
| Dotted | `repro/dotted/nest_expr` | 16 / 32 | 16.0 / 32.0 |
| Dotted | `repro/dotted/xnest_other` | r 14 | 14.0 |
| Dotted | `spec-review-scratch/d_shadow_dotted` | 16 / 32 | 16.0 / 32.0 |
| Dotted (control) | `spec-review-scratch/d_shadow_block` | 200 / 400 | 200.0 / 400.0 |
| Count | `repro/default_count/default_count_usage` | 3 cells, 9.6 | 3 cells, 9.6 |
| Count | `repro/default_count/default_count_spec` | 3 cells | 3 cells |
| Count | `spec-review-scratch/c_dotted_count` | 9.6 | 9.6 |
| Count | `design-review-probes/dotted_count_through_named_member` | 3 per pack, total 6 | 3.0, 3.0, total 6.0 |
| Membership | `repro/membership/list_with_subsets` (s7) | 35 | 35.0 |
| Membership | `repro/membership/list_only` | refused | refused, `SI_MULTIPLICITY_UNSUPPORTED` / `elaboration_membership_list_unread` |
| Calc inputs | `spec-review-scratch/p_explicit_rename` | 7 | 7.0 |
| Calc inputs | `repro/positional/positional_byname` | 7 | 7.0 |
| Calc inputs | `spec-review-scratch/p_inorder` | 7 | 7.0 |
| Calc inputs | `repro/positional/positional_reversed` | refused, both readings | refused, `SI_BINDING_AMBIGUOUS` x2, message names `Sub::a`, `in a = small;`, `in :>> b = small;` |
| Result expression | `repro/result_expression/result_expression` | refused | refused, `SI_EXPRESSION_SOURCE_UNSUPPORTED` / `elaboration_calc_usage_result_expression` |

## Audit's own probes (`probes/`)

| Probe | Model means | HEAD |
|---|---|---|
| a1 dotted count with a reference value (`:>> pack.cell_count = n`) | 3 cells | refused, `SI_MULTIPLICITY_UNRESOLVED` (loud, not wrong) |
| a2 usage count as an expression (`= 1 + 2`) | 3 cells, 9.6 | 9.6 |
| a3 reversed order, every input `:>>` | 7 | 7.0 |
| a4 calc def specializing another, in-order inputs | 7 | refused, `extraction_calc_def_no_output` (known, unrelated; plan Phase 6 deviation) |
| a5 dotted count plus a block override of the same count | refuse | refused, `occurrence_count_writers_incomparable` |
| a6 s7 with the list reordered `(b, a)` | 35 | 35.0 |
| a7 one dotted expression reads another dotted target | 16, 17, 34 | 16.0, 17.0, 34.0 |
| a8 dotted count in a specializing part def (design lens falsifier) | 9.6 | 9.6 |
| a9 dotted count through a multi-valued part | 9.6 each, 19.2 | 9.6, 9.6, 19.2 |
| a10 rack1's list names rack2's members `(rack2.a, rack2.b)` | refuse (the list does not name rack1's own members; by the list, 15 + 50 = 65) | **builds, exit 0: rack1.total 35.0** (rack1's own a and b). Finding B1. |
