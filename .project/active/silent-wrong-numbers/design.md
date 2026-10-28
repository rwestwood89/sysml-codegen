# Design: No silent wrong numbers from five model shapes

**Status:** Draft
**Owner:** Reid Westwood
**Created:** 2026-10-28
**Branch / commit at start:** `silent-wrong-numbers` at `0714e028` (`src/` and `tests/` identical to main `cc6ac4d0`)

## Overview

Five valid SysML shapes build a package whose number differs from the model's, with exit 0 and no warning. This design gives each shape the smallest change that either builds the model's number or refuses by name, inside the existing elaboration code, and closes two more dotted-override variants found while designing.

## Related Artifacts

- Spec (the contract): `.project/active/silent-wrong-numbers/spec.md`
- Spec review and its `[AGENT]` resolutions: `.project/active/silent-wrong-numbers/spec-review.md`
- Reproduction: `evidence/repro/report.md`; review probes: `evidence/spec-review-scratch/`
- Design probes (new, this stage): `evidence/design-probes/` (scripts in `scripts/`, corpus and consumer scans in `shape_scan/`)
- Decisions cited: ADR 0004 (`.project/adr/0004-derive-occurrences-from-exact-evidence-or-refuse.md`), ADR 0012 (exclusive parser reads, reaffirmed by ADR 0019), P-003 and P-004 (`.project/product/`)
- No epic; no product design.

## The Point

A model that builds must give the number the model means under KerML and SysML v2 as SysIDE parses it, or the generator must refuse it by name with the form that works. It must never emit a different number with exit 0 and no warning. **[OWNER-VERBATIM]** "no silent wrong numbers"; the owner asked to "take on as much as you can" (brief, 2026-10-27). This is the product's identity: parse with SysIDE, walk the tree, reconstruct the math, or refuse (P-004 `[OWNER]`; P-003 `[OWNER]`; ADR 0004 `[OWNER]`: "Extraction never silently drops or downgrades parser evidence"). Each build-or-refuse choice below is `[AGENT]` under the owner's delegation and can be reversed by the owner.

## Research Findings

**What each shape skips, at the code** (all confirmed by reading; numbers in `evidence/repro/report.md`):

- **Dotted override.** The expression inventory only enumerates features with a qualified name (`src/sysml_codegen/elaboration/expression_evidence.py:295`), and a dotted redefinition has none, so its expression has no site. The deep pass that does read dotted redefinitions skips every non-literal (`elaborate.py:1214`) and writes literals straight into the target node (`elaborate.py:1265`).
- **Default count.** `_modeled_integer_bound` (`occurrence.py:753`) reads writers only from `attributes_by_slot`, which holds `AttributeUsage` elements only (`occurrence.py:1213-1216`). When the bound is written in a part def it keeps only part-def writers (`occurrence.py:785-822`), and when written in a usage only writers owned by that exact usage (`occurrence.py:777-784`). The value builder, by contrast, takes every qualified feature in the slot (`elaborate.py:903-918`) and prefers usage writers (`_select_writer`, `elaborate.py:971-1011`), so the package already shows `pack.cell_count` as 3 while building 2 cells.
- **Membership list.** A part usage's value (`part :>> servers = (a, b)`) is an inventory site today (it has a qualified name and a value), but no consumer reads it: the value builder walks attributes only (`elaborate.py:910-918`), and occurrences come only from multiplicity and subsetting (`occurrence.py:1293-1303`).
- **Calc inputs.** A calc consumer's port is keyed by the member and named by the member (`elaborate.py:1979-1984`), while the metadata on the same port already comes from the formal SysIDE resolved (`_calculation_input_attribute(consumer, effective_formal_id)`, `elaborate.py:1987`). The generated input schema takes its field names from the port names (`generation/modules.py:444-451`), and the calc body reads the formal's name, hence the run crash for renamed inputs.
- **Result expression.** SysIDE 0.8.4 lists an element's result expression twice in `owned_members` and drops its input parameters from that view, for any element that owns a result expression (probe `evidence/design-probes/owned_members_views/views.txt`; `inputs` still lists them). `_collect_bound_members` iterates `owned_members` (`elaborate.py:1968`), so `in v = x` is never seen. The usage's own expression is not an inventory site and nothing reads it.

