# Re-audit TEAx runs (B1), HEAD 287e915d

Run with `scripts/teax_sample.sh`. Models in `reaudit-probes/` unless named.

| Probe | What it tries | Model means | HEAD |
|---|---|---|---|
| `repro/membership/list_with_subsets` (s7) | control | 35 | 35.0 |
| `probes/a6_list_reordered` | s7 with `(b, a)` | 35 | 35.0 |
| `probes/a10_list_names_other_parents_members` | `(rack2.a, rack2.b)` (the original B1) | refuse | refused, `elaboration_membership_list_unread` |
| b1 package-level `a`, `b` with the same names | bare names could resolve outward | 35 (inner names win) | 35.0 |
| b2 list and members in the part def; rack2 overrides `b` | inherited list, two usages | 35 and 65 | 35.0 and 65.0 |
| b3 `alias ra for rack2::a; alias rb for rack2::b;` then `(ra, rb)` in rack1 | bare alias names to rack2's redefined members | refuse (by the list, 60 + 50 = 110) | **builds, exit 0: rack1.total 35.0**. Finding B2. |
| b4 rack nested in a hall of the same type | inner names vs outer | 35 | refused, `SI_OCCURRENCE_AMBIGUOUS` (unrelated, existing) |
| b5 list in a nested `sub : Pool` whose own type has no `a`, `b` | bare names resolve to the enclosing rack's members | refuse | refused, `elaboration_membership_list_unread` |
| b6 `(rack2::a, rack2::b)` | qualified names | refuse | refused, `elaboration_membership_list_unread` |
