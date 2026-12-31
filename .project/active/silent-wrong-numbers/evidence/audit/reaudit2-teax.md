# Re-audit 2 TEAx runs (B2), HEAD 618e15ea

Run with `scripts/teax_sample.sh`.

| Probe | What it tries | Model means | HEAD |
|---|---|---|---|
| `repro/membership/list_with_subsets` (s7) | control | 35 | 35.0 |
| `probes/a6_list_reordered` | `(b, a)` | 35 | 35.0 |
| `reaudit-probes/b1_package_level_same_names` | package parts with the members' names | 35 | 35.0 |
| `reaudit-probes/b2_inherited_list_two_usages` | list in the def, rack2 redefines b | 35, 65 | 35.0, 65.0 |
| `reaudit-probes/b3_alias_to_other_parents_member` | aliases to rack2's redefined members (B2) | refuse | refused, `elaboration_membership_list_unread` |
| `probes/a10_list_names_other_parents_members` | `(rack2.a, rack2.b)` (B1) | refuse | refused |
| `reaudit2-probes/c2_member_redefined_in_specializing_def` | own member redefined in a specializing def | 60 | 60.0 |
| `reaudit2-probes/c3_usage_redefines_member_and_lists` | usage redefines a and lists its own members | 21 | 21.0 |
| `reaudit2-probes/c4_list_in_def_usage_redefines_one` | list in the def, rack2 redefines a | 35, 25 | 35.0, 25.0 |
| `reaudit2-probes/c1_alias_unredefined_member` | alias to `rack2::a` where rack2 does not redefine `a` | 35 (the feature `Rack::a`) or refuse | refused first for another reason: rack2's `:>> a.power = 60.0` against `Rack::a`'s `:>> power default 15.0` (`elaboration_deep_override_writers_incomparable`, design D2). The list question is not reached. |