**Facts the probes settled** (scripts under `evidence/design-probes/scripts/`):

- SysIDE marks the redefinition of an unprefixed calc input `is_implied = True`, and of `:>>` or `redefines` inputs `False`, on all eight positional probes (`calc_inputs.py`). Its target is the formal SysIDE resolved, so the trigger can read the parser instead of counting positions.
- A dotted value's references are exact uses, and the shadowing case resolves `q` to `Host::q` (`shape_scan/dotted_uses.txt`). The scope question is settled by the parser's referent, not by where the generator looks.
- The existing dotted literal pass depends on document order. With a def-level and a usage-level dotted override on one target, or two nested ones, reordering the file flips the result: 6.0 and 4.0 become 5.0 and 3.0 (`dotted_two_writers_*`). A dotted override in a part def under an outer block override builds 3.0 where the outer block says 4.0 (`dotted_inner_block_outer`). Neither is in the spec.
- The inline asserted constraint with its own bound input is refused (`owned_members_assert/check.txt`), so the `owned_members` quirk reaches a building route only through calc usages.

**Who uses these shapes** (`shape_scan/`, read-only scans):

- Generating corpus (197 roots): 25 dotted overrides, all literal, each on its own target; the five result-expression cases; two `g2__*` count cases; no part-usage value; no out-of-order or renamed calc input.
- dc3 `models/`: none of the shapes.
- fusion-tea `models/`: **13 calc usages with 125 unprefixed inputs whose names differ from the formal SysIDE binds** (`consumers.txt`), including `aries_integrated_plant::plant_ledger::evaluate` (57 inputs) and `mfe_plant::'MFE Power Plant'::supplementary`. No other shape. `check` on the whole `models/` tree already refuses on main with an unrelated `SI_RENDERING_COLLISION` (`shape_scan/fusion_check_main.txt`).

**Refusal practice to follow:** a `SiteReason` member (`diagnostics.py:40`), a case under `tests/fixtures/refusal_cases/` with a stored answer in `tests/expectations/refusal_cases/cases/`, a row in `site_account.csv` (the scan in `tests/helpers/refusal_cases/site_scan.py` finds every raise and `_diagnose` call), and a detector-disable entry in `mutations.json`. The existing deep-override refusals use `self._diagnose` with `OVERRIDE_TARGET_MISSING` (`elaborate.py:1236-1255`), which collects every finding before strict mode raises.

## Core Concept

Every one of the five shapes is a value the parser already resolved that the generator either does not read or reads in the wrong place. The fix in each case is to read it where it already belongs, using the reader the generator already has for the nearest working form. Where the generator has no exact way to build what the model means, it refuses by name at the point it reads the value, so no value is silently passed over.

Concretely, by shape:

- **Dotted override:** the dotted feature becomes an inventory site, and the deep pass builds its value through the same value-node builder the block form uses, except that the right-hand side resolves from the dotted feature's owner. A target that two override writers reach is refused, which removes the document-order dependence.
- **Count:** the count reader picks the bound attribute's writer in the collection's owning occurrence by the same precedence the value builder uses, dotted writers included. The count then always equals the value the package shows for that attribute.
- **Membership list:** refused, unless the list names exactly the parts that subset the collection and they fill its count, which is the s7 form that already gives 35.
- **Calc inputs:** each port is named by the formal SysIDE resolved, and an unprefixed input whose name differs from that formal, or two inputs on one formal, is refused.
- **Result expression:** a calc usage that owns its own result expression is refused.

This composes with existing pieces and adds no new pass: the inventory (`expression_evidence.py`), the value-node builder (`_create_value_node`, `elaborate.py:1026`), the deep pass (`elaborate.py:1207`), the count reader (`occurrence.py:753`), the named-member index (`occurrence.py:1107-1167`), and the bound-member loop (`elaborate.py:1961`).

## Key Bets

