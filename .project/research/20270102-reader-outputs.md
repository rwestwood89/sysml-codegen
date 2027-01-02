# Keep the name of a calculation result across readers

On 2 January 2027 I changed the sole output of five fixture calculations from `out attribute result` to `return attribute result`. This declares the calculation result in the role the library already gives it. The name stays available to downstream expressions. The [previous trial](20270101-parser-trial.md) identified a conflict with the inherited result in SysIDE 0.11.0. Renaming the field changes generated packages. An explicit redefinition in the trial failed a declaration check. Restrict this change to these five single-output definitions.

## Public output

Use cb69be96 for the originals and 73cec4cd for the changed sources. Compare a live build of each original with SysIDE 0.8.4 to both live builds of the revision. Use the package name and digest procedure in the [first comparison](20270101-parser-trial.md#how-to-repeat). All 170 paths and their file contents match in all three builds.

| Fixture | Files | SHA-256 of path to file hash mapping |
|---|---:|---|
| attr_expr_probe | 58 | 7e1f2d48c955a574abdded4cfe6c1b95d922444c1877fd7c6c978933c763b85b |
| d38_caret | 29 | 39a44cf5d71d7de0a7797e95b808acba4c7b24934710c1fbb56d2d5d09123e2f |
| quoted_owner_formula | 25 | df5615a9a5a8e4c5601cafc85e794f5f18749807aeb61c50e3d85d1ff2a61202 |
| sample_model | 15 | 97675e0d7f622e95d858a26144c0522a328655a732243d89342d45e40f002d0e |
| unresolvable_attr_probe | 43 | cf45f36c1d019bc885aa82510e69a2d91e83742c3dd7faaa4abbdbf4ee28b1cf |

Use the pinned reader to capture each amended source through `scripts/capture_v6_batch.py` and check relocation and live replay. Only the five digests changed in the accepted batch. Outside source and integrity records, three graphs match exactly. In attr_expr_probe and unresolvable_attr_probe the positions of Base::Anything and Base::DataValue swap on one reference, changing the fingerprint. Leave the ordering visible.

## What still prevents a reader change

The trial used a disposable checkout with the candidate version and library digest. All 22 tracked snapshot roots have the same source inventories across captures. For catf_mfe_d5, construct the variant from catf_mfe_model with `scripts/make_d5_variant.py` and `--formals pumping_speed_total` before capture. Verify its source inventory against the pinned snapshot. The public package comparison passed 29 tests with the candidate captures. Keep those captures out of the pinned release.

Load the model directory of every answer from `tests.helpers.refusal_cases.cases.all_answers()` via SysideAdapter under each reader. The pinned parser reported no errors on those 290 cases. In the trial, a namespace-distinguishability warning becomes an error in five cases.

- calc-def-identity__duplicate_name
- calc-def-member__second_value
- calc-input-formal__name_not_formal__fewer
- calc-input-formal__name_not_formal__mixed
- calc-input-formal__repeated_formal

All five expect a generator refusal. An earlier parse failure cannot supply the expected generator reason. The mutation tests share a scan across the entire set, so one such failure affects many tests. The only other change to the sorted parser warning and error codes was a new invocation-expression-missing-arguments warning in push-down-sum-shape__zero_arguments. None of the 74 expected positive cases acquired a parser error.

Keep SysIDE 0.8.4 until the generator checks can be tested independently of those parser refusals and the full candidate suite passes. Preserve the distinction between a parser diagnostic and the actual generator reason.

## Pinned regression tests

At 73cec4cd the licensed default suite passed 10,390 tests with 11 skips. All 208 separate execution tests passed using the agentic-mbse wheel from b8f62e20 and TEAx e9b94110. Use a dedicated environment with the generator source and unpacked wheel on the interpreter path. The station subprocesses set their own import path. An older temporary environment referenced missing checkouts and the dc3 environment exposed a simulation package finder as an undeclared read. The final run used the dedicated environment with only the intended sources. The batch check reported 14 graphs, 23 refusals, two previously recorded transitions and zero deviations.
