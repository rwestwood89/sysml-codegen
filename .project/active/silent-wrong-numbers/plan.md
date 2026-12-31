# Implementation Plan: No silent wrong numbers from five model shapes

**Status:** In progress (Phases 0-7 done, 2026-10-28)
**Created:** 2026-10-28
**Last Updated:** 2026-10-28
**Branch / base:** `silent-wrong-numbers` at `d4da90f3`; `src/` and `tests/` are identical to main `cc6ac4d0`, which is the base every comparison below runs against.

## Source Documents

- **Spec:** [spec.md](spec.md). Success criteria are cited by their bold group name ("Dotted override", "Count", "Membership list", "Calc inputs", "Result expression", "Across all five").
- **Design:** [design.md](design.md). Decisions D1-D7, bets B1-B6 and invariants 1-8 live there; this plan links to them and does not restate them.
- **Design review:** [design-review.md](design-review.md), its Resolutions and the D3 re-review (R1-R3, applied in the design at `be9c1fdd`).
- **Evidence the fixtures are copied from:** `evidence/repro/` (the spec's reproducers), `evidence/spec-review-scratch/` (`c_dotted_count`, `d_shadow_*`, `p_*`), `evidence/design-probes/` (`dotted_two_writers_*`, `dotted_*_block_*`), `evidence/design-review-probes/` (`membership_package`, `membership_dotted`, `dotted_count_through_named_member`, `implied_flags` for `k5`).

## The Point

Five shapes of valid SysML build a package whose number differs from the model's, and `check` and `generate` both exit 0 with no warning. Examples: a dotted override `:>> inner.x = q * 2.0` builds the base default 1.0 instead of 16; a usage's `:>> cell_count = 3` builds 2 cells while the package itself shows `cell_count` as 3; a membership list `(a, b)` builds two default copies (20) instead of a and b (35); calc inputs written out of order give 7 where SysIDE binds them by position and gives -7; a calc usage's own result expression is ignored. The owner's priority is **[OWNER-VERBATIM]** "no silent wrong numbers", and he asked to "take on as much as you can".

The product promise this serves: the generator parses with SysIDE, walks the tree and rebuilds the math the model states, or refuses by name with the form that works (P-004, P-003, ADR 0004: "exactly one concrete occurrence, a modeled plural result, or a named refusal"; "Extraction never silently drops or downgrades parser evidence"). After this item, each of the five shapes either builds the model's number, checked in real TEAx, or refuses by name. Nothing else that builds today may change, and every difference in the corpus, dc3 and fusion-tea is listed with its reason. Each build-or-refuse choice is `[AGENT]` under the owner's delegation and can be reversed by him.

## Implementation Strategy

**The simple version.** First record what main does on every fixture, dc3 and fusion-tea (Phase 0). Then make the one shared change, the writer-precedence function, with no change in output (Phase 1). Then fix one shape per phase, each with its own fixtures, refusal cases and doc passages (Phases 2-7). The calc-input work is split in two so the refusal the owner is still deciding (Q1) sits alone in Phase 7. Phase 8 writes the receipts and the follow-ups.

| Phase | Kind | What it does | Design refs |
|---|---|---|---|
| 0 | evidence | Base outputs for the corpus, dc3 and fusion-tea; base test IDs | Validation Approach |
| 1 | pure move | Shared precedence function; `_select_writer` calls it; byte-identical | D3 (first half), handoff "de-risk first" |
| 2 | behaviour | Dotted expressions build; two override writers on one target refused | D1, D2, invariants 3, 4, 8 |
| 3 | behaviour | Counts read every writer through the shared function; run-time count check | D3 (rest), invariant 1 |
| 4 | behaviour | Membership lists refused unless they restate the subsetting (s7) | D4, invariant 5 |
| 5 | behaviour | Calc usage with its own result expression refused | D7, invariant 6 |
| 6 | behaviour | Calc ports named by the resolved formal; repeated formal and past-last input refused | D5 (naming, two refusals), D6, invariant 2 |
| 7 | behaviour, owner Q1 | Unprefixed input whose name differs from its formal refused | D5 (name rule) |
| 8 | evidence | Corpus receipt, dc3, fusion-tea, docs pointers, follow-ups, backlog rows | Integration Strategy |

**Why this order.**

- Phase 1 first because it is the riskiest shared change: three later phases call the function, and the design's first unverified claim is that today's `_select_writer` logic moves into it with no byte change (design Appendix A). If that fails, D3 needs rework before anything is built on it.
- Phase 2 before Phase 3 because the count check (Phase 3) compares a count's writer with the writer the deep pass put on the value node, and Phase 2 is where the deep pass starts collecting dotted writers per target and recording them.
- Phases 4 and 5 are independent refusals. They come after the risky work so a stall in Phases 1-3 does not hold them, but each could be done in any order.
- Phases 6 and 7 come last. Phase 7 is the only phase the owner may drop or change (Q1), so nothing after it depends on it, and Phase 8's fusion-tea run reads whichever of Phases 6 and 7 landed.
- Nine phases is more than the usual three to five. The spec covers five independent shapes; folding two shapes into one phase would make a failure in one block the other and make the corpus differences harder to attribute.

**Critical path.** 0 → 1 → 2 → 3. Phases 4, 5 and 6 need only Phase 0 and can run in any order after Phase 3. Phase 7 needs Phase 6. Phase 8 needs all others.

**First proof point.** Phase 1's whole-corpus run: every root's output tree and every refusal record is identical to Phase 0's with `_select_writer` calling the new function. If anything differs, stop and surface it (capture-fidelity law 4); D3 rests on it.

**The "outer block over inner dotted" scan** (design B3, Potential Risks) runs in Phase 2, by running D2's own check over the whole corpus, dc3 and the fusion-tea folders. That is exact where a standalone scan script would approximate the rule, and Phase 2 is the first point at which anything can newly refuse for this reason. Any hit stops the phase and goes to the owner with Q2.

**Overall validation approach.** Each phase writes its tests first, then the code, then runs the phase exit check below and its own checks. Numbers are checked in real TEAx against the spec's numbers, written into the test from the spec and the models, never read from a run.

---

## Commands used below

Run from `/home/reid/src/sysml-codegen`. `LIC` means `set -a; . /home/reid/src/agentic-mbse/.env; set +a;` first, in the same shell.

- **Default lane (licensed):** `LIC uv run --extra dev pytest tests/ -q -p no:cacheprovider -rfEs`. A run without `SYSIDE_LICENSE_KEY` skips the refusal-case and witness tests, so it does not count.
- **Lint and types:** `uv run --extra dev ruff check src/ tests/` and `uv run --extra dev mypy src/`.
- **Real TEAx, one test file:** `LIC PYTHONPATH=src:/home/reid/src/teax/packages/teax-simkit /home/reid/src/dc3/.venv/bin/python -m pytest tests/execution/<file> -m execution --noconftest -q` (the route named-subset-members used; `--noconftest` skips the provenance manifest).
- **Re-capture a stored answer:** `LIC uv run --extra dev python -m tests.helpers.refusal_cases.capture <case id> ...` (`tests/helpers/refusal_cases/capture.py`). The answer file must exist first with its hand-written `id`, `construct` and, for a refused case, `witnesses`; capture fills in `outcome`, `codes` and `reasons` and prints the change for review.
- **Refusal records:** `LIC uv run --all-extras python scripts/refusal_records.py compare` (and `record` once a phase's stated changes are reviewed).
- **Whole-corpus run:** `LIC PYTHONPATH=<src root>:. .venv/bin/python .project/active/named-subset-members/evidence/scripts/corpus_all.py <out dir>`, run from this checkout so both sides use this branch's fixture list. Base side: `<src root>` is `src/` of a detached worktree of `cc6ac4d0` in the implementing session's scratchpad (`git worktree add --detach <scratch>/main-cc6ac4d0 cc6ac4d0`; this does not switch the branch). Branch side: `<src root>` is `src`. Print `sysml_codegen.__file__` once on each side to confirm which tree ran. A refused root writes `REFUSED.txt` with codes and reasons, so a change of reason shows in `diff -rq`. Outputs go under `evidence/corpus/` (generated trees are not committed; the receipt is).
- **fusion-tea per folder:** adapt `evidence/design-review-probes/scripts/fusion_per_design.sh` into `evidence/fusion/run.sh` taking `<src root> <out dir> <folder>...`, running both `check` and `generate` (with `--output` under `evidence/fusion/<side>/<folder>/`) for each folder. Folders: the nine that check clean on main (`combinations`, `component_alternatives`, `costed_loop_brayton`, `generic_mfe`, `whole_plant_conversion`, `generic_ife`, `magnet_materials`, `stellarator_09+generic_mfe`, `hif_ife+generic_ife`) plus `aries_cs_transfer` and `aries_cs_integrated+aries_cs_transfer`, which refuse on main (check only, both sides).
- **dc3:** the named-subset-members method (`.project/active/named-subset-members/evidence/corpus-receipt.md` § dc3): `git -C /home/reid/src/dc3 archive <dc3 HEAD> models exploration/ac_dc_baseline/dc3_baseline` into the scratchpad, generate with `--package-name dc3_baseline` and the license from `/home/reid/src/dc3/.env`, `diff -rq` against the archived baseline.

Shell rules for every script: start with `set -euo pipefail`; never `rm -rf` a path built from a variable (refuse if an output folder exists, as `evidence/repro/scripts/drive.sh` does). Do not reuse `.project/active/named-subset-members/evidence/scripts/values.sh`: it runs `rm -rf $OUT/$n`.

## Phase exit check (applies to every phase)

- [ ] Default lane: the failing test IDs are a subset of Phase 0's, and no test that ran at Phase 0 now skips.
- [ ] `ruff check src/ tests/` clean; `mypy src/` error count no higher than Phase 0, none new in a touched file.
- [ ] Whole-corpus run on the branch, `diff -rq` against Phase 0's base run: every difference is one the phase names below, and new fixture roots appear only on the branch side.
- [ ] `scripts/refusal_records.py compare` differs only in entries the phase names; then `record` and commit the file.
- [ ] Site account: `tests/conformance/refusal_cases/test_site_account_completeness.py` and `test_site_account.py` pass. Site IDs carry a per-function, per-code ordinal (`…::SI_REDEFINITION_INVALID::1`), so a new raise placed above an existing one with the same code renumbers it. Place new sites after existing same-code sites, or re-key the renamed IDs in `site_account.csv`, `mutations.json` and every case's `witnesses` as a pure rename and say so in the commit.
- [ ] `src/`, `tests/` only change in the files the phase names. dc3, fusion-tea and agentic-mbse: `git -C <repo> status --porcelain` empty.
- [ ] One commit per phase, subject `silent-wrong-numbers: Phase <n> ...`; notes added under Implementation Notes below.

---

## Phase 0: Base outputs and test IDs

### Goal

Record what main does before any edit, so every later phase is compared against facts. The spec's "Across all five" criteria all compare main with the branch.

### Assumption Under Test

That two base runs of the corpus give identical trees (prior items found this true; re-confirm once), and that fusion-tea's per-folder `check` on main still matches `evidence/design-review-probes/fusion_per_design/summary.txt`.

### Test Stencil (Write This First)

```bash
set -euo pipefail
# two base runs into different folders must not differ
PYTHONPATH=$BASE/src:. .venv/bin/python .project/active/named-subset-members/evidence/scripts/corpus_all.py evidence/corpus/base-a
PYTHONPATH=$BASE/src:. .venv/bin/python .project/active/named-subset-members/evidence/scripts/corpus_all.py evidence/corpus/base-b
diff -rq evidence/corpus/base-a evidence/corpus/base-b   # expect no output
```

### Changes Required

- [x] Create the detached base worktree of `cc6ac4d0` in the scratchpad.
- [x] Default lane on the branch (equal to main in `src/` and `tests/`): save the failing IDs to `evidence/baseline/failing.txt`, the mypy count to `evidence/baseline/mypy.txt`.
- [x] Corpus base run twice (stencil above); keep `base-a` as the base.
- [x] dc3 base generate; record whether it matches the archived committed baseline (named-subset-members found dc3 `HEAD` had drifted from its own committed baseline; record the dc3 commit used).
- [x] fusion-tea base: write `evidence/fusion/run.sh` (see Commands) and run it with the base `src/` over all eleven folders into `evidence/fusion/base/`.
- [x] Write `evidence/baseline/README.md`: commits, commands, root counts (generated, refused), dc3 result, fusion-tea per-folder exits.

### Validation

**Automated:**
- [x] `diff -rq base-a base-b` is empty.
- [x] fusion-tea base exits equal `summary.txt` for the same folders.

**What We Know Works After This Phase:** a base to compare every later phase against, for the corpus, dc3 and fusion-tea.

---

## Phase 1: Shared writer-precedence function, no output change

### Goal

Introduce the pure precedence function of D3 in `occurrence.py` and make `_select_writer` (`elaborate.py:971-1011`) call it with no dotted writers. This is the design's "de-risk first" step (design.md Next-Stage Handoff).

### Assumption Under Test

That today's order (exact usage writer, then a usage writer the occurrence's usage redefines, then the most specific definition writer, `elaborate.py:971-1011`) and today's scope filter (`elaborate.py:953-967`, with `_scopes_for_owner` at `:858`) can move into one pure function that also serves the count reader, with no byte change. Two points to watch:

- The scope loop in `_build_value_nodes` (`elaborate.py:953-968`) enumerates scopes from the same `feature_scopes` map it filters with. The enumeration stays in the caller; only the per-scope filter moves. Some scopes are not occurrences (`_select_writer` handles `occurrence is None`, `elaborate.py:974-976`), so the function must take that case without occurrence facts.
- The count reader runs before the occurrence index exists, so the function takes the most-specific-definition lookup as an argument (`_most_specific_definition`, `occurrence.py:686-693`, which raises `InvalidRedefinitionFamilyError`; the count reader's relay of that at `occurrence.py:806-815` must keep its site, `…_modeled_integer_bound::coded-fixed::SI_REDEFINITION_INVALID::1`).

If the filter cannot move without a byte change, stop and surface it: D3's "the function applies the scope filter itself" (R2) would then need a second look.

### Test Stencil (Write This First)

```python
# tests/unit/test_writer_precedence.py (NEW): pure, no SysIDE; fake writers carry owner kind, owner id, value
def test_exact_usage_writer_beats_redefined_usage_and_definition():
    w = precedence(candidates=[def_writer("Pack"), usage_writer("pack"), usage_writer("pack_base")],
                   dotted=[], facts=occurrence_facts(usage="pack", redefines={"pack_base"}, closure={"Pack"}))
    assert w.winners == (usage_writer("pack"),) and w.conflict is None

def test_most_specific_definition_writer_wins(): ...
def test_writer_outside_scope_is_filtered(): ...       # usage writer of another usage; def writer outside the closure
def test_two_dotted_writers_conflict(): ...            # D2
def test_dotted_over_usage_level_redefinition_conflicts(): ...   # D2, design Implementation Notes "usage-level redefinition"
def test_dotted_beats_definition_and_root_writer(): ...
```

### Changes Required

See design.md#key-decisions (D3) for the function's inputs, order and conflict rule, and design.md#implementation-notes for the "usage-level redefinition" test.

- [x] `tests/unit/test_writer_precedence.py` (NEW): the stencil, plus a tie between two definition writers returning both (the caller raises).
- [x] `src/sysml_codegen/elaboration/occurrence.py`: the pure function and its small result type. Keep `occurrence.py`'s single `getattr(element, "owning_type", None)` and `getattr(element, "owner", None)` (counted by `tests/unit/test_elaboration_import_boundaries.py:227-229`); use `semantic_owner`.
- [x] `src/sysml_codegen/elaboration/elaborate.py:953-1011`: the per-scope filter and `_select_writer`'s order call the function with no dotted writers. `_require_one_writer` (`elaborate.py:1013-1024`) keeps its raise and reason. The calc-usage call (`elaborate.py:1308`) goes through the same path.
- [x] Nothing else: the count reader does not call the function yet (Phase 3).

### Validation

**Automated:**
- [x] New unit tests pass; phase exit check.
- [x] Whole-corpus `diff -rq` against Phase 0: empty.
- [x] `refusal_records.py compare`: no difference.
- [x] Site IDs unchanged (`git diff tests/expectations/refusal_cases/site_account.csv` shows at most line-number changes).

**What We Know Works After This Phase:** one owner for writer precedence, proven byte-identical on every root.

---

## Phase 2: Dotted override expressions build; one override writer per target

### Goal

A dotted override's expression builds through the same value-node builder as the block form, resolved from the dotted feature's owner (D1). A target reached by a dotted override with a second override writer is refused (D2). Spec: "Dotted override".

### Assumption Under Test

- D1: `_create_value_node` (`elaborate.py:1026`) can take a node identity and a resolution scope, and every writer-identity read a dotted writer reaches can be redirected (the list is design.md#implementation-notes, "Every writer-identity read"). Check also that projection takes no identity from `calc_def_qualified_name` or `output_metadata.qualified_name` (design asks the plan to check this): grep `elaboration/project.py` for both and record what reads them.
- B6 / invariant 8: nothing reads a target attribute node between value building and the deep pass.
- D2 newly refuses nothing in the corpus, dc3 or fusion-tea except shapes the design names. This phase's runs are the "outer block over inner dotted" scan.

### Test Stencil (Write This First)

```python
# tests/execution/test_dotted_override_teax.py (NEW), the shape of tests/execution/test_named_subset_members_teax.py:24-38
@pytest.mark.parametrize(("models", "expected"), [
    # h.q = 8.0; :>> inner.x = q * 2.0 -> 16; t.r = 2 * inner.x -> 32 (spec, "Dotted override")
    (FIXTURES / "dotted_override" / "nest_expr", {"<h.t.r channel>": 32.0}),
    # Inner has its own q = 100; the dotted RHS resolves from h, so still 16/32
    (FIXTURES / "dotted_override" / "d_shadow_dotted", {"<h.t.r channel>": 32.0}),
    # control: block form resolves from inside the nested part, 200/400
    (FIXTURES / "dotted_override" / "d_shadow_block", {"<h.t.r channel>": 400.0}),
])
def test_dotted_override_value(models, expected, tmp_path): assert _outputs(models, tmp_path) == expected
```

Channel names are read off the generated package's pipeline once and written in as literals with a provenance comment (`tests/conformance/README.md`, "transcribe a literal"); the values come from the spec.

### Changes Required

See design.md#key-decisions (D1, D2), design.md#architecture (data flow for a dotted expression), design.md#implementation-notes.

**Tests first:**
- [x] `tests/fixtures/dotted_override/<name>/model.sysml` (NEW), copied from `evidence/repro/dotted/` and `evidence/spec-review-scratch/`: `nest_expr`, `nest_neg`, `xnest_const`, `xnest_neg`, `xnest_other`, `d_shadow_dotted`, `d_shadow_block`, the controls `nest_lit`, `xnest_deep2`, `xnest_indef`, `nest_block`, `xnest_long`, and two new variants the spec requires: an expression in a specializing part def, and `:>> cells.capacity = q` through a multi-valued part. Add each folder to `tests/expectations/refusal_cases/fixture_classes.json` (container plus generating roots; `test_fixture_classes_live.py` confirms them).
- [x] `tests/execution/test_dotted_override_teax.py` (NEW): every value in spec "Dotted override" (16/32, -5/-10, 8/16, -5/-10, 7/14; controls 5/10, 16/32, 8/16; `d_shadow_block` 200/400), and for each non-shadowing case, that the dotted and block forms give the same value.
- [x] The two new variants: if either refuses, it becomes a refusal case instead (below) and the receipt says so. If either builds a number other than the model's, stop and surface it.
- [x] Refusal cases (NEW, `tests/fixtures/refusal_cases/<id>/model.sysml` plus `tests/expectations/refusal_cases/cases/<id>.json`): `deep-override__two_dotted_writers__def_and_usage` (`dotted_two_writers_def_usage`), `deep-override__two_dotted_writers__nested` (`dotted_two_writers_nested`), `deep-override__two_dotted_writers__reordered` (`dotted_two_writers_reordered`, the same refusal in the other document order), `deep-override__dotted_under_outer_block` (`dotted_inner_block_outer`), `deep-override__block_under_outer_dotted` (`dotted_outer_block_inner`, correct 4.0 today, newly refused by D2).
- [x] Invariant 8 test in `tests/conformance/test_redefinition_forms.py`: a dotted expression target that another attribute aliases (`attribute y = inner.x` in `h`) gives the alias the dotted value, not the default.
- [x] `tests/conformance/test_redefinition_forms.py:124-127`: remove the `xfail`. Under D1 the input `nest_expr__h__inner__x` disappears (it becomes a computed node), so the current assertion passes without checking anything; change it to assert that the input is absent and the input for `h.q` is 8.0. The 16/32 is asserted by the TEAx test above (see "Found while planning", item 1).

**Code:**
- [x] `src/sysml_codegen/elaboration/expression_evidence.py:285-329` (`_enumerate_sites`): also enumerate dotted redefinitions, through one shared predicate (no qualified name, has a value, owns a chained redefinition; the test at `elaborate.py:1210-1221`). Where the predicate lives is open in the design; `tests/unit/test_elaboration_import_boundaries.py` decides. It reads chains only through `relationship_has_path` / `exact_path_from_relationship` (`extraction/binding_source.py:210`, `:273`), already a reviewed row; any new direct read of `chaining_features` needs a `REVIEWED_ROWS` entry (`tests/conformance/test_expression_evidence_ownership.py:113`).
- [x] `src/sysml_codegen/elaboration/elaborate.py:1026` (`_create_value_node`): optional node identity and resolution scope; site lookup by raw element id; the identity reads at `:1029`, `:1054`, `:1067-1070`, `:1111-1113`, `:1118`, `:1195` take the passed identity or the base declaration's, as design.md#implementation-notes lists.
- [x] `elaborate.py:312-316`, `:366-370` (`_PendingExpression`, `_PendingAlias`): optional resolution scope; `_resolve_aliases` (`:2623`) and `_resolve_computed_expressions` (`:2699`) resolve in it, defaulting to the node's own scope.
- [x] `elaborate.py:1207-1266` (`_apply_deep_literal_redefinitions`): collect every dotted writer per target first, ask the Phase 1 function, refuse a conflict through `self._diagnose` with `SI_REDEFINITION_INVALID` and new reason `ELABORATION_DEEP_OVERRIDE_WRITERS_INCOMPARABLE`; keep the literal branch; add the expression branch. When replacing a node, remove it from `self._attrs` and `self._graph.attrs` and drop its `_PendingAlias`. Record the writer per value node in an elaborator-side map (Phase 3 reads it). Keep the computed-target refusal (`:1247`) for expressions too.
- [x] `src/sysml_codegen/elaboration/diagnostics.py:40`: the new `SiteReason` member.
- [x] Refusal bookkeeping: capture the five cases; add the site row to `site_account.csv` (role `public_capability`); add the site to `mutations.json` `generator` with the cases that flip when it is neutralized (`test_generator_mutations.py` checks the set).
- [x] `docs/architecture/modeling-assumptions.md:368-400`: the dotted passage now says dotted expressions build from the dotted feature's owner, and that two override writers on one target are refused, with the form that works.

### Validation

**Automated:**
- [x] TEAx: `tests/execution/test_dotted_override_teax.py` passes.
- [x] Licensed default lane, including `test_check_matches_stored_answers.py`, `test_witnesses.py`, `test_generator_mutations.py`.
- [x] Whole corpus against Phase 0: the only differences are the new fixture roots. B3 says the 25 corpus dotted overrides are literal and alone on their target, so none changes. Any root that now refuses with `elaboration_deep_override_writers_incomparable` is a scan hit: stop and surface it.
- [x] dc3 generate: identical to Phase 0.
- [x] fusion-tea `run.sh` on the branch: `grep` every output for the new reason; expect none.

**Manual:**
- [x] `evidence/design-review-probes/membership_dotted` (`:>> rack.servers = (a, b)`): run `check` and record what it does now that the deep pass reads expressions (expected: the existing part-target refusal, `deep-override__reference_part_target`). Phase 4 gives it its own refusal; it must not build.

**What We Know Works After This Phase:** dotted expressions give the model's number in TEAx, the shadowing case resolves from the right scope, document order no longer decides any dotted result, and D2 refuses nothing that exists in the corpus, dc3 or fusion-tea.

---

## Phase 3: Counts from a redefined Integer default

### Goal

The count reader takes every writer of the bound's slot, dotted writers included, and picks through the Phase 1 function, so a count and its attribute's value come from one writer. A run-time check after the deep pass refuses if they ever differ. Spec: "Count".

### Assumption Under Test

- D3: matching a dotted writer's factory path against the half-built occurrence dict by slot, accepting `member_of_slot` (R1), reaches the same occurrences as the deep pass, including named members (`dotted_count_through_named_member`).
- Widening the writer list beyond `AttributeUsage` (`occurrence.py:1212-1216`) changes no corpus count except `g2__usage_override_of_referenced_bound`.

### Test Stencil (Write This First)

```python
# tests/execution/test_default_count_teax.py (NEW)
@pytest.mark.parametrize(("models", "expected"), [
    # cell_count default 2, pack writes :>> cell_count = 3; each cell 3.2 -> 9.6 (spec "Count")
    (FIXTURES / "default_count" / "default_count_usage", {"<pack.total channel>": 9.6}),
    # car writes :>> pack.cell_count = 3 -> 9.6
    (FIXTURES / "default_count" / "c_dotted_count", {"<car.energy channel>": 9.6}),
    # :>> packs.cell_count = 3 beside part a : Pack :> packs -> 3 per pack, total 6
    (FIXTURES / "default_count" / "dotted_count_through_named_member", {"<total channel>": 6.0}),
])

# tests/unit/test_elaboration_occurrence.py (add): invariant 1 backstop
def test_count_check_refuses_when_recorded_writer_differs(monkeypatch):
    # perturb the writer the count reader records; elaboration must refuse SI_INTERNAL_DEFECT
    # with reason elaboration_count_writer_disagrees, and must not refuse when unperturbed
```

### Changes Required

See design.md#key-decisions (D3, both paragraphs and "Unchanged outcomes"), design.md#architecture (data flow for a count), design.md#implementation-notes ("The count's dotted writers").

**Tests first:**
- [x] `tests/fixtures/default_count/<name>/model.sysml` (NEW): `default_count_usage`, `default_count_spec`, `control_attribute_keyword` (from `evidence/repro/default_count/`), `c_dotted_count` (from `evidence/spec-review-scratch/`), `dotted_count_through_named_member` (from `evidence/design-review-probes/`), and `two_usages` (new: `pack_a : Pack { :>> cell_count = 3; }` and `pack_b : Pack;`, 3 and 2 cells). Classes in `fixture_classes.json`.
- [x] `tests/execution/test_default_count_teax.py` (NEW): every number in spec "Count" (cell counts through the occurrence's copies, totals 9.6, 9.6, 6).
- [x] Refusal case `count-writers__two_dotted_writers` (NEW): a count reached by two dotted writers (design Validation Approach), refused by the count reader.
- [x] Unit test for the count check (stencil). The check is an internal invariant, so its site-account row is `internal_invariant` and it takes no `mutations.json` entry; this unit test is its witness.
- [x] `g2__usage_override_of_referenced_bound`: change the stored answer's seam `count` to 3 and `indices` to `[0, 1, 2]`, delete its `loss` block, re-capture; drop `"g2-usage-override-of-referenced-bound"` from `SPEC_FAMILIES` (`tests/conformance/refusal_cases/test_silent_loss_seams.py:26`).

**Code:**
- [x] `src/sysml_codegen/elaboration/occurrence.py:1212-1216`: the writer list holds every qualified feature in the slot with a value, not only `AttributeUsage`.
- [x] `occurrence.py:753-835` (`_modeled_integer_bound`): call the Phase 1 function; add dotted writers found by the shared predicate, paths from `exact_path_from_relationship`, matched by slot or `member_of_slot` against the parent's ancestors; values by `_constant_integer_value` (`:838`). A conflict raises with `SI_REDEFINITION_INVALID` and new reason `OCCURRENCE_COUNT_WRITERS_INCOMPARABLE` (the design names the reason, not the code; this plan uses the code the value builder uses for incomparable writers). Keep the package branch (`:823-830`) and the outcome for a bound declared outside the collection's owner (`SI_MULTIPLICITY_UNRESOLVED`). Record the writer used per (parent occurrence, bound slot) in the index's build result, not in the graph.
- [x] `src/sysml_codegen/elaboration/elaborate.py:787-799` (`run`): new step after `_apply_deep_literal_redefinitions` comparing each recorded count writer with the Phase 2 value-node writer map; a difference is `_diagnose` with `SI_INTERNAL_DEFECT` and reason `ELABORATION_COUNT_WRITER_DISAGREES`; skip any (occurrence, slot) the deep pass already diagnosed (R3).
- [x] `diagnostics.py`: the two reasons. Site rows; `mutations.json` entry for the count-reader site.
- [x] `docs/architecture/modeling-assumptions.md:749-754`: a usage's or a dotted override of the count is read, keyword or not; drop the RG1-2 sentence.

### Validation

**Automated:**
- [x] TEAx: `tests/execution/test_default_count_teax.py` passes; Phase 2's TEAx test still passes.
- [x] Licensed default lane; `test_silent_loss_seams.py` passes with the family dropped.
- [x] Whole corpus against Phase 0: new fixture roots, plus `g2__usage_override_of_referenced_bound` (2 copies become 3). Any other root whose count or reason changes is listed in the Phase 3 notes with its reason before continuing; a changed reason on a refused root (a tie now raised by the count reader where it used to return `None`, `occurrence.py:832-833`) counts.
- [x] dc3 identical to Phase 0.

**What We Know Works After This Phase:** a count and its attribute's shown value cannot come from different writers without a refusal, and every count form in the spec builds the model's count in TEAx.

---

## Phase 4: Membership lists refused unless they restate the subsetting

### Goal

A written-out membership list is refused by name, on a declaration, a package-level part or a dotted override, unless the list on the collection's own declaration names exactly its subsetting members once each and they fill its count (s7, which keeps giving 35). Spec: "Membership list".

### Assumption Under Test

That the inventory already holds the list's referents for a part usage and for a dotted feature (design.md#implementation-notes, "Membership referents"), so the check needs no new expression walk.

### Test Stencil (Write This First)

```python
# tests/execution/test_named_subset_members_teax.py: add the s7 control
(FIXTURES / "membership_list" / "list_with_subsets", {"<rack.total channel>": 35.0}),

# refusal case answers, e.g. tests/expectations/refusal_cases/cases/membership-list__list_only__part_usage.json
{"generator": {"outcome": "refused", "codes": ["SI_MULTIPLICITY_UNSUPPORTED"],
               "reasons": ["elaboration_membership_list_unread"], "witnesses": ["<new site id>"]}}
```

### Changes Required

See design.md#key-decisions (D4).

- [x] `tests/fixtures/membership_list/list_with_subsets/model.sysml` (NEW, from `evidence/repro/membership/list_with_subsets`), classed generating; the TEAx row above.
- [x] Refusal cases (NEW): `membership-list__list_only__part_usage` (`evidence/repro/membership/list_only`), `__disagrees_with_subsets`, `__shorter_than_count`, `__repeated_referent` (`(a, a, b)`), `__single_value` (`part engine : Engine = e1`), `__package_level` (`design-review-probes/membership_package`), `__dotted` (`design-review-probes/membership_dotted`).
- [x] `src/sysml_codegen/elaboration/occurrence.py:568`: read-only package-root accessor on `OccurrenceIndex` beside `children_for_slot`.
- [x] `src/sysml_codegen/elaboration/elaborate.py:614`: new check right after `build_occurrence_index`, one `_diagnose` site for all three forms (design leaves one site or three to the plan; one site keeps one reason, one message and one mutation). Message names `part a : Server :> servers { ... }`. Referents come from the inventory (`site_for` + `require_exact`), compared by slot; an inherited list is found on the redefined declaration as `_owns_non_part_feature` does (`occurrence.py:1099-1104`). Any read of `referent` outside the inventory needs a `REVIEWED_ROWS` entry.
- [x] `diagnostics.py`: `ELABORATION_MEMBERSHIP_LIST_UNREAD`. Site row; `mutations.json` entry.
- [x] `docs/architecture/modeling-assumptions.md`: the new refusal and the form that works, beside the named-member rules.

### Validation

**Automated:**
- [x] TEAx: s7 gives 35.
- [x] Licensed default lane.
- [x] Whole corpus against Phase 0: Phase 3's differences plus the new roots only (B3: no corpus root has a part-usage value).
- [x] dc3 identical.

**What We Know Works After This Phase:** no membership list builds two default copies; s7 still builds.

---

## Phase 5: Calc usage with its own result expression refused

### Goal

A calc usage that owns a result expression is refused by name before its bound members are read (D7). Spec: "Result expression". This also closes RG1-3.

### Assumption Under Test

That SysIDE's `result_expression` with the usage as owner identifies the shape on the usage and on every declaration in its redefinition family, and the control `calc-usage-result__no_bare_result__other_expression_site` has none.

### Test Stencil (Write This First)

```json
// tests/expectations/refusal_cases/cases/calc-usage-result__own_result_expression.json (NEW case from evidence/repro/result_expression/result_expression)
{"generator": {"outcome": "refused", "codes": ["SI_EXPRESSION_SOURCE_UNSUPPORTED"],
               "reasons": ["elaboration_calc_usage_result_expression"], "witnesses": ["<new site id>"]}}
```

### Changes Required

See design.md#key-decisions (D7) and design.md#research-findings ("Result expression").

- [x] Refusal case `calc-usage-result__own_result_expression` (NEW).
- [x] The five existing cases (`calc-usage-result__bare_result__other_expression_site`, `conditional-expression__conditional_resolved_branches__other_expression_site`, `conditional-expression__conditional_unresolved_branch__other_expression_site`, `indexed-reference__indexed_reference__other_expression_site`, `invocation-callable__unsupported_callable__other_expression_site`): add `witnesses`, re-capture (generated → refused); delete the `loss` block from `calc-usage-result__bare_result__other_expression_site.json`; drop `"calc-usage-bare-result-drop"` from `SPEC_FAMILIES` (`test_silent_loss_seams.py:24`).
- [x] `src/sysml_codegen/elaboration/elaborate.py:1270` (`_build_calculation_nodes`): the refusal through `_diagnose`, before `_collect_bound_members`. The function already has `SI_REDEFINITION_INVALID::1`, `::2` and `SI_EDGE_DANGLING::1`; the new code `SI_EXPRESSION_SOURCE_UNSUPPORTED` is its first, so no renumbering. Message: put the expression in a calc def and type the usage by it.
- [x] `diagnostics.py`: `ELABORATION_CALC_USAGE_RESULT_EXPRESSION`. Site row; `mutations.json` entry with the six cases.
- [x] `docs/architecture/modeling-assumptions.md:242` and `:723`: the result expression is refused, with the form that works.

### Validation

**Automated:**
- [x] Licensed default lane; the control case unchanged.
- [x] Whole corpus against Phase 0: earlier differences plus the five result-expression cases (generated → refused, `elaboration_calc_usage_result_expression`).
- [x] dc3 identical.

**What We Know Works After This Phase:** the calc-usage route that loses `in v = x` through the `owned_members` view (B5) no longer builds.

---

## Phase 6: Calc ports named by the resolved formal; repeated and past-last inputs refused

### Goal

Each calc input port keeps its key (the member's identity) and takes its name from the formal SysIDE resolved, so `in y redefines b = small;` builds 7 instead of crashing (D5, invariant 2). Two inputs on one formal (`p_mixed2`) and an unprefixed input past the definition's last parameter (`k5`) are refused with `SI_BINDING_AMBIGUOUS` (D6). Spec: "Calc inputs", all but the name rule.

### Assumption Under Test

- B1: `is_implied` and the redefinition target separate unprefixed inputs from `:>>`/`redefines` ones, read before `declaration_id_for(member)` (`elaborate.py:1971`).
- Where member and formal names match, nothing changes byte for byte (invariant 7).

This phase on its own builds unprefixed renamed or reordered inputs by position (SysIDE's reading): `positional_reversed` gives -7 here. That is the state the branch is left in if the owner drops Phase 7. See "Found while planning", item 3.

### Test Stencil (Write This First)

```python
# tests/execution/test_calc_input_formal_teax.py (NEW)
@pytest.mark.parametrize(("models", "expected"), [
    # in y redefines b = small; in x redefines a = big; r = a - b, big 10, small 3 -> 7 (crashes at run today)
    (FIXTURES / "calc_input_formal" / "p_explicit_rename", {"<diff.r channel>": 7.0}),
    (FIXTURES / "calc_input_formal" / "positional_byname", {"<diff.r channel>": 7.0}),
    (FIXTURES / "calc_input_formal" / "p_inorder", {"<diff.r channel>": 7.0}),
])
```

Read `big` and `small` from the models when writing the literals; the spec gives the result 7.

### Changes Required

See design.md#key-decisions (D5, D6) and design.md#architecture ("Calc input flow").

- [x] `tests/fixtures/calc_input_formal/<name>/model.sysml` (NEW): `p_explicit_rename`, `p_inorder` (from `evidence/spec-review-scratch/`), `positional_byname` (from `evidence/repro/positional/`); classed generating; TEAx test above.
- [x] Refusal cases (NEW): `calc-input-formal__repeated_formal` (`p_mixed2`), `calc-input-formal__past_last_formal` (the `k5_spec3_third` usage from `evidence/design-review-probes/implied_flags/model.sysml:13`, alone in its own model).
- [x] `src/sysml_codegen/elaboration/elaborate.py:1961-2040` (`_collect_bound_members`): for a calc usage only (`consumer` is a `CalcNode`; constraint inputs are a spec non-goal), a pre-check over the `in` members before any identity read, refusing a formal reached twice and an unprefixed member with no redefinition, through `_diagnose`, reporting every such input in one run; skip refused members. The port name (`elaborate.py:1983-1984`) becomes the name of the calc-def input record `_calculation_input_attribute` (`:2113`) already matched by the effective formal. The port key stays `ConsumerPortId(consumer.node_id, member_id)`.
- [x] `diagnostics.py`: `SI_BINDING_AMBIGUOUS` in `ElaborationCode`; reasons `ELABORATION_CALC_INPUT_FORMAL_REPEATED`, `ELABORATION_CALC_INPUT_PAST_LAST_FORMAL`. Site rows; `mutations.json` entries. A new `ElaborationCode` member may need adding to code lists in tests (`tests/conformance/test_diagnostic_provenance_sites.py:45` lists codes); run the lane and add it where a test enumerates codes.
- [x] Messages per design.md#implementation-notes ("Message for an input past the last formal").
- [x] `docs/architecture/modeling-assumptions.md:758`: ports follow SysIDE's formal; the two refusals and their forms.

### Validation

**Automated:**
- [x] TEAx: the three cases give 7.
- [x] Licensed default lane.
- [x] Whole corpus against Phase 0: earlier differences and new roots only (B3: no out-of-order or renamed calc input in the corpus). A changed reason on a refusing root that used to stop at `SI_RENDERING_COLLISION` or `SI_ID_UNSTABLE` for one of these shapes is listed.
- [x] dc3 identical.
- [x] fusion-tea `run.sh` on the branch into `evidence/fusion/phase6/`: `diff -rq` the generated packages against `evidence/fusion/base/`. Every difference is a usage among the 13 in `evidence/design-probes/shape_scan/consumers.txt`; list each with the usage and whether its readings differ (`evidence/design-review-probes/fusion_readings/readings.txt`). This is the record of what "build by position" changes, for the owner's Q1.

**What We Know Works After This Phase:** the input schema and the calc body agree on names for every input form, so renamed inputs no longer crash at run.

---

## Phase 7: Refuse an unprefixed input whose name differs from its formal (owner Q1)

### Goal

An unprefixed calc input whose name differs from the formal SysIDE binds it to is refused with `SI_BINDING_AMBIGUOUS`, with a message stating both readings and the form for each. Spec: "Calc inputs", `positional_reversed` and the other variants. Planned with the refusal kept; this phase touches only its own lines, cases and doc sentence, so it can be dropped or changed alone.

### Assumption Under Test

That one rule (implied redefinition, name differs from the formal's) covers `positional_reversed`, `p_renamed`, `p_fewer_other` and `p_mixed`, and leaves `positional_byname` and `p_inorder` building.

### Test Stencil (Write This First)

```json
// tests/expectations/refusal_cases/cases/calc-input-formal__name_not_formal__reversed.json
{"generator": {"outcome": "refused", "codes": ["SI_BINDING_AMBIGUOUS"],
               "reasons": ["elaboration_calc_input_name_not_formal"], "witnesses": ["<new site id>"]}}
```

Plus a test in `tests/conformance/` that the reversed case's message names `Sub::a`, `-7` and `in :>> b = small;`.

### Changes Required

See design.md#key-decisions (D5, the name rule) and design.md#implementation-notes ("Messages").

- [x] Refusal cases (NEW): `calc-input-formal__name_not_formal__reversed` (`evidence/repro/positional/positional_reversed`), `__renamed` (`p_renamed`), `__fewer` (`p_fewer_other`), `__mixed` (`p_mixed`). If one of these trips a Phase 6 reason instead, keep that and record it.
- [x] `src/sysml_codegen/elaboration/elaborate.py`, the Phase 6 pre-check: one more condition, `_diagnose` with reason `ELABORATION_CALC_INPUT_NAME_NOT_FORMAL`, placed after the Phase 6 sites so their ordinals do not change.
- [x] `diagnostics.py`: the reason. Site row; `mutations.json` entry with the four cases.
- [x] `docs/architecture/modeling-assumptions.md:758`: the refusal and both forms.

### Validation

**Automated:**
- [x] Licensed default lane; Phase 6's TEAx test still passes (`positional_byname`, `p_inorder`, `p_explicit_rename` still 7).
- [x] Whole corpus against Phase 0: Phase 6's differences and the new cases only.
- [x] fusion-tea `run.sh` on the branch into `evidence/fusion/branch/`: the six folders `combinations`, `component_alternatives`, `costed_loop_brayton`, `whole_plant_conversion`, `generic_mfe`, `stellarator_09+generic_mfe` now refuse with `SI_BINDING_AMBIGUOUS` and list every renamed input in one run; `generic_ife`, `hif_ife+generic_ife`, `magnet_materials` are byte-identical to base. Any other result is surfaced.

**What We Know Works After This Phase:** no unprefixed input builds a number that depends on which reading the modeller meant.

---

## Phase 8: Receipts, follow-ups and backlog

### Goal

Write the evidence the spec's "Across all five" criteria ask for, and close or rewrite the backlog rows.

### Assumption Under Test

None new. This phase records; if a receipt shows an unexplained difference, it goes back to the phase that caused it.

### Test Stencil (Write This First)

```bash
set -euo pipefail
diff -rq evidence/corpus/base-a evidence/corpus/branch-final > evidence/corpus/diff.txt || true
# every line of diff.txt must be named in evidence/corpus-receipt.md with its phase and reason
```

### Changes Required

- [x] `evidence/corpus-receipt.md` (NEW): the final whole-corpus run against Phase 0, every root that differs or newly refuses, with its reason, including `dotted_outer_block_inner` (correct 4.0, newly refused) and the five result-expression cases; for any root newly refused for ambiguous calc inputs, whether it was building SysIDE's opposite number or crashing at run.
- [x] dc3 final run: byte-identical to Phase 0, or each difference explained, in the receipt.
- [x] `evidence/fusion/receipt.md` (NEW): per folder, base and branch exits, the usages that newly refuse (from Phase 7) and the usages whose numbers would change without Phase 7 (from Phase 6), with the 4 same-value `heat_exchangers::evaluate` swaps marked; the `aries_*` folders' `check` on both sides. Note whether any folder instantiates `mfe_power_core::Divertor` (`divheat`), which design Appendix A left open.
- [x] Full real-TEAx lane once, against the branch commit, with `.project/active/repeated-rollup-collision/evidence/execution-lane/lane.sh` (it archives a commit, so commit the execution tests first); record pass counts.
- [x] agentic-mbse guidance: file a cross-repo follow-up row in `.project/backlog/BACKLOG.md` naming each passage the spec lists (`project_templates/MODELING_GUIDE.md.template:109`, `:233`, `:235`; `skills/sysml-conventions/SKILL.md:302` and the count heading; `docs/patterns/semantic-operators.md`; a membership-list warning in `docs/patterns/`) and what each should now say. agentic-mbse is not edited from this branch.
- [x] fusion-tea: if Phase 7 stands, file the `:>>` fix (125 inputs) as a cross-repo follow-up, with the owner's Q1b answer on sequencing.
- [x] `.project/backlog/BACKLOG.md`: close `[DOTTED-OVERRIDE-EXPRESSION-DROPPED]` (`:107`), `[ATTRIBUTE-MULTIPLICITY-DEFAULT-COUNT]` (`:55`), `[MEMBERSHIP-LIST-IGNORED]` (`:103`), `[CALC-USAGE-BINDING-LOST-WITH-RESULT-EXPRESSION]` (`:31`); rewrite `[SILENT-LOSSES-UNREPORTED]` (`:111`) to the String half only; correct `[POSITIONAL-FORMAL-REDEFINITION]`'s premise (`:21`) and close it only if every positional variant's message names the cause, the formal and the form; file a row for the general unread-values check and one for SysIDE's `owned_members` view quirk.

### Validation

- [x] Every line of `evidence/corpus/diff.txt` is in the receipt.
- [ ] Every spec success criterion has a checked box with a pointer to its test, case or receipt line (add the pointers in Implementation Notes). Pointers are in for all; one criterion (the -7/7 message wording) is left unchecked (Phase 8 notes).
- [x] Suggest `/_my_audit`.

**What We Know Works After This Phase:** the spec's comparisons are written down and each difference has a reason.

---

## Environment Setup

See the repo's `CLAUDE.md` (Commands). The license is in `/home/reid/src/agentic-mbse/.env` (dc3 runs use `/home/reid/src/dc3/.env`). Real TEAx uses `/home/reid/src/dc3/.venv/bin/python` with `PYTHONPATH=src:/home/reid/src/teax/packages/teax-simkit`. dc3, fusion-tea and agentic-mbse are read only; their outputs go under this item's `evidence/`.

## Risk Management

See design.md#potential-risks.

- **Phase 1:** the scope filter may not move into the function without a byte change (non-occurrence scopes). Mitigation: the phase is a pure move checked on every root; on any difference, stop and surface it before building on D3.
- **Phase 2:** D2 may newly refuse a root that builds the right number by luck of order. Mitigation: the corpus, dc3 and fusion-tea runs in this phase are the scan; any hit goes to the owner with Q2 before continuing.
- **Phase 2:** a dotted writer reaches an identity read the design list missed, raising `SI_ID_UNSTABLE`-like errors on a dotted feature. Mitigation: the def-level and specializing-def fixtures exercise `_value_site`'s `:1195` path.
- **Phase 3:** widening the count's writer list changes counts in roots that are not `g2__*`. Mitigation: every corpus difference is listed before the phase closes; the run-time count check refuses any disagreement instead of building it.
- **Phase 6/7:** six fusion-tea folders stop generating. Mitigation: D5 reports every input in one run; the Phase 6 fusion run gives the owner the "build by position" alternative's exact cost.

## Found while planning

Surfaced, not changed. Each needs a reader's decision only where noted.

1. **The spec's dotted test criterion cannot be met as written in the default lane.** Spec "Dotted override" says `test_dotted_override_expression_reaches_package` (`tests/conformance/test_redefinition_forms.py:125`) "asserts the computed 16/32". That test runs in the default lane and reads only the generated inputs file (`_inputs(output)`, `:117`); the default lane does not run TEAx, and under D1 the value is a computed node with no input. The plan has that test assert the input is gone and `h.q` is 8.0, and pins 16/32 in `tests/execution/test_dotted_override_teax.py`. The design's spec correction 3 allows either; the spec text should say the TEAx fixture holds the number.
2. **The "outer block over inner dotted" scan is run by D2's own check in Phase 2**, over the corpus, dc3 and fusion-tea, instead of a separate scan before implementation. The design asks for the scan "before implementation ends"; this meets that, and is exact rather than an approximation. If the owner wants the scan before any code, it is a small adaptation of `evidence/design-review-probes/scripts/dotted_over_usage_writer.py`.
3. **Dropping Phase 7 is not neutral; it means "build by position".** D5's port naming (Phase 6) is needed for `p_explicit_rename` regardless of Q1. Without Phase 7, `positional_reversed` builds -7 (SysIDE's number) and fusion-tea's 9 usages whose readings differ change their numbers with exit 0. That is the owner's listed reversal ("build by position"), but the spec's Non-Goals currently exclude it, so dropping Phase 7 also means amending the spec and listing those 9 usages in the fusion-tea receipt as changed numbers. Phase 6's fusion run records exactly which.
4. **The count reader's refusal code is not named in the design** (only its reason, `OCCURRENCE_COUNT_WRITERS_INCOMPARABLE`). The plan uses `SI_REDEFINITION_INVALID`, the code the value builder and D2 use for incomparable writers.
5. **The count check's "mutation witness"** (design Implementation Notes) is not a `mutations.json` entry in this repo's practice: that file records public sites, and the count check's row is `internal_invariant`. The plan makes the witness a unit test that perturbs the recorded writer.
6. **`ELABORATION_MEMBERSHIP_LIST_UNREAD` gets one site for all three forms** (the design left it to the plan), so the three forms share one reason, one message and one mutation entry.

## Implementation Notes

### Phase 0 Completion
**Completed:** 2026-10-28. Everything is summarised in `evidence/baseline/README.md`.

**Actual Changes:**
- Base worktree: `git worktree add --detach /tmp/claude-1000/swn-base-cc6ac4d0 cc6ac4d0` (left in place; later phases use its `src/`).
- Default lane: 9 failed, 8880 passed, 11 skipped, 1 xfailed. The 9 failing IDs (`evidence/baseline/failing.txt`) are environmental: eight `test_check_ledger_4a.py` tests need commit `1672c57`, absent from this clone, and one `test_study_cli.py` case expects other argparse wording. Skips in `evidence/baseline/skipped.txt`.
- mypy: no issues (`evidence/baseline/mypy.txt`). ruff: 95 findings on main, all under `tests/` (`evidence/baseline/ruff.txt`).
- Corpus: `evidence/corpus/base-a` and `base-b`, 478 roots (197 generated, 281 refused, 0 crashed), `diff -rq` empty. `base-a` is the base. Trees not committed; per-root status lists are (`base-a.status.txt`, `base-b.status.txt`).
- Refusal records: `compare` gives 0 of 181 differing.
- dc3 at `8bfdc28`: base generate is `diff -rq` identical to its committed `exploration/ac_dc_baseline/dc3_baseline` (archive and output under `/tmp/claude-1000/swn-dc3-8bfdc28/`).
- fusion-tea at `f96ad312c`: `evidence/fusion/run.sh` written; base run in `evidence/fusion/base/` gives the nine clean folders check 0 and generate 0, and the two `aries_*` folders check 1 with `SI_RENDERING_COLLISION`, the same as `design-review-probes/fusion_per_design/summary.txt`.

**Issues:**
- ruff is not clean on main (95 findings in `tests/`). The exit check's "ruff clean" is read as "no finding beyond `evidence/baseline/ruff.txt`".
- dc3 and agentic-mbse `git status --porcelain` are not empty, only with untracked research notes this work did not create. The exit check's "empty" is read as "no change beyond those".

**Deviations:**
- The base worktree is at `/tmp/claude-1000/swn-base-cc6ac4d0` (the coordinator's path), not in the session scratchpad.
- `run.sh` runs `generate` only when `check` exits 0, which gives the "check only" behaviour for the two `aries_*` folders without a separate flag. It names `+` folders with `_and_`, avoiding the link-path encoding failure the review's first `+` runs hit.

### Phase 1 Completion
**Completed:** 2026-10-28.

**Actual Changes:**
- `src/sysml_codegen/elaboration/occurrence.py`: new pure `writer_precedence(writers, dotted, scope)` with its types `SlotWriter` (element, owner kind, owner id, is-root), `OccurrenceWriterScope` (effective usage, type closure, a `usage_redefines` predicate, the most-specific-definition lookup), `PackageWriterScope`, and the result `WriterPrecedence` (`winners`, `conflict`). It applies the scope filter itself (`_writer_reaches`) and then today's order (`_ranked_winners`); a dotted writer wins, except that two dotted writers, or one over a winner that is a usage-level redefinition (owned by a part usage and not the slot's root), is a conflict. No SysIDE reads; `owning_type`/`owner` getattr counts unchanged.
- `src/sysml_codegen/elaboration/elaborate.py`: `_build_value_nodes` passes every writer of the slot (root, or has a value) instead of the scope-filtered list; the scope enumeration from `feature_scopes` stays in the caller. `_select_writer` builds `SlotWriter`s (`_slot_writer`, owner kind classified in `_attachment`'s order) and the scope facts (`_writer_scope`), calls `writer_precedence` with no dotted writers, returns the base when nothing reaches the scope, and otherwise `_require_one_writer` on the winners (raise and reason unchanged). The calc-usage call passes all `alternatives` and keeps `applicable` for its later use (registering the node for each in-scope declaration).
- `tests/unit/test_writer_precedence.py` (NEW, 11 tests, no license): the stencil, a redefined-usage case, the definition tie, the lookup's raise, the package scope, and the "attribute declared in the usage is its own root" case.

**Exit check:**
- Licensed default lane: 9 failed, 8891 passed, 11 skipped (base 8880 passed plus the 11 new). Failing IDs and skips identical to `evidence/baseline/failing.txt` and `skipped.txt`.
- ruff: findings identical to `evidence/baseline/ruff.txt` (none in `src/` or the new test). mypy: no issues.
- Whole corpus (`evidence/corpus/phase1`, run with `src` confirmed from `phase1.status.txt`'s first line): `diff -rq` against `base-a` empty (`evidence/corpus/phase1-vs-base.txt`, 0 bytes).
- `refusal_records.py compare`: 0 of 181 differ, so `record` would rewrite the same file; not re-run.
- Site account: `test_site_account_completeness.py` and `test_site_account.py` pass (159 tests); `site_account.csv` untouched. No new raise or `_diagnose` site, so no site ID changed.
- dc3 (`/tmp/claude-1000/swn-dc3-8bfdc28/phase1`): `diff -rq` identical to the base output and to dc3's committed baseline.
- fusion-tea (`evidence/fusion/phase1/`): same exits as base for all eleven folders; the nine generated packages `diff -rq` identical; each `check.txt` identical once the output folder name in its paths is normalised.
- `src/`, `tests/` changed only in the three files above.

**Issues:**
- The `line` column of `site_account.csv` is informational (the test compares site IDs only) and was already stale before this phase in other files (for example `orchestration/elaborated_pipeline.py`). Refreshing it would have touched 135 rows across unrelated files, so it was left as is.

**Deviations:**
- The scope filter for a usage-owned writer is "owner is the occurrence's usage, or that usage redefines it". `occurrences_for_declaration` also checks the slot, but a usage the occurrence's usage redefines always shares its slot (`FeatureSlotIndex._root_of` refuses unrelated roots), so the check is not repeated; the byte-identical corpus confirms it.
- The dotted rule is in the function now (the plan's stencil tests it), but no caller passes dotted writers until Phase 2.

### Phase 2 Completion
**Completed:** 2026-10-28.

**Actual Changes:**
- `src/sysml_codegen/extraction/binding_source.py`: `is_dotted_value_redefinition(feature)`, the one predicate for a dotted override with a value (no qualified name, a value expression, an owned redefinition whose endpoint has a path). It reads chains only through `relationship_has_path`, so no new `REVIEWED_ROWS` entry. It lives in `binding_source.py` because the inventory and the elaborator (and Phase 3's occurrence reader) can all import it there.
- `src/sysml_codegen/elaboration/expression_evidence.py` (`_enumerate_sites`): dotted overrides are sites too, keyed by SysIDE's element id.
- `src/sysml_codegen/elaboration/elaborate.py`:
  - `_PendingExpression` and `_PendingAlias` carry a required `resolution_scope`; every existing creation passes the node's own scope, so the resolvers' behaviour is unchanged for them. `_resolve_aliases` and `_resolve_computed_expressions` resolve in it.
  - `_create_value_node(scope, slot, base, writer, declaration, *, resolution_scope)`: the new `_ValueDeclaration` carries the node's identity, its owner and output qualified names and its value site. `_build_value_nodes` fills it from the writer exactly as before; the site lookup uses SysIDE's raw element id (equal to the declaration id for every existing caller). It records the writer of every value node in `_value_writers`, keyed by (scope, slot), for Phase 3.
  - The deep pass is renamed `_apply_dotted_redefinitions` (it is no longer literal-only). It first collects every dotted writer per target node, then `_apply_dotted_writers` asks `writer_precedence` (the value node's writer plus the dotted writers) and refuses a conflict through `_diagnose` with `SI_REDEFINITION_INVALID` / `elaboration_deep_override_writers_incomparable`. A literal is written onto the node as before. Any other value removes the node (and its pending alias) and calls `_create_value_node` with the target's identity, `OCCURRENCE_OVERRIDE`, the dotted feature's owner scope for resolution, and the owner qualified name the block form would give (`<dotted owner>::<chain parts>`, for example `nest_expr::h::inner`). The computed-target refusal applies to expressions too.
  - Projection check (design asked for it): `calc_def_qualified_name` becomes the computed module's type and class name, and modules of one type are grouped as copies of one class (`elaboration/project.py:879-882`, `_retype_split_shapes`); a formula type shared by different expressions raises. So the dotted node takes the block form's owner name, not the dotted owner's (`h`, shared by every dotted override in `h`) or the base's (`Inner`, shared with every other `Inner`). `output_metadata.qualified_name` is not read by projection's outputs (`_outputs`, `:850-865`).
- `src/sysml_codegen/elaboration/diagnostics.py`: `ELABORATION_DEEP_OVERRIDE_WRITERS_INCOMPARABLE`.
- Tests: `tests/fixtures/dotted_override/` (14 models: the 12 from the plan plus `specializing_def_expr` and `multi_valued`), classed in `fixture_classes.json`; `tests/execution/test_dotted_override_teax.py` (16 TEAx tests: every spec number, and dotted equals block for `nest_expr`/`nest_block` and `xnest_const`/`xnest_long`); five refusal cases `deep-override__two_dotted_writers__{def_and_usage,nested,reordered}`, `deep-override__dotted_under_outer_block`, `deep-override__block_under_outer_dotted`; `tests/conformance/test_redefinition_forms.py` without the `xfail` (asserts the default input is gone, `h.q` is 8.0 and the generated `run_x` returns 16) plus the invariant 8 test (an alias `y = inner.x` reads the computed dotted value).
- Bookkeeping: site row and `mutations.json` entry for `_apply_dotted_writers::coded::SI_REDEFINITION_INVALID::1` (five cases); `refusal_records.json` re-recorded (only the five new case entries added).
- Docs: `docs/architecture/modeling-assumptions.md` (the dotted passage, the new refusal with the form that works, and shape (c) of the supplied-values list); `docs/architecture/reference/18-literal-value-propagation.md` (the renamed pass).

**Exit check:**
- TEAx: `test_dotted_override_teax.py` 16 passed. Values: `nest_expr` 16/32, `nest_neg` -5/-10, `xnest_const` 8/16, `xnest_neg` -5/-10, `xnest_other` r 14 (x is an alias of `src.k`, so it has no output of its own), controls `nest_lit` 10, `xnest_deep2` 10, `xnest_indef` 10, `nest_block` 16/32, `xnest_long` 8/16, `d_shadow_dotted` 16/32, `d_shadow_block` 200/400, `specializing_def_expr` 16/32, `multi_valued` 12 (three cells at 4). Neither new variant refuses.
- Licensed default lane: 9 failed (the Phase 0 IDs), 9037 passed, 11 skipped; the old `xfail` is gone; the 16 TEAx tests are deselected in this lane.
- ruff: identical to the baseline. mypy: no issues.
- Whole corpus (`evidence/corpus/phase2`, `phase2-vs-base.txt`): the only differences are 19 new roots, the 14 `dotted_override/*` (generated) and the 5 new cases (refused). No existing root changed or newly refused, so the "outer block over inner dotted" scan has no hit in the corpus.
- `refusal_records.py compare`: 5 of 181 differ, all new case entries; then `record`.
- Site account tests pass; `site_account.csv` gains one row (495 sites) and the four `_apply_deep_literal_redefinitions` IDs are renamed to `_apply_dotted_redefinitions` (pure rename, in `site_account.csv`, `mutations.json` and the two `deep-override__*` cases' `witnesses`).
- dc3: byte-identical to Phase 0.
- fusion-tea (`evidence/fusion/phase2/`): exits unchanged, all nine generated packages identical, no output names the new reason, so no scan hit in fusion-tea either. `generic_ife` and `generic_mfe` `check.txt` differed only because that run passed an absolute output path, which makes extraction warnings print full paths; rerun with a relative path (`phase2-rel/`) both are identical to base.
- Manual: `membership_dotted` (`:>> rack.servers = (a, b)` in `hall`) now refuses at `check` with `OVERRIDE_TARGET_MISSING` / `elaboration_deep_override_target_missing` (the reference-part-target refusal); on main it built 20.

**Issues:**
- The first lane run had 61 new failures, all bookkeeping: `test_refusal_before_first_write.py` needs every case in `refusal_records.json` (fixed by `record`), and `test_diagnostic_provenance_sites.py` requires a `reference=` on every `_diagnose` (added: the target's declaration name).
- The conflict message first named writers by absolute file path; it now names each by qualified name, or "the dotted override in <owner> at line N".

**Deviations:**
- `_create_value_node` takes a required `_ValueDeclaration` and `resolution_scope` instead of optional identity and scope parameters, so no caller relies on a default.
- The deep pass was renamed (site IDs re-keyed as a pure rename, above).
- The D2 check passes the value node's recorded writer as the one non-dotted writer instead of re-reading the slot; the winner is the same by construction.

### Phase 3 notes (2026-10-28)

**Completed:** the count reader picks its writer through the Phase 1 function, with every qualified feature in the bound's slot (root, or with a value) and the dotted writers it matches by lineage; a run-time check after the deep pass compares each count's writer with its bound attribute's value-node writer.

**What changed:**
- `occurrence.py`: `slot_writer` moved here from `elaborate.py` (shared by both). New `_CountReader` (the build-time context: writers by slot, dotted count writers, the occurrences built so far, and the writers used), `_DottedCountWriter` and `_dotted_count_writers`. `_modeled_integer_bound` asks `writer_precedence` in the parent occurrence's scope (a part usage or part definition owner with a parent), or the package scope (package owner, no parent); any other owner still reads no writer. The relay raise stays site `::1`; the conflict raise is site `::2` (`OCCURRENCE_COUNT_WRITERS_INCOMPARABLE`), located at the first override. `OccurrenceIndex.count_writers()` returns the writer each count used, by (scope, bound slot).
- Dotted matching: a dotted writer's part segments (from `exact_path_from_relationship`, consecutive repeated slots collapsed as the deep pass's owner address does) match the parent and its ancestors by step slot or `member_of_slot`; the occurrence before the first segment must be one the writer's owner attaches to, or, for a package-owned writer, the first segment must be a root of that package. A path the factory cannot build is skipped here and left to the deep pass, which refuses it as before, so no refusal moves earlier.
- `elaborate.py`: `_check_count_writers` runs after `_apply_dotted_redefinitions`; it skips a count whose writer the deep pass refused (tracked in `_refused_dotted` at the two target-missing sites and the D2 conflict) and a scope with no value node for the slot.
- `diagnostics.py`: `OCCURRENCE_COUNT_WRITERS_INCOMPARABLE`, `ELABORATION_COUNT_WRITER_DISAGREES`. `site_account.csv`: two rows (497 sites), the check's row `internal_invariant`. `mutations.json`: the count-reader conflict site with `count-writers__two_dotted_writers`.
- Docs: `modeling-assumptions.md` count passage rewritten (usage, definition and dotted overrides are read, keyword or not; named members reached; two override writers refused; outer-part bound still unresolved); the RG1-2 sentence is gone.

**Roots that changed (whole corpus, `evidence/corpus/phase3-vs-base.txt`):**
- `refusal_cases__g2__usage_override_of_referenced_bound`: now 3 `racks` (was 2), as predicted. Its stored answer has count 3, indices `[0, 1, 2]` and no `loss` block; the family is dropped from `SPEC_FAMILIES`.
- New roots only otherwise: the 6 `default_count/*` (generated), `refusal_cases__count-writers__two_dotted_writers` (refused, the new reason), and the 19 Phase 2 roots. No other root's count, outcome or reason changed; the `part-multiplicity__unresolved_bound__*` cases are unchanged.
- Note: `default_count_spec` (keyword-less `:>> cell_count = 3` in a specializing definition) built 2 cells at Phase 0 (`evidence/repro/default_count/default_count_spec/values.txt`) and now builds 3, as the spec criterion asks; `spec.md:31` said this form already built 3, which was true only with the `attribute` keyword. No corpus root has the keyword-less definition form.

**Exit checks:**
- TEAx: `test_default_count_teax.py` 6 passed (usage 3 cells and 9.6; definition 3 cells; keyword 3 cells and 9.6; two usages 9.6 and 6.4; dotted 9.6; through a named member 3.0 per pack, total 6.0); `test_dotted_override_teax.py` still 16 passed.
- Licensed default lane: 9 failed (the Phase 0 IDs) after one test fix (below), 9077 passed, 11 skipped. ruff: identical to the baseline (95, all in `tests/`). mypy: no issues.
- `refusal_records.py compare`: 1 of 186 differ, the new case; then `record` (187).
- dc3: byte-identical to Phase 0. fusion-tea (`evidence/fusion/phase3/`): exits, generated packages and `check.txt` all identical to base.
- Count check unit test (`tests/unit/test_elaboration_occurrence.py::test_count_check_refuses_when_recorded_writer_differs`): unperturbed builds and records `Packs::pack::cell_count`; with the recorded writer replaced by `Packs::Pack::cell_count` it refuses with `SI_INTERNAL_DEFECT` / `elaboration_count_writer_disagrees` only.

**Issues:**
- `tests/conformance/test_occurrence_multiplicity_authority.py::test_multiple_exact_writers_in_one_owner_domain_refuse` duplicated a writer by patching the `AttributeUsage` enumeration, which the count reader no longer reads; it now patches the `Feature` enumeration. Same assertion, same outcome (two exact writers, count unresolved).
- The count conflict was first located at the bound (`cells : Cell[cell_count]`), outside the case's construct lines; it is now located at the first override, as the deep pass's conflict is.

**Deviations:**
- The count reader's writer list includes the slot's root declaration even without a value, as `_build_value_nodes` does, so the two pick from the same set.

### Phase 4 notes (2026-10-28)

**Completed:** a membership list is refused by name unless it restates the subsetting (s7). One `_diagnose` site, `_refuse_membership_list` (`elaborate.py`), for the three forms, with `SI_MULTIPLICITY_UNSUPPORTED` / `elaboration_membership_list_unread`; the message names the list, the collection and the form to write (`part a : Server :> servers { ... }`).

**What changed:**
- `elaborate.py`: `_check_membership_lists` is the first step of `run()`, so it runs on the finished occurrence index and before any value node or the deep pass. For each occurrence's child declaration, and each package-level part, in a slot that some part usage gives a value: the list is the declaration's own value or the nearest one it redefines (`valued_declaration`, `occurrence.py`, the walk `_owns_non_part_feature` uses). Its referents come from the inventory (`site_for` + `require_exact`), each leaf compared by slot with the named members filed under the collection's slot in that parent (`children_for_slot`, or the new `OccurrenceIndex.roots_for_slot` for a package). Accepted only with no repeated referent, the referent slots equal to the members' slots, and no unnamed copy. One refusal per list-bearing declaration.
- A dotted override whose path ends at a part usage is refused through the same site and message, and the deep pass skips it (`_membership_dotted`), so `membership_dotted` now gives one diagnostic, the membership refusal, instead of `OVERRIDE_TARGET_MISSING`. That follows the spec ("refused the same way") and design D4 ("the check runs before the deep pass, so D1 never sees it"); the existing `deep-override__reference_part_target` case (an attribute leaf through a `ref part`) is a different shape and is unchanged.
- `diagnostics.py`: `ELABORATION_MEMBERSHIP_LIST_UNREAD`. `site_account.csv`: one row (498 sites). `mutations.json`: the site with the seven cases. `modeling-assumptions.md`: a row in the named-member product-limits table.
- No new read of `referent` or `chaining_features` outside the inventory and the path factory, so no `REVIEWED_ROWS` entry.

**Roots that changed (`evidence/corpus/phase4-vs-base.txt`):** only new roots beside Phase 3's: `membership_list__list_with_subsets` (generated) and the seven `membership-list__*` cases (refused): `list_only__part_usage` (`evidence/repro/membership/list_only`), `disagrees_with_subsets`, `shorter_than_count`, `repeated_referent`, `single_value` (`part :>> engine = e1;`), `package_level` (`design-review-probes/membership_package`) and `dotted` (`design-review-probes/membership_dotted`). No existing root changed.

**Exit checks:** s7 gives 35 in TEAx (`test_named_subset_members_teax.py`, 14 passed). Licensed lane: 9 failed (the Phase 0 IDs), 9240 passed, 11 skipped. ruff: identical to the baseline. mypy: clean. `refusal_records.py compare`: 7 of 187 differ, the new cases; then `record` (194). dc3: byte-identical. fusion-tea: exits, generated packages and `check.txt` identical; no output names a new reason.

**Issues:** `test_elaboration_import_boundaries.py` bans `next(...)` in the elaborator (first-match selection); the message's type name is now taken from a list.

**Deviations:** the `single_value` case carries a calc so the model has something to generate; without one it refused for having nothing to generate.

### Phase 5 notes (2026-10-28)

**Completed:** a calc usage that owns its own result expression is refused with `SI_EXPRESSION_SOURCE_UNSUPPORTED` / `elaboration_calc_usage_result_expression`, before its bound members are read. RG1-3 is answered.

**What changed:**
- `elaborate.py`: `_build_calculation_nodes` calls `_refuse_own_result_expression` after the calc node and its output producers are recorded and before `_collect_bound_members`. It checks every declaration of the usage's redefinition family that reaches the scope (`applicable`) for a SysIDE `result_expression` whose `owner` is that declaration, diagnoses once per declaration, and skips the bound and unbound member collection for that node. The message names the usage and its definition and says to put the expression in a calc def and type the usage by it.
- `diagnostics.py`: `ELABORATION_CALC_USAGE_RESULT_EXPRESSION`. `site_account.csv`: one row (499 sites). `mutations.json`: the site with the six cases. `modeling-assumptions.md`: the conditional passage (`:242`) and the result-expression section (`:712`, which the spec cited as `:723`) now state the refusal and the form that works.
- Stored answers: the five `…__other_expression_site` cases now record `refused` with the new code, reason and witness; their seams are gone with the build, and `calc-usage-result__bare_result__other_expression_site` loses its `loss` block. `calc-usage-bare-result-drop` is dropped from `SPEC_FAMILIES`. New case `calc-usage-result__own_result_expression` (from `evidence/repro/result_expression/result_expression`).

**Roots that changed (`evidence/corpus/phase5-vs-base.txt`):** the five result-expression cases, generated to refused with `elaboration_calc_usage_result_expression`, as predicted; the new case (refused). The control `calc-usage-result__no_bare_result__other_expression_site` still generates, byte-identical. No other root changed.

**Exit checks:** licensed lane: 9 failed (the Phase 0 IDs), 9324 passed, 11 skipped. ruff: identical to the baseline. mypy: clean. `refusal_records.py compare`: 6 of 194 differ, the six cases (the five had no record while they generated); then `record` (200). dc3: byte-identical. fusion-tea: exits, generated packages and `check.txt` identical; no output names a new reason.

**Deviations:** the refusal sits in a helper, `_refuse_own_result_expression`, called from `_build_calculation_nodes`, so its site ID names the helper; the plan placed it in `_build_calculation_nodes` itself. Nothing else in that function is renumbered either way.

### Phase 6 notes (2026-10-28)

**Completed:** calc input ports take the formal's name; two inputs on one formal and an unprefixed input past the last parameter are refused with the new code `SI_BINDING_AMBIGUOUS`. On its own this phase builds unprefixed inputs by position, SysIDE's reading: `positional_reversed` gives -7, `p_renamed` 7, `p_fewer_other` 2 (checked in TEAx, not pinned by a test).

**What changed:**
- `elaborate.py`, `_collect_bound_members`: for a calc usage, `_refused_calc_inputs` runs first over the `in` members, reading only each member's redefinitions (no identity read). An input with no redefinition is refused (`ELABORATION_CALC_INPUT_PAST_LAST_FORMAL`, site `::1`; the message names the definition's parameter count and `in :>> <parameter> = ...;`); a formal slot reached by two or more inputs is refused once, naming the inputs (`ELABORATION_CALC_INPUT_FORMAL_REPEATED`, site `::2`). Every such input is reported in one run and the refused members are skipped. The port key is unchanged; its name is the calc-def input record's name (`_calculation_input_attribute`), falling back to the member's name for constraint ports.
- `diagnostics.py`: `ElaborationCode.SI_BINDING_AMBIGUOUS` and the two reasons. No test enumerates codes in a way that needed it added. `site_account.csv`: two rows (501 sites). `mutations.json`: the two sites. `modeling-assumptions.md` (§ Formal redefinition order): ports follow SysIDE's formal; the two refusals and the form that works.
- Fixtures `tests/fixtures/calc_input_formal/{p_explicit_rename,p_inorder,positional_byname}` and `tests/execution/test_calc_input_formal_teax.py` (7, 7, 7). Cases `calc-input-formal__repeated_formal` (`p_mixed2`) and `calc-input-formal__past_last_formal`.

**Roots that changed (`evidence/corpus/phase6-vs-base.txt`):**
- New roots: the three fixtures (generated) and the two cases (refused).
- `refusal_cases__calc-usage-binding__undeclared_input` (`calc c : Twice { in x = a; in z = a; }`): changed reason. It stopped at `SI_EDGE_DANGLING` / `elaboration_bound_input_formal_missing` (no effective formal); `in z` is the past-last shape, so it now refuses with `SI_BINDING_AMBIGUOUS` / `elaboration_calc_input_past_last_formal`. Still refused; re-captured. The old site (`_effective_formal_for_member::coded::SI_EDGE_DANGLING::1`) is still reached by a constraint usage, so a new case `constraint-binding__undeclared_input` keeps it witnessed (`mutations.json` and its account row point to it).
- No other root changed.

**fusion-tea with Phase 6 alone (`evidence/fusion/phase6/`, wiring in `evidence/fusion/phase6-wiring.txt`):** exits unchanged (9 generate, the two aries folders still stop at `SI_RENDERING_COLLISION`). Five generated packages differ: `combinations`, `component_alternatives`, `costed_loop_brayton`, `whole_plant_conversion`, `stellarator_09+generic_mfe`. The usages whose numbers change are the three whose inputs now take a different source:
- `combinations_plasma_chain::plasma_chain::heat_exchangers::evaluate` (in `combinations`): `pbli_available_in` and `divertor_available_in` swap sources (pbli and divertor coolant delivered heat). Readings differ=2.
- `mfe_power_core::Divertor::divheat`, built as `stellarator_09::stellaris::divertor::divheat` (in `stellarator_09+generic_mfe`): 12 inputs take other sources. Readings differ=12.
- `mfe_plant::'MFE Power Plant'::supplementary`, built as `stellarator_09::stellaris::supplementary` (in `stellarator_09+generic_mfe`): 6 inputs take other sources. Readings differ=6.
- The other differences are input names only: the `heat_exchangers::evaluate` usages in `combinations_loop_brayton`, `component_alternatives`, `costed_loop_brayton` and `whole_plant_conversion` (readings same=2) swap two names fed from one source each, so their numbers do not change.
- Not built in any folder, so unaffected here: the aries usages (their folders refuse earlier) and `generic_mfe` alone, which instantiates no MFE plant (its package holds constraints only, byte-identical).
- No number was computed in TEAx for these: the changed modules call handwritten stubs. "Change their numbers" means their inputs are wired to different sources.

**Exit checks:** TEAx: `test_calc_input_formal_teax.py` 3 passed; Phases 2-4 TEAx tests still pass (39 in all). Licensed lane: 9 failed (the Phase 0 IDs), 9407 passed, 11 skipped. ruff: identical to the baseline. mypy: clean. `refusal_records.py compare`: 4 of 200 differ (the two new cases, the re-captured case, the constraint case); then `record` (203). dc3: byte-identical.

**Deviations:**
- `calc-input-formal__past_last_formal` is not `k5_spec3_third` alone: `Sub3 :> Sub` inherits its only result, which the extractor does not see, so that model refuses for having no output. The case is `calc diff : Sub { in a = big; in b = small; in c = 1.0; }`, the same shape (SysIDE gives `c` no redefinition).
- `p_mixed` (`in :>> b = small; in a = big;`) is refused by this phase as a repeated formal: SysIDE binds the unprefixed `a` to `Sub::b` by position, the formal `:>> b` already takes.

### Phase 7 notes (2026-10-28)

**Completed:** an input written without `:>>` whose name differs from the parameter SysIDE binds it to is refused with `SI_BINDING_AMBIGUOUS` / `elaboration_calc_input_name_not_formal`. This commit touches only the name rule, its cases, its message test and its doc sentence, so it can be reverted alone, leaving Phase 6's build-by-position.

**What changed:**
- `elaborate.py`, `_refused_calc_inputs`: one more loop after the Phase 6 checks (site `::3`, so `::1` and `::2` keep their ordinals), over inputs Phase 6 did not refuse, firing on an implied redefinition whose target's name differs from the member's. The message names the parameter SysIDE binds and gives the form for each reading: `in <formal> = <value>;` to bind by position, and `in :>> <name> = <value>;` when the name is a parameter, otherwise that the definition has no such parameter. `<value>` is the input's single written reference from the inventory (`_written_input_value`), else `...`.
- `diagnostics.py`: the reason. `site_account.csv`: one row (502 sites). `mutations.json`: the site with three cases. `modeling-assumptions.md` (§ Formal redefinition order): the refusal and both forms. `tests/conformance/test_calc_input_name_message.py`: the reversed case reports both inputs in one run, and its message names `PositionalReversed::Sub::a`, `in a = small;` and `in :>> b = small;`.
- Cases: `calc-input-formal__name_not_formal__reversed` and `__renamed` (two diagnostics each), `__fewer`. `__mixed` trips the Phase 6 reason (repeated formal: SysIDE binds the unprefixed `a` to `Sub::b`, which `:>> b` already takes); kept so, and its site is Phase 6's `::2`.

**Roots that changed (`evidence/corpus/phase7-vs-base.txt`):** Phase 6's differences plus the four new cases. No other root changed. Phase 6's TEAx test still gives 7, 7, 7.

**fusion-tea (`evidence/fusion/phase7/`):**
- Newly refused (were generating at base): `combinations` (both `heat_exchangers::evaluate` usages, plasma_chain and loop_brayton, `pbli_available_in` and `divertor_available_in`), `component_alternatives`, `costed_loop_brayton`, `whole_plant_conversion` (each its `heat_exchangers::evaluate`, the same two inputs), and `stellarator_09+generic_mfe` (`stellaris::divertor::divheat`, 12 inputs, and `stellaris::supplementary`, 6 inputs). Every renamed input is listed in one run.
- Byte-identical to base: `generic_ife`, `hif_ife+generic_ife`, `magnet_materials`.
- **Differs from the plan:** `generic_mfe` alone still generates, byte-identical to base. The plan listed it among the six to refuse, but on its own it instantiates no MFE plant (its package holds constraints only), so no calc usage is built and no input is checked. The usages it holds refuse where `stellarator_09` instantiates them.
- **Differs from the design:** the two aries folders (`aries_cs_transfer`, `aries_cs_integrated+aries_cs_transfer`) were already refused at base by the projection-time `SI_RENDERING_COLLISION`, and now refuse first with `SI_BINDING_AMBIGUOUS` (the four `aries_constituent_inventory` usages, and in the integrated folder also `aries_integrated_plant::heat_exchangers::evaluate` and `::plant_ledger::evaluate`). Design D5 said such a model "still stops at that raise first"; it does not, because elaboration diagnostics are reported before projection runs. Both folders refused before and still refuse; only the first reported cause changes. Surfaced, not worked around.

**Exit checks:** licensed lane: 9 failed (the Phase 0 IDs), 9501 passed, 11 skipped. ruff: identical to the baseline. mypy: clean. `refusal_records.py compare`: 4 of 203 differ, the new cases; then `record` (207). dc3: byte-identical.

**Deviations:** the message cannot state the number each reading gives (the plan's stencil asked for `-7`): the generator does not evaluate the model. It names the parameter SysIDE binds and the form for each reading instead. The fusion run went to `evidence/fusion/phase7/`, not `evidence/fusion/branch/`, to match the other phases.

---

### Phase 8 notes (2026-10-28)

**Completed:** the receipts, the cross-repo follow-ups and the backlog rows. No `src/` or `tests/` change.

**What was written:**
- `evidence/corpus-receipt.md` and `evidence/corpus/diff.txt`: final whole-corpus run (`evidence/corpus/final`, at `72042ecf`) against Phase 0's base. Seven roots on main change, each named with its phase and reason (g2; the five result-expression cases; `undeclared_input`'s first reason); 45 new roots (24 generate, 21 refuse). `final` is identical to the Phase 7 run. The same file holds dc3 (byte-identical) and the real-TEAx lane.
- For the newly refused ambiguous-input cases, main was run on each case model (`/tmp/claude-1000/swn-main-ambig/`): `reversed` built 7 (SysIDE -7, the opposite number), `renamed` built and crashes at run, and the other four were already refused on main.
- `evidence/fusion/receipt.md`: per-folder exits on both sides, the seven newly refused usages (Phase 7), the Phase 6-alone number changes with the four same-source `heat_exchangers::evaluate` usages marked, the `aries_*` first reasons on both sides, the `generic_mfe` note (accepted by the coordinator), and `divheat`: yes, `stellarator_09+generic_mfe` builds it.
- Real-TEAx lane: branch `72042ecf` 178 passed; base `cc6ac4d0` 152 passed. The 26 extra are this item's TEAx tests; no base test ID is missing (six named-subset IDs carry a shifted parameter index). Manifests in `evidence/execution-lane/`.
- `follow-ups/agentic-mbse-guidance.md`: every agentic-mbse passage that teaches the old behaviour, quoted, with its replacement. It covers the spec's list and four more passages that repeat the same statements (`docs/patterns/adr002-calculations.md:165`, `mbse-concepts.md:205-215`, `plant-idiom.md:335`, and `semantic-hazards.md` "The two execution routes disagree").
- `follow-ups/fusion-tea-byname-inputs.{md,patch,txt}`: the `:>>` fix for the 125 inputs, built from the Phase 7 refusal locations. Checked on an archived copy of fusion-tea: with the patch, both main and the branch give every folder main's exit and every package main's bytes; `git apply --check` accepts it against fusion-tea `f96ad312c`.
- `.project/backlog/BACKLOG.md`: four rows resolved (`[DOTTED-OVERRIDE-EXPRESSION-DROPPED]`, `[ATTRIBUTE-MULTIPLICITY-DEFAULT-COUNT]`, `[MEMBERSHIP-LIST-IGNORED]`, `[CALC-USAGE-BINDING-LOST-WITH-RESULT-EXPRESSION]`); `[SILENT-LOSSES-UNREPORTED]` narrowed to String values; `[POSITIONAL-FORMAL-REDEFINITION]`'s premise corrected and the row narrowed, not closed (below); new rows `[UNREAD-VALUES-CHECK]`, `[SYSIDE-RESULT-EXPRESSION-MEMBER-VIEW]` and `[SWN-CROSS-REPO-FOLLOW-UPS]` (pointing at the follow-up files).
- `evidence/phase8-probes/skipped_default/`: the positional row's original shape (an unprefixed input skipping an earlier defaulted parameter). Main refused it with `SI_RENDERING_COLLISION`; the branch refuses it with the name rule, naming `Sub::pi` and both forms.

**Why `[POSITIONAL-FORMAL-REDEFINITION]` stays open.** Its close condition is that every positional variant's message names the cause, the parameter and the form that works. The name-rule and past-last messages do. The repeated-parameter message (`p_mixed`, `p_mixed2`) names the cause, the parameter bound twice and both inputs, but gives only `in :>> <parameter> = ...;` and does not name the parameter left unbound. The row now asks for that one message.

**Spec success criteria, with pointers.** Each checked box in `spec.md` points here.
- Dotted, numbers and controls: `tests/execution/test_dotted_override_teax.py` (16; `nest_lit`, `xnest_deep2`, `xnest_indef` pin `r` only, 10, because `x` is a literal input or an alias with no output of its own, and `xnest_other` pins `r` 14 for the same reason). Dotted equals block: the `nest_expr`/`nest_block` and `xnest_const`/`xnest_long` pairs in the same file. Shadowing: `d_shadow_dotted` 16/32 and `d_shadow_block` 200/400. Further variants: `specializing_def_expr` 16/32, `multi_valued` 12. `test_redefinition_forms.py` without `xfail`: Phase 2 notes. Two writers: cases `deep-override__two_dotted_writers__*`, `deep-override__dotted_under_outer_block`, `deep-override__block_under_outer_dotted` (= `dotted_outer_block_inner`, receipt § New roots).
- Count: `tests/execution/test_default_count_teax.py` (usage 3 and 9.6; spec 3; keyword 3 and 9.6; two usages 9.6 and 6.4; dotted 9.6; through a named member 3 per pack, total 6). g2: receipt § Roots on main, Phase 3 notes (stored answer re-captured, `loss` removed, family dropped from `SPEC_FAMILIES`).
- Membership: cases `membership-list__list_only__part_usage`, `__package_level`, `__dotted`, `__repeated_referent`, `__disagrees_with_subsets` (and `__shorter_than_count`, `__single_value`); s7: `membership_list/list_with_subsets` 35 in `tests/execution/test_named_subset_members_teax.py`.
- Calc inputs: `p_explicit_rename`, `positional_byname`, `p_inorder` 7 each in `tests/execution/test_calc_input_formal_teax.py`. Reversed: case `calc-input-formal__name_not_formal__reversed`, `tests/conformance/test_calc_input_name_message.py`. Other variants: cases `calc-input-formal__name_not_formal__{renamed, fewer, mixed}`, `calc-input-formal__repeated_formal`, `calc-input-formal__past_last_formal`.
- Result expression: case `calc-usage-result__own_result_expression`; the five re-captured cases and the control, receipt § Roots on main.
- Across all five: corpus `evidence/corpus-receipt.md`; dc3 the same file § dc3; fusion-tea `evidence/fusion/receipt.md`; product limits `docs/architecture/modeling-assumptions.md` (Phase 2-7 notes name each passage); agentic-mbse `follow-ups/agentic-mbse-guidance.md` and backlog `[SWN-CROSS-REPO-FOLLOW-UPS]`; backlog rows above.

**Left unchecked in the spec, for the audit or the owner:**
- "positional_reversed … The message states both readings and the form for each: … (-7) … gives 7." The message states both readings and both forms but not the numbers: the generator does not evaluate the model (Phase 7 deviation).

**Not done (by instruction):** pinning the by-position TEAx numbers, which applies only if Phase 7 is reverted. agentic-mbse, dc3 and fusion-tea were not edited.

**Deviations:**
- `lane.sh` starts with `rm -rf "$L"` on a variable path, which this item's shell rules forbid. The lane was run from a copy (`/tmp/claude-1000/swn-lane-tools/lane.sh`) that refuses an existing folder instead; nothing else differs.
- The plan put the cross-repo follow-ups in `BACKLOG.md` rows; per the coordinator they are files in `follow-ups/`, with one backlog row pointing at them.
- The final corpus folder is `final`, not `branch-final`.

---

### Follow-on after Phase 8 (2026-10-28)

At the coordinator's request, the repeated-parameter refusal (`elaboration_calc_input_formal_repeated`, `_refused_calc_inputs` in `elaborate.py`) now names each parameter no input binds and the form for it, `in :>> <name> = <value>;`, taking the value from an input of that name when there is one. `p_mixed` gives "No input binds PM::Sub::a … `in :>> a = big;`"; `p_mixed2` gives "No input binds PM2::Sub::b … `in :>> b = ...;`". Test `tests/conformance/test_calc_input_name_message.py::test_repeated_formal_names_the_unbound_parameter`. The stored answers hold no message text, so re-capture left them unchanged. The spec's "each other positional variant" criterion is now checked, `[POSITIONAL-FORMAL-REDEFINITION]` is closed, and `modeling-assumptions.md` § Formal redefinition order says the message names the unbound parameter. The -7/7 criterion is left to the coordinator, who will amend it.


### Audit fixes (2026-10-28, `audit.md` at `13453479`)

**B1 (blocker): a membership list naming another part's members.** `_check_membership_list` (`elaborate.py`) compared only each referent's leaf slot, so `part rack1 : Rack { part :>> servers = (rack2.a, rack2.b); }` was accepted and built rack1's own members (35). A referent now counts only when it is written as a bare name, which SysIDE resolves in the list's own scope, so it names a member in the collection's parent; a chain or qualified name is refused with the existing `SI_MULTIPLICITY_UNSUPPORTED` / `elaboration_membership_list_unread`. The message now shows the list as written (`(rack2.a, rack2.b)`) and says the accepted list uses bare names. New case `membership-list__names_other_parents_members` (the audit's `a10` probe), added to the site's account row and `mutations.json`. Refusal records: the 7 existing membership cases' messages change (the wording) and the new case is added (208). `modeling-assumptions.md` membership row updated. Corpus: the only difference from the Phase 8 run is the new root (`evidence/corpus/b1-vs-base.txt`); s7 still builds.

**A3: one owner-attachment rule.** `_writer_reaches` (writer precedence: does this writer's owner reach this scope?) and `_attachment` (`elaborate.py`: which scopes does this owner reach?) ask the same relation in opposite directions. The rule is now one function, `owner_attaches` (`occurrence.py`). `_writer_reaches` calls it, and `_attachment` keeps only those candidate occurrences from the index (`occurrences_for_type`, `occurrences_for_declaration`) that the rule accepts, so the two cannot disagree about a scope. The index still supplies the candidates. If it ever missed an occurrence the rule would accept, that would not be caught here. No byte change: the whole corpus is identical to the B1 run (`evidence/corpus/a3-vs-base.txt`), dc3 is identical, and every fusion-tea `check` and package matches the Phase 8 run.

**Advisory, left as they are (per the coordinator):**
- A1: the count check skips a count whose bound attribute has no value node (`_check_count_writers`, `elaborate.py`); no model found that reaches it.
- A2: the count reader skips a dotted path the factory cannot build on `KeyError` (`occurrence.py`), relying on the deep pass to refuse it.
- A4: a dotted alias in a part def is tagged `part_def` where the block form gives `part_usage`; provenance tag only (`OutputAlias.shape`), no number moves.
- A5: the membership refusal has one site for its three forms, so a mutation cannot tell them apart (plan decision, Found while planning item 6).

### Re-audit fixes (2026-10-28, `audit.md` "Re-audit (B1, A3)" at `29465e9b`)

**B2 (blocker): a bare name that resolves to another part's member.** The B1 rule (bare names only) still compared slots, so a bare name that resolves elsewhere passed: `alias ra for rack2::a;` with `part rack1 : Rack { part :>> servers = (ra, rb); }` built rack1's own 35 where the list means rack2's 110. `_check_membership_list` now also requires the declaration each listed name resolves to be the effective declaration of the member occurrence in that same parent, or one it redefines. Anything else is refused with the existing code and message.
- The bare-name rule stays. A chain (`rack2.a`) resolves to the shared `Rack::a`, which every rack's member redefines or is, so the declaration test alone would accept it again. Dropping the rule would not make the code smaller.
- Probes, all checked 0 at `287e915d` and refused now. Each is a case: `membership-list__alias_to_other_parents_members` (the re-audit's b3, package-level alias), `__alias_in_def_to_other_parents_members` (alias declared in the part def), `__import_of_other_parents_members` (`private import rack2::*;` in rack1: SysIDE resolves the bare `a` to `rack2::a`).
- Controls that still build: aliases of the part's own members declared in the def (`alias ra for a;`), and a list on the collection's own declaration in the def, with a usage that redefines both members (`part servers : Server[2] = (a, b);`). Both check 0.
- Refusal records gain the three cases (211). `modeling-assumptions.md` membership row updated. Corpus: the only difference from the A3 run is the three new roots (`evidence/corpus/b2-vs-base.txt`); dc3 and fusion-tea unchanged.

**A6: the attachment rule written once.** The A3 filter in `_attachment` never removed anything, because `occurrences_for_type` and `occurrences_for_declaration` (`occurrence.py`) tested the same condition themselves. Those two index methods now call `owner_attaches` through a new `OccurrenceIndex.writer_scope`, and the filter in `_attachment` is gone. `occurrences_for_declaration` keeps its containment-slot test: that test picks the candidate occurrences, and the rule decides among them. No byte change: the whole corpus is identical to the B2 run, dc3 is identical, and fusion-tea matches the Phase 8 run.

---

**Status**: Phases 0-8 done (2026-10-28); next `/_my_audit`
