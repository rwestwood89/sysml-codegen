# Audit: No silent wrong numbers from five model shapes

**Verdict:** Certify (after two re-audits on 2026-10-28: B1 and B2 fixed; see "Re-audit (B2, A6)" at the end)
**Audited:** 2026-10-28
**Branch:** `silent-wrong-numbers`
**Commit:** `7604c1c5` (code diff `cc6ac4d0..7604c1c5 -- src tests docs`)

---

## The Point

Five shapes of valid SysML built a package whose number differed from the model's, with `check` and `generate` both exiting 0 and no warning: a dotted override with an expression (`:>> inner.x = q * 2.0` built the base default 1.0 instead of 16), a count read from a redefined Integer default (2 cells instead of 3), a written-out membership list (two default copies, 20 instead of 35), calc inputs written out of order without `:>>` (7 where SysIDE binds by position and gives -7), and a calc usage with its own result expression (ignored, and its input binding lost). The owner's priority is **[OWNER-VERBATIM]** "no silent wrong numbers", and he asked to "take on as much as you can". The product promise is that the generator parses with SysIDE, walks the tree and rebuilds the math the model states, or refuses by name with the form that works (P-004, P-003, ADR 0004). After this item each shape must either build the model's number, checked in real TEAx, or refuse by name, and nothing else that builds today may change without being listed.

## Summary

The five shapes are closed as the spec asks, and I reproduced the spec's numbers in real TEAx on HEAD for every shape. The test lane, corpus, dc3, lint and types all match the implementer's claims on HEAD. One gap remains: the membership-list check compares only the last name of each listed part, so a list naming another part's members (`(rack2.a, rack2.b)`) is accepted and builds the local members' number with exit 0 (B1). It is narrow and contrived, but it is a list the spec says must be refused, and it builds silently.

## Product Judgment

This is the right piece of work. Every change is either the model's number or a named refusal, and the refusals name the form that works. The independent product lens (block in `evidence/audit/product-lens-block.md`) found nothing that blocks:

- **audit-F1** (lens): the count reader and the deep pass still each work out which part a dotted override reaches. The run-time count check (`_check_count_writers`, `src/sysml_codegen/elaboration/elaborate.py:1478`) keeps a disagreement loud, but skips a count whose bound has no value node (`elaborate.py:1490`). I probed dotted counts through a specializing def, a multi-valued part, a named member and a reference value (probes a1, a8, a9); all gave the model's count or refused. Still true in the code; recorded as advisory A1.
- **audit-F2** (lens): no general "every written value is read or refused" check. Already deferred to `[UNREAD-VALUES-CHECK]` in `.project/backlog/BACKLOG.md`. Note only.
- The lens's smell "two representations kept in sync" fired on audit-F1. Design review accepted the run-time check as the backstop (C1, D3); with the skip being the only hole and no model found that reaches it, I confirm that disposition as advisory, not blocking.
- Earlier lens blocks (spec, design): all findings have a resolution; none is an open `BLOCK`.
- Open owner decision, not a finding: when the fusion-tea `:>>` patch (`follow-ups/fusion-tea-byname-inputs.patch`) lands relative to this merge (design Q1b). Without it, five fusion-tea folders that generate on main stop at `check`.

## Blockers

- **B1. A membership list that names another part's members is accepted and builds the local members' number.** `_check_membership_list` (`src/sysml_codegen/elaboration/elaborate.py:1020-1053`) takes only the last segment of each listed reference (`use.path.leaf.element_id`, `:1034`) and compares its slot with the slots of the collection's named members. Two occurrences of one part def share those slots, so `part rack1 : Rack { part :>> servers = (rack2.a, rack2.b); }` passes the check. In TEAx it builds `rack1.total` 35.0 (rack1's own `a` and `b`) with exit 0, while the list says rack1's servers are rack2's parts (15 + 50 = 65 with rack2's override). The model is contradictory, so the right outcome is a refusal; either way the build is not what the list states. Probe: `evidence/audit/probes/a10_list_names_other_parents_members/`, result in `evidence/audit/teax-sample.md`. This breaks the spec criterion "The only list that builds is one naming exactly the parts that subset the collection on its own declaration … A list that disagrees with them is refused" and design invariant 5 ("names exactly its named members"). What should change: accept a list only when each referent resolves to a member occurrence in the same parent (for example, compare the referents' resolved occurrences, or require a bare name whose path has no prefix), and add the probe as a refusal case. The impact if left: a model of this shape gets a silent wrong number, the thing this item exists to stop.