- **B1.** SysIDE's `is_implied` flag on an input's redefinition separates an unprefixed input from `:>>` and `redefines`, and its target is the formal SysIDE binds. Probed on eight models. *If false → the positional refusal fires on explicit inputs, or misses implied ones and the reversed case keeps building 7.*
- **B2.** In KerML, an outer redefinition of a nested value overrides an inner one, whether either is dotted or a block (`part :>> car { part :>> inner { :>> x = 4.0; } }` over `Garage::car`'s `:>> inner.x = 3.0` means 4). By-hand reading; native SysIDE not checked. *If false → the two-writer cases I call wrong today are right, and refusing them is stricter than needed. It is never a wrong number.*
- **B3.** No generating corpus root and no dc3 model combines a dotted override with another override writer on the same target, has a part-usage value, or writes out-of-order unprefixed calc inputs. Checked by scan for the last two; the first was scanned only for duplicate dotted chains. *If false → those roots newly refuse, and the receipt must list each with its reason.*
- **B4.** fusion-tea's 13 out-of-order calc usages were written meaning by-name binding (its migration ledger says "binding is by name, so no number moves", `stellarator_migration_ledger.md:36-39`). *If false → refusing them is still correct, but the message's "if you meant by name" advice is the wrong default for that consumer.*
- **B5.** The `owned_members` view loses inputs only on elements that own a result expression, and the only building route that reads inputs from that view on such an element is the calc usage path. Probed for calc defs, calc usages, constraint defs and usages. *If false → another path drops an input silently; the general unread-values row (filed at close) is where that belongs.*

## Key Decisions

- **D1. Dotted expressions go through `_create_value_node`, resolved from the dotted feature's owner.** The deep pass replaces the target's attribute node with the node the value builder would build for that expression, and the pending expression or alias carries the owner's scope for resolution. *Rejected: rewriting the dotted form into its block form (resolves the right-hand side from inside the nested part, 200/400 in `d_shadow_dotted`; already out in the spec). Rejected: a separate expression reader in the deep pass (a second copy of alias/computed handling that could diverge from the block form).*
- **D2. A target reached by a dotted override has one override writer, or it is refused.** More than one dotted writer on a target, or a dotted writer on a target whose value builder writer is a usage-level redefinition (not the base declaration), is refused with `SI_REDEFINITION_INVALID`, the code the value builder already uses for incomparable writers. *Rejected: implementing outer-wins precedence across dotted and block writers (needs a level for every writer; no corpus or consumer model needs it). Rejected: leaving it (document order decides the number, ADR 0004 forbids arrival order).*
- **D3. The count reader mirrors the value builder's precedence instead of sharing `_select_writer`.** In the collection's owning occurrence: one dotted writer that reaches it wins (two, or one plus a usage-level redefinition, is refused as in D2); then writers owned by the occurrence's usage or a usage it redefines, the exact one first; then the most specific definition writer. Writers are every qualified feature in the slot with a value, not only `AttributeUsage`. An invariant test holds the count equal to the attribute's package value. *Rejected: moving `_select_writer` into `occurrence.py` and calling it from both (it raises through elaborator sites, so their site IDs and the account would churn, and it also selects calc usages).*
- **D4. The membership list is refused unless it restates the subsetting.** Checked in the elaborator right after the occurrence index is built (`elaborate.py:614`), where both the index and the inventory are available. For each occurrence whose declaration has or inherits a part value: the list's exact referents must equal the collection's named members in that parent, and the parent must hold no unnamed copy for that collection. Otherwise refuse with `SI_MULTIPLICITY_UNSUPPORTED`, naming the subsetting form. This covers a list alone, a list on a single part (`part engine : Engine = e1;`), a list that disagrees with the subsetting parts, and a list shorter than the count. *Rejected: reading the list as a source of membership (the list was asked to be read only if contained; it needs its own rules for disagreement with subsetting, count, non-sibling referents and inherited lists, each a case). Rejected: refusing every part value (s7 would newly refuse; the spec requires it still give 35).*
- **D5. Calc ports are named by the resolved formal; ambiguous inputs are refused.** The port key stays the member's identity (`elaborate.py:1979-1983`) and only the name changes, to the name of the calc-def input record already matched by the effective formal (`_calculation_input_attribute`, `elaborate.py:2113`). Where member and formal names match, nothing changes byte for byte. Before any member's identity is read, the loop checks each `in` member of a calc usage: an implied redefinition whose name differs from its formal's, or two members on one formal, is refused through `_diagnose`, so all such inputs in a model are reported in one run. *Rejected: keying the port by the formal (changes input order, which sorts by the port's id, `project.py:179-182`, so most packages would change bytes). Rejected: raising on the first one (fusion-tea has 13 usages; one per run is a long loop).*
- **D6. One new code, `SI_BINDING_AMBIGUOUS`, for the two calc-input refusals.** *Rejected: `SI_REDEFINITION_INVALID` (calls a valid KerML model invalid). Rejected: `SI_RENDERING_COLLISION` and `SI_ID_UNSTABLE` (the spec rules them out because they describe naming or identity, not binding).*
- **D7. The result expression is refused in `_build_calculation_nodes`, before bound members are read.** A selected calc usage, or any declaration in its redefinition family, that owns a result expression (SysIDE `result_expression` whose owner is that usage) is refused with `SI_EXPRESSION_SOURCE_UNSUPPORTED` through `_diagnose`. *Rejected: reading inputs from SysIDE's `inputs` view to recover `in v = x` (fixes the null input but still builds 2.0 for the usage's 3.0).*