## Advisory

- **A1. The count check skips a count whose bound attribute has no value node** (`elaborate.py:1490`, `if valued is None: continue`). That is the one case where a mismatch between the count reader's dotted walk and the deep pass would not be caught. I found no model that reaches it. If it can be reached, a count could be read from the wrong writer silently. Consider refusing as an internal defect there instead of skipping, which costs nothing when it never fires.
- **A2. The count reader silently skips a dotted override whose path the factory cannot build** (`src/sysml_codegen/elaboration/occurrence.py:1022`, `except (SemanticEvidenceError, KeyError): continue`). The comment says the deep pass refuses such a path. For `SemanticEvidenceError` that is true: the deep pass calls the same factory without a catch (`elaborate.py:1430`). For `KeyError` (a segment or leaf with no slot) it rests on the run-time count check, which has the gap in A1. Narrowing the catch to `SemanticEvidenceError`, or letting the `KeyError` case reach the count check, would make the claim exact.
- **A3. The writer-attachment rule now exists twice.** `_writer_reaches` (`occurrence.py:818`) decides whether a writer's owner attaches to a scope from the type closure and `usage_redefines`; `_attachment` (`elaborate.py:876-904`) enumerates the same scopes from `occurrences_for_type` and `occurrences_for_declaration`. The Phase 1 notes give the reason they agree and the corpus was byte-identical, but nothing checks it at run time. Not a second copy of the precedence order (that is only in `writer_precedence`, `occurrence.py:792`), but a second copy of its scope filter.
- **A4. A dotted alias in a part def gets the alias provenance tag `part_def`, where the block form gives `part_usage`.** `alias_shape` is read from the dotted feature's owner (`elaborate.py:1266-1270`); the design listed this read among those to redirect. It only feeds `OutputAlias.shape` (`elaboration/project.py:1114`), a provenance tag, so no number moves.
- **A5. Two broad reasons share one site.** The membership refusal uses one site and one message for three forms (declaration, package-level, dotted). This was a plan decision (Found while planning, item 6); noted only because a mutation of that site cannot tell the forms apart.

## Findings Detail

### Plan completion

All phases 0-8 are implemented as their notes say; I found no placeholder code, TODO or partial implementation in the changed `src/` files. Plan checkboxes for phase validation are ticked by the implementer; the one open box (Phase 8, "every spec criterion has a checked box") is now met in the spec text after the `7604c1c5` amendment. Two src changes landed after the implementer's final receipts (`47fd0299`, the repeated-parameter message); I re-ran the lane, corpus, dc3 and the TEAx files on HEAD to cover them. The shared "Phase exit check" boxes at the top of the plan are a template and stay unticked; per-phase notes record each exit check.

### Spec conformance

- Dotted override: met. `nest_expr` 16/32, `xnest_other` 14, `d_shadow_dotted` 16/32, `d_shadow_block` 200/400 re-run by me in TEAx from the spec's own reproducers (`evidence/audit/teax-sample.md`); the other numbers and controls are pinned in `tests/execution/test_dotted_override_teax.py`, which passes on HEAD and compares the full output set. `test_redefinition_forms.py` has no `xfail` and asserts the input is gone, `h.q` 8.0 and `run_x` 16. Two-writer cases exist and refuse with `elaboration_deep_override_writers_incomparable`.
- Count: met. `default_count_usage` 3 cells and 9.6, `default_count_spec` 3 cells, `c_dotted_count` 9.6, `dotted_count_through_named_member` 3 per pack and 6, re-run by me. `g2__usage_override_of_referenced_bound` stores count 3, indices 0-2, no `loss` block; its family is gone from `SPEC_FAMILIES`.
- Membership list: partly met. `list_only` refuses and the message names `part a : Server :> servers { ... }`; s7 gives 35; package-level, dotted, repeated, disagreeing, shorter and single-value cases exist and refuse. The criterion "a list that disagrees with them is refused" fails for a list naming another parent's members (B1).
- Calc inputs: met. `p_explicit_rename`, `positional_byname`, `p_inorder` give 7 (re-run). `positional_reversed` refuses with `SI_BINDING_AMBIGUOUS`, message names `Sub::a`, `in a = small;` and `in :>> b = small;` (amended criterion, pinned by `tests/conformance/test_calc_input_name_message.py`). The other variants each have a refusal case with the reason the plan notes give (`mixed` trips the repeated-formal reason, as recorded).
- Result expression: met. The new case and the five re-captured cases refuse with `elaboration_calc_usage_result_expression`; the control still generates.
- Nothing else changes: met. My HEAD corpus run gives the same per-root status and the same `diff -rq` list as the implementer's `evidence/corpus/final` (107 lines); every line is in `evidence/corpus-receipt.md`.
- dc3 unchanged: met. Regenerated on HEAD; `diff -rq` against dc3's committed baseline is empty.
- fusion-tea checked: met by the receipt (`evidence/fusion/receipt.md`); not re-run by me.
- Product limits in `docs/architecture/modeling-assumptions.md`: met; the five passages the spec names are rewritten.
- agentic-mbse guidance: met by follow-up (`follow-ups/agentic-mbse-guidance.md`, backlog `[SWN-CROSS-REPO-FOLLOW-UPS]`).
- Backlog rows: met; four resolved, `[SILENT-LOSSES-UNREPORTED]` narrowed, `[POSITIONAL-FORMAL-REDEFINITION]` premise corrected and closed, `[UNREAD-VALUES-CHECK]` filed.
- Tagged requirements: `[NEED]` no silent wrong number: met except B1. `[INHERITED]` ADR 0004 no arrival-order choice: met (dotted writers collected before applying; two writers refused). `[INFERRED]` refusal machinery: every new reason has a site row, case and stored answer, and the site-account tests pass in the lane. Non-goals respected: constraint inputs untouched (the port-name change falls back to the member name for constraints), no build-by-position, no block-form rewrite.

### Design conformance

Implementation follows the design, with the deviations the plan notes record (required `_ValueDeclaration` instead of optional parameters, the renamed deep pass, the membership check as the first step of `run()`, the result-expression refusal in a helper). The writer precedence has one owner, `writer_precedence` (`occurrence.py:792`), called by `_select_writer` (`elaborate.py:1172`), the deep pass (`elaborate.py:1522`) and the count reader (`occurrence.py:1071`); I found no second copy of the order. Invariant 5 is violated by B1. Invariant 1 holds by construction plus the run-time check, with the gap in A1. Design D5 said a model with a projection-time refusal "still stops at that raise first"; the plan's Phase 7 notes surface that it does not (elaboration diagnostics come first), which changes only the first reason on two already-refused fusion-tea folders.

### Code integrity

No god functions or parameter sprawl worth flagging; `_refused_calc_inputs` (`elaborate.py:2419`) is long but each of its three loops is one rule. One pre-existing broad except (`elaborate.py:260`) is not this item's. The two narrow catches this item adds are A2 and `elaborate.py:1002` (the membership check skips a dotted path the factory cannot build; the deep pass then raises on it, so that one is honest). Failure-honesty and drift points are A1-A3.

---

## Certification

Checked, on HEAD `7604c1c5`:

- Whole licensed default lane, once: 9 failed, 9503 passed, 11 skipped, 178 deselected; the 9 failures are exactly `evidence/baseline/failing.txt` and the skips are the baseline's 11 (`evidence/audit/lane.txt`).
- ruff (95 findings, identical to baseline) and mypy (clean) (`evidence/audit/runs.txt`).
- Whole corpus and dc3 regenerated (`evidence/audit/runs.txt`, `corpus-head-vs-base.txt`).
- The item's four TEAx test files: 39 passed.
- My own TEAx runs of the spec's reproducers, at least one per shape, plus ten probes (`evidence/audit/teax-sample.md`, `probes/`); fixture models diffed against their evidence sources, all identical.
- Every ticked spec criterion traced to an existing test, case, stored answer or receipt.