## Architecture

The elaborator (`_ExactElaborator`, `elaborate.py:584`) runs in a fixed order. This design adds one check after the occurrence index and changes four existing steps; nothing downstream of elaboration changes.

```
inventory (pre-graph)        + dotted features become sites                       [D1]
occurrence index             count reader: same writer precedence, dotted incl.   [D3]
membership-list check (new)  list must restate the subsetting                     [D4]
value nodes                  unchanged
deep pass                    literal as today; expression via _create_value_node; [D1]
                             one override writer per dotted target                [D2]
calc nodes                   result-expression refusal; input checks; formal names [D5, D7]
constraint nodes … resolve   pending expressions/aliases resolve in their stored scope [D1]
```

Data flow for a dotted expression, `part h : Host { :>> inner.x = q * 2.0; }`:

1. The inventory enumerates the dotted feature (no qualified name, has a value, owns a chained redefinition: the same three-part test the deep pass already uses at `elaborate.py:1210-1221`) and acquires its exact uses (`q` → `Host::q`). It is keyed by SysIDE's element id, which is session-local but stable within the one load that builds the inventory and the graph; it never enters the graph.
2. The value builder builds `h.inner.x` from `Inner`'s default as today.
3. The deep pass resolves the chain `inner.x` from `h` (unchanged code), finds the attribute node, checks D2, removes that node, and calls `_create_value_node` for the target scope `h.inner` with the dotted feature as writer, the target's existing declaration id as the node's identity, and `h` as the resolution scope.
4. `_resolve_computed_expressions` (`elaborate.py:2700`) and `_resolve_aliases` (`elaborate.py:2623`) resolve each pending item in its stored resolution scope, which defaults to the node's own scope for every existing caller.

Data flow for a count, `part pack : Pack { :>> cell_count = 3; }` over `cells : Cell[cell_count]`: while building `pack`'s children, `_modeled_integer_bound` gets the occurrence `pack` as parent, collects every qualified writer of `cell_count`'s slot plus dotted writers whose chain reaches `pack`, and picks one by D3. For `car : Car { :>> pack.cell_count = 3; }` the dotted writer is owned by `car`, an ancestor of `car.pack`, and its chain's part steps match `car.pack`'s path below `car`.

Calc input flow, `calc diff : Sub { in b = small; in a = big; }`: the pre-check sees `b`'s implied redefinition of `Sub::a` with a different name and records the refusal; the member is skipped, so no identity read and no port. For `in y redefines b = small;` the check passes (explicit), the port keeps `y`'s identity and is named `b`, so the schema field and the calc body agree.

## Required Invariants