Not marked: per the caller's instructions this audit writes only `audit.md` and `evidence/audit/`, so it did not tick boxes in `plan.md` or `spec.md`, did not update `CURRENT_WORK.md`, and did not append the lens block to `product-lens.md` (it is in `evidence/audit/product-lens-block.md`). The spec's boxes were already ticked by the implementer; with B1 open, the membership criterion "a list that disagrees with them is refused" should not be read as met.

**Not checked:** fusion-tea was not re-run on HEAD (the receipt ran at `72042ecf`; `47fd0299` changes only the repeated-parameter message, which the fusion receipt does not show firing). The full real-TEAx lane (178 tests) was not re-run; only the item's four files were. Native SysIDE values were not re-run. The KerML text on implied positional redefinition and on outer-wins override precedence (design B2) was not read. Whether A1's skip can be reached by a valid model is not settled; I only failed to reach it. Calc usages redefining other calc usages with renamed inputs were not traced. The follow-up patch for fusion-tea and the agentic-mbse guidance text were not checked for correctness, only for existence.

---

## Re-audit (B1, A3) — 2026-10-28

**Verdict:** Needs Work. The fix for B1 refuses chains and qualified names, but a bare name can be an alias, and an alias can point at another part's member of the same slot. That model still builds the local members' number with exit 0 (new Blocker B2). A3 is addressed in name only (advisory A6). Commits checked: `bce0255c` (B1), `287e915d` (A3), at HEAD `287e915d`.

### B1: fixed as reported, one way around it left

- The check now accepts a referent only when it is written as a bare, one-segment name (`src/sysml_codegen/elaboration/elaborate.py:1047`). The original probe `(rack2.a, rack2.b)` and a qualified-name list `(rack2::a, rack2::b)` now refuse with `elaboration_membership_list_unread`. A new case `membership-list__names_other_parents_members` pins it, with its site, mutation and records updated.
- Cases that should still build do: s7 gives 35 in TEAx, the reordered list 35, package-level parts with the same names as the members 35 (inner names win), and a list written in the part def with two usages 35 and 65.
- A list in a nested part whose own type has no such members, so its bare names resolve outward to the enclosing rack's members, is refused.
- Evidence: `evidence/audit/reaudit-teax.md`, probes in `evidence/audit/reaudit-probes/`.

### Blockers

- **B2. A bare alias name still lets a list name another part's members.** With `alias ra for rack2::a; alias rb for rack2::b;` at package level, where rack2 redefines both members, `part rack1 : Rack { part :>> servers = (ra, rb); }` passes the check. `ra` is one bare segment, and its leaf resolves through the alias to `rack2::a`. That is rack2's own redefinition, which shares the slot of `Rack::a`. In TEAx rack1.total is 35.0, which is rack1's own members, with exit 0. By the list, rack1's servers are rack2's parts (60 + 50 = 110). Probe: `evidence/audit/reaudit-probes/b3_alias_to_other_parents_member/`. Cause: the check still compares slots, which every occurrence of `Rack` shares; the bare-name rule only blocks the ways of writing another occurrence's member that are visible in the text. What should change: compare the declaration each referent resolves to with the member declarations filed in that parent (or the occurrence it reaches), not the slot, so any route to another part's member is refused. An alias that resolves to the local member could keep building. Add b3 as a refusal case. Impact if left: the same silent wrong number as B1, through a rarer spelling. Like B1 the model contradicts itself, so it should be refused.

### Advisory

- **A6 (A3 follow-up). The attachment rule is still written twice; the new filter cannot disagree with the index because it repeats it.** `_attachment` (`elaborate.py:898`, `:908`) now filters the index's candidates through `owner_attaches` (`occurrence.py`). But the index methods it filters state the same condition: `occurrences_for_type` keeps occurrences whose type closure holds the definition, and `occurrences_for_declaration` keeps occurrences whose effective usage is the declaration or redefines it (`occurrence.py:552-576`). So the filter never removes anything today; the corpus is unchanged apart from the new case, which confirms that. If the two ever diverge, the filter would drop a scope without saying so, instead of refusing. To make it one rule, either have the index methods call `owner_attaches`, or turn the filter into an invariant check that raises when the index returns a scope the rule rejects. No number is at risk today.
- A1, A2, A4, A5 are unchanged and still open.

### Re-run on HEAD `287e915d`

- Whole licensed default lane: 9 failed, 9525 passed, 11 skipped, 178 deselected. The 9 failures are exactly `evidence/baseline/failing.txt`, and the skips are the baseline's 11 (`evidence/audit/relane.txt`).
- Whole corpus: compared with the first audit's run at `7604c1c5`, the one change is the new refused case (`evidence/audit/corpus-head2-vs-base.txt`, 108 lines against base).

**Not checked in the re-audit:** ruff, mypy, dc3, fusion-tea and the item's TEAx test files were not re-run. The two commits touch only `elaborate.py`, `occurrence.py`, one doc row and refusal bookkeeping, and the corpus shows no output change. Other ways a bare name can reach another occurrence's member were not tried beyond aliases: imports, and `alias` inside the part def.

---

## Re-audit (B2, A6) — 2026-10-28

**Verdict:** Certify. B2 is fixed, A6 is fixed, and I could not make the membership check accept another part's members or refuse a valid list of a part's own members. Commits checked: `eefcf6f0` (B2), `618e15ea` (A6), at HEAD `618e15ea`. Advisories A1, A2, A4 and A5 are still open; none blocks.

### B2: fixed

- The check now finds, for each listed name, the member occurrence filed under that slot in the collection's own parent. It accepts the name only if it resolves to that member's effective declaration, or to one that declaration redefines (`src/sysml_codegen/elaboration/elaborate.py:1033-1062`). The bare-name rule stays.
- The B2 probe (`alias ra for rack2::a` where rack2 redefines `a`) now refuses with `elaboration_membership_list_unread`. Three new refusal cases pin it: `membership-list__alias_to_other_parents_members`, `__alias_in_def_to_other_parents_members` and `__import_of_other_parents_members`. B1's chain and qualified-name probes still refuse.
- Valid lists still build, checked in TEAx. s7 gives 35, the reordered list 35, package parts with the members' names 35. A list in the def with rack2 redefining `b` gives 35 and 65; with rack2 redefining `a`, 35 and 25. A member redefined in a specializing def gives 60. A usage that redefines `a` and lists its own members gives 21. (`evidence/audit/reaudit2-teax.md`)
- One question was not settled. An alias for `rack2::a` where rack2 does *not* redefine `a` names the shared feature `Rack::a`, so the check would accept it as rack1's own `a`. Under KerML that is what a qualified name means, so it is not a wrong number. My probe for it (c1) refused earlier, for an unrelated reason: design D2 refuses a dotted override over the member's own `default` writer. So I did not see the list check's answer for that shape.

### A6: fixed

- `occurrences_for_type` and `occurrences_for_declaration` now call `owner_attaches` themselves through a new `OccurrenceIndex.writer_scope` (`occurrence.py:552-586`). The redundant filter in `_attachment` is gone. The rule is written once.
- A small leftover, not a finding: three functions still build the same `OccurrenceWriterScope` fields, `OccurrenceIndex.writer_scope`, `_CountReader.scope_of` and `_ExactElaborator._writer_scope`. They take their inputs from the same sources.
- The corpus shows no output change from it.

### Re-run on HEAD `618e15ea`

- Whole licensed default lane: 9 failed, 9591 passed, 11 skipped, 178 deselected. The failures are exactly `evidence/baseline/failing.txt`, and the skips are the baseline's 11 (`evidence/audit/relane2.txt`).
- Whole corpus: compared with the `287e915d` run, the only changes are the three new refused cases (`evidence/audit/corpus-head3-vs-base.txt`).

**Not checked in this re-audit:** ruff, mypy, dc3, fusion-tea and the item's TEAx test files were not re-run. These two commits change only `elaborate.py`, `occurrence.py` and refusal bookkeeping, and the corpus shows no output change beyond the new cases. I did not read the three new cases' models; I checked only that they exist and refuse. The c1 shape (an alias to a member the other part does not redefine) was not reached.