1. A collection's count equals the value the package gives its bound attribute in the collection's owning occurrence. Testable on every generating fixture with a referenced bound.
2. Every calc input port is named by the formal SysIDE resolved for its member, and that name is the calc def's input attribute name.
3. A dotted override's right-hand side resolves from the dotted feature's owner. `d_shadow_dotted` gives 16/32.
4. A target that a dotted override reaches has exactly one override writer, or the model is refused.
5. A part usage with a value builds only when the value names exactly its named members and they fill its count.
6. A calc usage that owns a result expression never builds.
7. Outside the listed shapes, generated packages are byte-identical to main: the literal dotted path, port keys and port names for matching inputs, and the value builder are unchanged.

## Component Overview

- **Inventory enumeration** (`_enumerate_sites`, `expression_evidence.py:285-329`): also enumerates dotted redefinitions, by one shared predicate that the deep pass uses too.
- **Deep pass** (`elaborate.py:1207-1266`): keeps the literal branch; adds the expression branch (D1) and the one-writer check (D2), for both branches.
- **`_create_value_node`** (`elaborate.py:1026`): takes an optional node identity and resolution scope; looks up its site by SysIDE's raw element id, which equals the declaration id for every current caller.
- **Pending records** `_PendingExpression`, `_PendingAlias` (`elaborate.py:312-316`, `:366-370`): gain an optional resolution scope.
- **Count reader** (`occurrence.py:753-835`) and its writer list (`occurrence.py:1212-1216`): D3.
- **Membership-list check** (new elaborator step after `elaborate.py:614`): D4.
- **Bound-member loop** (`elaborate.py:1961-2040`): calc pre-check and formal names (D5).
- **Calc node builder** (`elaborate.py:1270-1399`): result-expression refusal (D7).
- **Vocabulary** (`diagnostics.py`): one `ElaborationCode` (`SI_BINDING_AMBIGUOUS`) and six `SiteReason` members, named in Implementation Notes.

## Non-Goals

- Out, because the spec excludes them: String values; building ambiguous calc inputs by position; rewriting dotted into block form; constraint inputs; `[REDEFINITION-DROPS-COUNT]`; U2.
- Out, because no criterion needs it and nothing in the corpus or consumers uses it: outer-wins precedence between dotted and block writers (D2 refuses instead).
- Out, because it is item-sized and filed at close: a general check that every authored value is read or refused. This design needs no part of it; the five shapes are closed where each value is read.
- Out, because the existing refusal stands: a dotted override of a computed target (`ELABORATION_DEEP_OVERRIDE_TARGET_COMPUTED`, `elaborate.py:1247`), for expressions as for literals.

## Implementation Notes

- **New reasons**, each with one site, one case and one mutation: `ELABORATION_DEEP_OVERRIDE_WRITERS_INCOMPARABLE` (D2), `OCCURRENCE_COUNT_WRITERS_INCOMPARABLE` (D3), `ELABORATION_MEMBERSHIP_LIST_UNREAD` (D4), `ELABORATION_CALC_INPUT_NAME_NOT_FORMAL` and `ELABORATION_CALC_INPUT_FORMAL_REPEATED` (D5), `ELABORATION_CALC_USAGE_RESULT_EXPRESSION` (D7). Names are proposals; the plan may rename.
- **The pre-check must run before `declaration_id_for(member)`** (`elaborate.py:1971`): in `p_mixed2` the second `a` has no qualified name, which is today's `SI_ID_UNSTABLE`.
- **Replacing a target node:** remove it from both `self._attrs` and `self._graph.attrs`; if it was an alias, also drop its `_PendingAlias`, or the orphan resolves later.
- **D2's "usage-level redefinition" test** is: the node's writer is not the slot's root declaration and its value site is `OCCURRENCE_OVERRIDE` (`_value_site`, `elaborate.py:1191-1197`). An attribute declared directly in a part usage is its own root and does not trip it.
- **The count's dotted writers** are found in `occurrence.py` by the same predicate as D1, with their value read by `_constant_integer_value` (`occurrence.py:838`) as today. Matching walks the parent's ancestors in the occurrences built so far (the local dict in `build_occurrence_index`).
- **Membership referents** come from the inventory row for the part usage (`site_for` + `require_exact`), not a new expression walk (the inventory module's rule, `expression_evidence.py:1-30`). A list inherited through `part :>> servers;` is found on the redefined declaration, as `_owns_non_part_feature` does (`occurrence.py:1099-1104`).
- **Messages** state the cause, the formal or part involved, and the form that works. Positional, for the reversed case: SysIDE binds `small` to `Sub::a` by position (-7); write the definition's names in its order to say that, or `in :>> b = small;` to bind by name (7). Membership: name `part a : Server :> servers { ... }`. Result expression: put the expression in a calc def and type the usage by it.
- **Stored answers to re-capture:** the five `…other_expression_site` cases (generated → refused); `g2__usage_override_of_referenced_bound` (count 2 → 3, `loss` entry removed). `test_silent_loss_seams.py:24,26` lists both loss families and must drop them.
- **Docs that become false, beyond the spec's two** (`modeling-assumptions.md:242`, `:723`): the dotted passage at `:368-400`, the count passages at `:749-754`, and the positional pointer at `:758`. I read these as covered by the spec's docs criterion and flag them so the plan includes them.

## Potential Risks

- **fusion-tea loses 13 calc usages to the positional refusal.** That is the spec's decision, made before anyone counted. The message tells the modeller both fixes, and D5 reports all of them in one run. Mitigation: the fusion-tea receipt the spec requires lists each usage; the owner decides whether to reverse to build-by-position (see Questions).
- **D2 may refuse a corpus root that builds the right number today by luck of order.** The scan found none with duplicate dotted chains, but it did not check dotted over a usage-level block writer. Mitigation: the whole-corpus byte check lists it.
- **Session-local inventory keys for dotted sites.** The keys are UUIDv4 values valid within one load. Mitigation: they never enter the graph or the snapshot; the node takes the target's stable declaration id.
- **Count and value precedence drift.** Two copies of one rule. Mitigation: invariant 1 as a test over every generating fixture with a referenced bound.

## Integration Strategy

All changes are inside elaboration, so `check` and `generate` change together, and from-snapshot generation is unaffected (it reads a sealed graph). At close: agentic-mbse guidance for the dotted, count and positional warnings is corrected or a follow-up is filed (spec criterion), backlog rows are closed or rewritten, RG1-2 and RG1-3 are answered by this item, and a row is filed for the general unread-values check and for the SysIDE `owned_members` view quirk.

## Validation Approach

- **Accepted shapes, against TEAx:** fixtures for `dotted/nest_expr`, `nest_neg`, `xnest_const`, `xnest_neg`, `xnest_other`, `d_shadow_dotted`, a dotted expression in a specializing def, `:>> cells.capacity = q`; `default_count_usage`, `default_count_spec`, `control_attribute_keyword`, two usages with different counts, `c_dotted_count`; `p_explicit_rename`, `positional_byname`, `p_inorder`; s7. Each value checked against the spec's number (native for the redefining feature, by hand where native does not expand copies).
- **Refusals, through the refusal practice:** `list_only`, a list disagreeing with subsetting, a list shorter than the count, `part engine : Engine = e1`; `positional_reversed`, `p_renamed`, `p_fewer_other`, `p_mixed`, `p_mixed2`; `result_expression` and the five cases; the two-dotted-writer and dotted-under-block probes (`dotted_two_writers_*`, `dotted_inner_block_outer`); a count reached by two dotted writers.
- **Controls unchanged:** the dotted literal controls, `nest_block`, `xnest_long`, `d_shadow_block` 200/400, `calc-usage-result__no_bare_result__other_expression_site`.
- **Invariant tests:** count equals the bound attribute's value (invariant 1); `test_dotted_override_expression_reaches_package` (`tests/conformance/test_redefinition_forms.py:125`) without `xfail`. That test only asserts the input `nest_expr__h__inner__x` is not 1.0. Under D1 the value becomes a computed node, so the input disappears and the test passes without checking 16. The TEAx fixture for `nest_expr` is what pins the number.
- **Whole-corpus byte check, dc3 and fusion-tea** by the spec's methods. The fusion-tea fallback (run `check` on both sides and list refusals) will not show the 13 usages if run on the whole `models/` tree: a raised refusal stops the run, and that tree already stops on main at an unrelated `SI_RENDERING_COLLISION` in `designs/aries_cs_transfer/nominal_brayton.sysml:60`. It has to be run per design root, with the library, for the list to be complete.

## Next-Stage Handoff

- **Fixed:** D1-D7 and the invariants. The port key stays the member's identity. The literal dotted branch is untouched apart from the D2 check.
- **Open:** exact reason names and message wording; where the shared dotted predicate lives (the import-boundary test, `tests/unit/test_elaboration_import_boundaries.py`, decides); how the membership check reaches package-root collections (`OccurrenceIndex` keeps root buckets private, `occurrence.py:511`).
- **De-risk first:** run the whole-corpus byte check after D1+D2 alone, before the other shapes, to see whether D2 refuses anything that builds today. Then the fusion-tea check after D5, so the owner sees the list early.

## Questions for the owner

Where things stand: the spec chose to refuse an unprefixed calc input whose name differs from the formal SysIDE binds. The design follows it. The new fact is the size: fusion-tea has 13 such calc usages with 125 inputs (`aries_integrated_plant::plant_ledger::evaluate` alone has 57), and each would stop generating until its inputs get `:>>`. Example: `calc diff : Sub { in b = small; in a = big; }` gives 7 today and SysIDE says -7. Refusal makes the modeller choose; building by position would silently switch fusion-tea's 13 usages to SysIDE's reading, which its ledger says the authors did not mean. **Q1: keep the refusal for fusion-tea's 13 usages?** I recommend keeping it, because both other options produce a number someone did not choose, and the fix in the models is mechanical (`in :>> name = ...`).

**Q2 (smaller): the two extra dotted variants.** Two dotted overrides on one target, or a dotted override under an outer block override, build by document order today (probes give 3.0 and 5.0 where the model means 4.0 and 6.0). D2 refuses them. I'd keep that rather than implement outer-wins precedence, since no corpus or consumer model uses the shape. Say if you want precedence built instead.

## Appendix A: what I did not check

- Native SysIDE values for the dotted two-writer and dotted-under-block probes. The "model means 4 and 6" reading is by hand (B2), and the probe numbers are the package's input values, not TEAx runs.
- Whether any of fusion-tea's 13 usages sit in a design that generates today, so whether each is a newly refused build or already refused for another reason.
- Whether a corpus root has a dotted override over a usage-level block writer (D2's second condition).
- KerML's text on implied positional redefinition and on a usage's result expression. SysIDE accepts a calc usage's own result expression next to a definition's `return` parameter, but rejects a constraint usage's own predicate next to its definition's ("An expression may own or inherit at most one result expression"); I did not take this further.
- Calc usages that redefine another calc usage, or are typed by a calc def that specializes another, combined with renamed or implied inputs.
- No code was changed and no part of the design was prototyped in `src/`.

## Appendix B: probe index

All under `evidence/design-probes/`.

- `scripts/calc_inputs.py`: `is_implied` and target per calc input. `scripts/shape_scan.py`: the five-shape scan. `scripts/dotted_uses.py`: reference uses of dotted values. `scripts/result_expr*.py`, `scripts/owned_members_views.py`: the `owned_members` quirk. `scripts/probe.sh`: check and generate for a probe folder (deletes nothing).
- `shape_scan/consumers.txt` (dc3, fusion-tea), `shape_scan/corpus_generating.txt`, `shape_scan/corpus_refusing.txt`, `shape_scan/dotted_uses.txt`, `shape_scan/fusion_check_main.txt`.
- `owned_members_views/`: the model and `views.txt` for the `owned_members` quirk. `owned_members_constraint/` (non-asserted constraint usage with its own bound input: builds, constraint excluded as unassessed) and `owned_members_assert/` (asserted: refused, `SI_OCCURRENCE_MISSING`): check outputs.
- `dotted_two_writers_def_usage/`, `dotted_two_writers_nested/`, `dotted_two_writers_reordered/`, `dotted_inner_block_outer/`, `dotted_outer_block_inner/`: model, `check.txt`, `generate.txt`, `exits.txt`, `values.txt` (generated packages not committed).

---

Next Step: after approval, `/_my_design_review` in a fresh session, then `/_my_plan`. File decision records only after approval; D2 and D4 are the likely candidates under `.project/adr/README.md`'s density bar.
