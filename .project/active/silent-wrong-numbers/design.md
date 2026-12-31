# Design: No silent wrong numbers from five model shapes

**Status:** Draft, revised from `design-review.md` (verdict Rework, scoped to D3 and invariant 1; resolutions C1, M1-M4, m1-m8 applied 2026-10-28; D3 re-review resolutions R1-R3 and m5 applied 2026-10-28)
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
- Design review and its `[AGENT]` resolutions: `.project/active/silent-wrong-numbers/design-review.md`; its probes: `evidence/design-review-probes/`
- Decisions cited: ADR 0004 (`.project/adr/0004-derive-occurrences-from-exact-evidence-or-refuse.md`), ADR 0009 (compute once, look up thereafter), ADR 0012 (exclusive parser reads, reaffirmed by ADR 0019), P-003 and P-004 (`.project/product/`)
- Labels used below: **s7** is the membership form where the listed parts also subset the collection (`part :>> servers = (server_1, server_2);` beside `part server_1 :> servers`), finding s7 in `.project/active/repeated-rollup-collision/evidence/double-count/report.md`, reproduced as `evidence/repro/membership/list_with_subsets`. **The five result-expression cases** are the refusal fixtures `calc-usage-result__bare_result__other_expression_site` and the four `…__other_expression_site` cases the spec lists. **RG1-2 and RG1-3** are two of the owner's pending build-or-refuse recommendations in `c381fb00:.project/active/subset-profile-conformance/rg1-recommendations.md` (RG1-2: a usage's override of a count's default; RG1-3: a calc usage's own result expression). **`g2__*`** are the two refusal-practice cases for a count read from a redefined default (`tests/fixtures/refusal_cases/g2__usage_override_of_referenced_bound`, `…definition_override_of_referenced_bound`).
- No epic; no product design.

## The Point

A model that builds must give the number the model means under KerML and SysML v2 as SysIDE parses it, or the generator must refuse it by name with the form that works. It must never emit a different number with exit 0 and no warning. **[OWNER-VERBATIM]** "no silent wrong numbers"; the owner asked to "take on as much as you can" (brief, 2026-10-27). This is the product's identity: parse with SysIDE, walk the tree, reconstruct the math, or refuse (P-004 `[OWNER]`; P-003 `[OWNER]`; ADR 0004 `[OWNER]`: "Extraction never silently drops or downgrades parser evidence"). Each build-or-refuse choice below is `[AGENT]` under the owner's delegation and can be reversed by the owner.

## Research Findings

**What each shape skips, at the code** (all confirmed by reading; numbers in `evidence/repro/report.md`):

- **Dotted override.** The expression inventory only enumerates features with a qualified name (`src/sysml_codegen/elaboration/expression_evidence.py:295`), and a dotted redefinition has none, so its expression has no site. The deep pass that does read dotted redefinitions skips every non-literal (`elaborate.py:1214`) and writes literals straight into the target node (`elaborate.py:1265`).
- **Default count.** `_modeled_integer_bound` (`occurrence.py:753`) reads writers only from `attributes_by_slot`, which holds `AttributeUsage` elements only (`occurrence.py:1213-1216`). When the bound is written in a part def it keeps only part-def writers (`occurrence.py:785-822`), and when written in a usage only writers owned by that exact usage (`occurrence.py:777-784`). The value builder, by contrast, takes every qualified feature in the slot (`elaborate.py:903-918`) and prefers usage writers (`_select_writer`, `elaborate.py:971-1011`), so the package already shows `pack.cell_count` as 3 while building 2 cells.
- **Membership list.** A part usage's value (`part :>> servers = (a, b)`) is an inventory site today (it has a qualified name and a value), but no consumer reads it: the value builder walks attributes only (`elaborate.py:910-918`), and occurrences come only from multiplicity and subsetting (`occurrence.py:1293-1303`).
- **Calc inputs.** A calc consumer's port is keyed by the member and named by the member (`elaborate.py:1979-1984`), while the metadata on the same port already comes from the formal SysIDE resolved (`_calculation_input_attribute(consumer, effective_formal_id)`, `elaborate.py:1987`). The generated input schema takes its field names from the port names (`generation/modules.py:444-451`), and the calc body reads the formal's name, hence the run crash for renamed inputs.
- **Result expression.** SysIDE 0.8.4 lists an element's result expression twice in `owned_members` and drops its input parameters from that view, for any element that owns a result expression (probe `evidence/design-probes/owned_members_views/views.txt`; `inputs` still lists them). The review found the same in `owned_features` and `owned_elements` (`design-review-probes/owned_members_identity/identity.txt`). Other readers of these views exist (`extraction/extractor.py:114,160,201,460`; `elaborate.py:1545,1933`), but none is on a building route for such an element: a calc def with only a bare result is refused for having no output, D7 refuses the calc usage first, and constraint routes are left alone because constraint inputs are a spec non-goal. `_collect_bound_members` iterates `owned_members` (`elaborate.py:1968`), so `in v = x` is never seen. The usage's own expression is not an inventory site and nothing reads it.

**Facts the probes settled** (scripts under `evidence/design-probes/scripts/`):

- SysIDE marks the redefinition of an unprefixed calc input `is_implied = True`, and of `:>>` or `redefines` inputs `False`, on all eight positional probes (`calc_inputs.py`) and on the review's 11 usages, including a specializing calc def and a calc usage redefining a calc usage (`design-review-probes/implied_flags/flags.txt`). Its target is the formal SysIDE resolved, so the trigger can read the parser instead of counting positions. One exception: an unprefixed input past the definition's last parameter (`k5`'s `in c = 1.0`) has no redefinition at all.
- A dotted value's references are exact uses, and the shadowing case resolves `q` to `Host::q` (`shape_scan/dotted_uses.txt`). The scope question is settled by the parser's referent, not by where the generator looks.
- The existing dotted literal pass depends on document order. With a def-level and a usage-level dotted override on one target, or two nested ones, reordering the file flips the result: 6.0 and 4.0 become 5.0 and 3.0 (`dotted_two_writers_*`). A dotted override in a part def under an outer block override builds 3.0 where the outer block says 4.0 (`dotted_inner_block_outer`). Neither is in the spec.
- Two membership-list forms the first draft missed also build 20 for 35 today (review probes, TEAx): a list on a package-level part (`part servers : Server[2] = (a, b);`, `design-review-probes/membership_package`) and a dotted list (`:>> rack.servers = (a, b);`, `design-review-probes/membership_dotted`).
- The inline asserted constraint with its own bound input is refused (`owned_members_assert/check.txt`), so the `owned_members` quirk reaches a building route only through calc usages.

**Who uses these shapes** (`shape_scan/`, read-only scans):

- Generating corpus (197 roots): 25 dotted overrides, all literal, each on its own target; the five result-expression cases; two `g2__*` count cases; no part-usage value; no out-of-order or renamed calc input.
- dc3 `models/`: none of the shapes.
- fusion-tea `models/`: **13 calc usages with 125 unprefixed inputs whose names differ from the formal SysIDE binds** (`consumers.txt`). All are reorderings of the definition's own names. No other shape. `check` on the whole `models/` tree already refuses on main with an unrelated `SI_RENDERING_COLLISION` (`shape_scan/fusion_check_main.txt`). The review ran `check` per design root (`design-review-probes/fusion_per_design/summary.txt`) and compared the two readings per usage (`fusion_readings/readings.txt`): 6 of the 9 design roots that check clean today would newly refuse (`combinations`, `component_alternatives`, `costed_loop_brayton`, `whole_plant_conversion`, `generic_mfe`, `stellarator_09` with `generic_mfe`). In 4 of the 13 usages (the `heat_exchangers::evaluate` swaps) both readings bind the same value. The 6 `aries_*` usages, including the 57-input `plant_ledger`, are in roots that already refuse on main.

**Refusal practice to follow:** a `SiteReason` member (`diagnostics.py:40`), a case under `tests/fixtures/refusal_cases/` with a stored answer in `tests/expectations/refusal_cases/cases/`, a row in `site_account.csv` (the scan in `tests/helpers/refusal_cases/site_scan.py` finds every raise and `_diagnose` call), and a detector-disable entry in `mutations.json`. The existing deep-override refusals use `self._diagnose` with `OVERRIDE_TARGET_MISSING` (`elaborate.py:1236-1255`), which collects every finding before strict mode raises.

## Core Concept

Every one of the five shapes is a value the parser already resolved that the generator either does not read or reads in the wrong place. The fix in each case is to read it where it already belongs, using the reader the generator already has for the nearest working form. Where the generator has no exact way to build what the model means, it refuses by name at the point it reads the value, so no value is silently passed over.

Concretely, by shape:

- **Dotted override:** the dotted feature becomes an inventory site, and the deep pass builds its value through the same value-node builder the block form uses, except that the right-hand side resolves from the dotted feature's owner. A target that two override writers reach is refused, which removes the document-order dependence.
- **Count:** the count reader and the value builder pick a writer through one shared precedence function, dotted writers included. The one place the two still derive something separately (which occurrence a dotted chain reaches) is checked at run time, so a disagreement refuses instead of building.
- **Membership list:** refused, on a declaration, a package-level part or a dotted override, unless the list on the collection's own declaration names exactly the parts that subset it and they fill its count (the s7 form, which already gives 35).
- **Calc inputs:** each port is named by the formal SysIDE resolved, and an unprefixed input whose name differs from that formal, or two inputs on one formal, is refused.
- **Result expression:** a calc usage that owns its own result expression is refused.

This composes with existing pieces and adds no new pass: the inventory (`expression_evidence.py`), the value-node builder (`_create_value_node`, `elaborate.py:1026`), the deep pass (`elaborate.py:1207`), the count reader (`occurrence.py:753`), the named-member index (`occurrence.py:1107-1167`), and the bound-member loop (`elaborate.py:1961`).

## Key Bets

- **B1.** SysIDE's `is_implied` flag on an input's redefinition separates an unprefixed input from `:>>` and `redefines`, and its target is the formal SysIDE binds. Probed on eight models. *If false → the positional refusal fires on explicit inputs, or misses implied ones and the reversed case keeps building 7.*
- **B2.** In KerML, an outer redefinition of a nested value overrides an inner one, whether either is dotted or a block (`part :>> car { part :>> inner { :>> x = 4.0; } }` over `Garage::car`'s `:>> inner.x = 3.0` means 4). By-hand reading; native SysIDE not checked. *If false → the two-writer cases I call wrong today are right, and refusing them is stricter than needed. It is never a wrong number.*
- **B3.** No generating corpus root and no dc3 model combines a dotted override with another override writer on the same target, has a part-usage value, or writes out-of-order unprefixed calc inputs. Checked by scan for the last two. For the first, the review scanned dotted overrides whose resolved target is a usage-level redefinition or a second dotted override (197 roots, 0 hits, `design-review-probes/dotted_over_usage_writer/scan.txt`). The other direction, an outer usage-level block over an inner dotted override, is not scanned yet and must be before implementation ends. *If false → those roots newly refuse, and the receipt must list each with its reason.*
- **B4.** fusion-tea's 13 out-of-order calc usages were written meaning by-name binding (its migration ledger says "binding is by name, so no number moves", `stellarator_migration_ledger.md:36-39`). 9 of them bind different values under the two readings. *If false → refusing them is still correct, but the message's "if you meant by name" advice is the wrong default for that consumer.*
- **B6.** Nothing reads a target attribute node between value building and the deep pass: every alias, computed expression and calc binding resolves later, by key, in the fixed order of `run()` (`elaborate.py:787-799`). *If false → a consumer holds the attribute node the deep pass replaces and reads the default.* This is also invariant 8.
- **B5.** The `owned_members` view loses inputs only on elements that own a result expression, and the only building route that reads inputs from that view on such an element is the calc usage path. Probed for calc defs, calc usages, constraint defs and usages. The quirk also affects `owned_features` and `owned_elements`, not only `owned_members`; constraint routes are left alone because constraint inputs are a spec non-goal. *If false → another path drops an input silently; the general unread-values row (filed at close) is where that belongs.*

## Key Decisions

- **D1. Dotted expressions go through `_create_value_node`, resolved from the dotted feature's owner.** The deep pass replaces the target's attribute node with the node the value builder would build for that expression, and the pending expression or alias carries the owner's scope for resolution. *Rejected: rewriting the dotted form into its block form (resolves the right-hand side from inside the nested part, 200/400 in `d_shadow_dotted`; already out in the spec). Rejected: a separate expression reader in the deep pass (a second copy of alias/computed handling that could diverge from the block form).*
- **D2. A target reached by a dotted override has one override writer, or it is refused.** More than one dotted writer on a target, or a dotted writer on a target whose value builder writer is a usage-level redefinition (not the base declaration), is refused with `SI_REDEFINITION_INVALID`, the code the value builder already uses for incomparable writers. The rule lives in the shared precedence function of D3, and the deep pass collects every dotted writer per target before applying any, so order no longer matters. The price: D2 also newly refuses `dotted_outer_block_inner`, which builds the correct 4.0 today; the corpus has none of that shape. *Rejected: implementing outer-wins precedence across dotted and block writers (needs a level for every writer; no corpus or consumer model needs it). Rejected: leaving it (document order decides the number, ADR 0004 forbids arrival order).*
- **D3. One precedence function, owned by `occurrence.py`, used by the value builder, the deep pass and the count reader; a run-time check covers the one route still derived twice.** The function is pure: given the non-dotted candidate writers, the dotted writers that reach the target, and the occurrence's facts (effective usage, type closure, most-specific-definition lookup), it returns either the tied set of winners or a conflict. The function applies the scope filter itself, so no caller filters: it takes every writer in the slot and keeps a usage writer only when its owner is the occurrence's usage or one that usage redefines, and a definition writer only when its owner is in the occurrence's type closure (today's filter, `elaborate.py:956-967` with `_scopes_for_owner`, `:858`, moves into it). Its order is today's `_select_writer` order (`elaborate.py:971-1011`): the exact usage writer, then a usage writer the occurrence's usage redefines, then the most specific definition writer; a dotted writer beats all of them, except that two dotted writers, or one dotted writer over a usage-level redefinition, is a conflict (D2). Each caller raises its own refusal: `_select_writer` keeps its sites and reasons (called with no dotted writers, so its behaviour and the site account do not change), the deep pass raises D2's reason, the count reader raises its own. The count reader's candidates are every qualified feature in the bound's slot with a value, not only `AttributeUsage`, and its dotted writers come from the shared path factory (`exact_path_from_relationship`, `extraction/binding_source.py:210`), the one the deep pass uses.
  The route that cannot be shared is which occurrence a dotted chain reaches. The deep pass resolves the path with `_resolve_semantic_reference` over the finished occurrence index (`elaborate.py:1229`); the count reader runs while the index is being built, so it matches the factory path's part segments, by slot, against the collection's parent path. A segment matches an occurrence whose own step slot is the segment's slot, or whose `member_of_slot` is (`ExactOccurrence.member_of_slot`, set at `occurrence.py:1323-1348`). The second case is what makes the count reader reach named members the way the deep pass does: `:>> packs.cell_count = 3` beside `part a : Pack :> packs` sets the count on every pack, `a` included (`design-review-probes/dotted_count_through_named_member`, today 2 cells per pack and total 4, model means 3 per pack and total 6; the deep pass already reaches the named member for a value, `design-review-probes/dotted_through_named_member`). So the elaborator records the writer each count used and, after the deep pass, compares it with the writer of the bound attribute's value node in the same occurrence. A difference is refused by name (`SI_INTERNAL_DEFECT`: it means the generator disagrees with itself). With named-member matching, no valid model is known to reach it: the two derivations walk the same containment and the same membership, so the check is reachable only through a generator defect, such as a future change to one route and not the other. The check skips any (occurrence, slot) whose dotted writer the deep pass already refused (for example `OVERRIDE_TARGET_MISSING`, `elaborate.py:1236-1245`), so a real model refusal is not also reported as a defect. The fixture parity test of the first draft is dropped.
  Unchanged outcomes: a collection at package level whose bound is a package attribute keeps today's package branch (`occurrence.py:823-830`); a bound attribute declared outside the collection's owning part (for example in an outer part) has no writer in that occurrence and is still refused with `SI_MULTIPLICITY_UNRESOLVED`. *Rejected: a second copy of the precedence in the count reader held by a fixture test (the first draft; against ADR 0009, and a test cannot see consumer models). Rejected: building counts after the value nodes (occurrences need counts first). Rejected: moving `_select_writer` itself (its raises would move and the site account would churn).*
- **D4. The membership list is refused unless it restates the subsetting.** Checked in the elaborator right after the occurrence index is built (`elaborate.py:614`), where both the index and the inventory are available. Three forms are checked, all refused with `SI_MULTIPLICITY_UNSUPPORTED`, the same reason and message, naming the subsetting form:
  - A part value on the collection's declaration, own or inherited (`part :>> servers = (a, b)`, `part engine : Engine = e1`): accepted only when the list's referents, compared by slot, equal the collection's named members in that parent, the list has no repeated referent (`(a, a, b)` is refused), and the parent holds no unnamed copy for that collection. That is the s7 form. A list alone, a different list, a shorter list and a single part with a value all fail.
  - The same on a package-level part (`part servers : Server[2] = (a, b);`): the members are the package's roots in that slot, read through a new read-only accessor on `OccurrenceIndex` beside `children_for_slot` (`occurrence.py:568`).
  - A dotted override whose chain ends at a part usage (`:>> rack.servers = (a, b);`): always refused; the s7 exception is not widened to it. The check runs before the deep pass, so D1 never sees it.
  *Rejected: reading the list as a source of membership (the list was asked to be read only if contained; it needs its own rules for disagreement with subsetting, count, non-sibling referents and inherited lists, each a case). Rejected: refusing every part value (s7 would newly refuse; the spec requires it still give 35).*
- **D5. Calc ports are named by the resolved formal; ambiguous inputs are refused.** The port key stays the member's identity (`elaborate.py:1979-1983`) and only the name changes, to the name of the calc-def input record already matched by the effective formal (`_calculation_input_attribute`, `elaborate.py:2113`). Where member and formal names match, nothing changes byte for byte. Before any member's identity is read, the loop checks each `in` member of a calc usage: an implied redefinition whose name differs from its formal's, two members on one formal, or an unprefixed member with no redefinition at all (past the definition's last parameter, `k5`) is refused through `_diagnose`. All such inputs are then reported in one elaboration run; a model that also hits a raised refusal elsewhere (for example fusion-tea's projection-time `SI_RENDERING_COLLISION`) still stops at that raise first. *Rejected: keying the port by the formal (changes input order, which sorts by the port's id, `project.py:179-182`, so most packages would change bytes). Rejected: raising on the first one (fusion-tea has 13 usages; one per run is a long loop).*
- **D6. One new code, `SI_BINDING_AMBIGUOUS`, for the three calc-input refusals.** *Rejected: `SI_REDEFINITION_INVALID` (calls a valid KerML model invalid). Rejected: `SI_RENDERING_COLLISION` and `SI_ID_UNSTABLE` (the spec rules them out because they describe naming or identity, not binding).*
- **D7. The result expression is refused in `_build_calculation_nodes`, before bound members are read.** A selected calc usage, or any declaration in its redefinition family, that owns a result expression (SysIDE `result_expression` whose owner is that usage) is refused with `SI_EXPRESSION_SOURCE_UNSUPPORTED` through `_diagnose`. *Rejected: reading inputs from SysIDE's `inputs` view to recover `in v = x` (fixes the null input but still builds 2.0 for the usage's 3.0).*

## Architecture

The elaborator (`_ExactElaborator`, `elaborate.py:584`) runs in a fixed order. This design adds two checks (after the occurrence index, after the deep pass) and changes five existing steps; nothing downstream of elaboration changes.

```
inventory (pre-graph)        + dotted features become sites                       [D1]
occurrence index             count reader: shared precedence, dotted via factory  [D3]
membership-list check (new)  declaration, package-level and dotted lists          [D4]
value nodes                  _select_writer calls the shared precedence           [D3]
deep pass                    collect dotted writers per target, then apply;       [D1, D2]
                             literal as today; expression via _create_value_node
count check (new)            count's writer == value node's writer, else refuse   [D3]
calc nodes                   result-expression refusal; input checks; formal names [D5, D7]
constraint nodes … resolve   pending expressions/aliases resolve in their stored scope [D1]
```

Data flow for a dotted expression, `part h : Host { :>> inner.x = q * 2.0; }`:

1. The inventory enumerates the dotted feature (no qualified name, has a value, owns a chained redefinition: the same three-part test the deep pass already uses at `elaborate.py:1210-1221`) and acquires its exact uses (`q` → `Host::q`). It is keyed by SysIDE's element id, which is session-local but stable within the one load that builds the inventory and the graph; it never enters the graph.
2. The value builder builds `h.inner.x` from `Inner`'s default as today.
3. The deep pass resolves the chain `inner.x` from `h` (unchanged code), collects every dotted writer reaching that node, asks the shared precedence function (D2 conflict → refuse), removes the node, and calls `_create_value_node` for the target scope `h.inner` with the dotted feature as writer, the target's existing declaration id as the node's identity, and `h` as the resolution scope.
4. `_resolve_computed_expressions` (`elaborate.py:2700`) and `_resolve_aliases` (`elaborate.py:2623`) resolve each pending item in its stored resolution scope, which defaults to the node's own scope for every existing caller.

Data flow for a count, `part pack : Pack { :>> cell_count = 3; }` over `cells : Cell[cell_count]`: while building `pack`'s children, `_modeled_integer_bound` gets the occurrence `pack` as parent, collects every qualified writer of `cell_count`'s slot plus dotted writers whose factory path reaches `pack`, and asks the shared precedence function. For `car : Car { :>> pack.cell_count = 3; }` the dotted writer is owned by `car`, an ancestor of `car.pack`, and its path's part segments match `car.pack`'s path below `car` by slot. The count records which writer it used; after the deep pass the count check finds the same dotted writer on `car.pack.cell_count`'s value node, or refuses.

Calc input flow, `calc diff : Sub { in b = small; in a = big; }`: the pre-check sees `b`'s implied redefinition of `Sub::a` with a different name and records the refusal; the member is skipped, so no identity read and no port. For `in y redefines b = small;` the check passes (explicit), the port keeps `y`'s identity and is named `b`, so the schema field and the calc body agree.

## Required Invariants

1. A collection's count and its bound attribute's value node in the same occurrence come from the same writer. Held by construction (one precedence function) and checked at run time on every model (D3's count check), not by a fixture test.
2. Every calc input port is named by the formal SysIDE resolved for its member, and that name is the calc def's input attribute name.
3. A dotted override's right-hand side resolves from the dotted feature's owner. `d_shadow_dotted` gives 16/32.
4. A target that a dotted override reaches has exactly one override writer, or the model is refused.
5. A part usage with a value builds only when the value, on the collection's own declaration, names exactly its named members, once each, and they fill its count. A package-level or dotted list never builds unless it meets the same condition (package-level) or at all (dotted).
6. A calc usage that owns a result expression never builds.
7. Outside the listed shapes, generated packages are byte-identical to main: the literal dotted path, port keys and port names for matching inputs, and the value builder's choices are unchanged.
8. Nothing reads a target attribute node between value building and the deep pass (B6). Tested with a dotted target that another attribute already aliases.

## Component Overview

- **Inventory enumeration** (`_enumerate_sites`, `expression_evidence.py:285-329`): also enumerates dotted redefinitions, by one shared predicate that the deep pass uses too.
- **Deep pass** (`elaborate.py:1207-1266`): keeps the literal branch; adds the expression branch (D1) and the one-writer check (D2), for both branches.
- **`_create_value_node`** (`elaborate.py:1026`): takes an optional node identity and resolution scope; looks up its site by SysIDE's raw element id, which equals the declaration id for every current caller.
- **Pending records** `_PendingExpression`, `_PendingAlias` (`elaborate.py:312-316`, `:366-370`): gain an optional resolution scope.
- **Shared precedence function** (new, pure, `occurrence.py`): D3. Called by `_select_writer` (`elaborate.py:971`), the deep pass and the count reader.
- **Count reader** (`occurrence.py:753-835`) and its writer list (`occurrence.py:1212-1216`): D3; records the writer each referenced count used.
- **Count check** (new elaborator step after the deep pass): D3.
- **Membership-list check** (new elaborator step after `elaborate.py:614`) and a read-only package-root accessor on `OccurrenceIndex`: D4.
- **Bound-member loop** (`elaborate.py:1961-2040`): calc pre-check and formal names (D5).
- **Calc node builder** (`elaborate.py:1270-1399`): result-expression refusal (D7).
- **Vocabulary** (`diagnostics.py`): one `ElaborationCode` (`SI_BINDING_AMBIGUOUS`) and eight `SiteReason` members, named in Implementation Notes.

## Non-Goals

- Out, because the spec excludes them: String values; building ambiguous calc inputs by position; rewriting dotted into block form; constraint inputs; `[REDEFINITION-DROPS-COUNT]`; U2.
- Out, because no criterion needs it and nothing in the corpus or consumers uses it: outer-wins precedence between dotted and block writers (D2 refuses instead).
- Out, because it is item-sized and filed at close: a general check that every authored value is read or refused. This design needs no part of it; the five shapes are closed where each value is read.
- Out, because the existing refusal stands: a dotted override of a computed target (`ELABORATION_DEEP_OVERRIDE_TARGET_COMPUTED`, `elaborate.py:1247`), for expressions as for literals.

## Implementation Notes

- **New reasons**, each with one site, one case and one mutation: `ELABORATION_DEEP_OVERRIDE_WRITERS_INCOMPARABLE` (D2), `OCCURRENCE_COUNT_WRITERS_INCOMPARABLE` (D3, count reader conflict), `ELABORATION_COUNT_WRITER_DISAGREES` (D3 count check; internal invariant, no valid model is known to reach it once the count reader matches named members, so its account row is `internal_invariant` and its witness is a mutation that perturbs the recorded writer), `ELABORATION_MEMBERSHIP_LIST_UNREAD` (D4, one site for the three forms or one per form; plan decides), `ELABORATION_CALC_INPUT_NAME_NOT_FORMAL`, `ELABORATION_CALC_INPUT_FORMAL_REPEATED` and `ELABORATION_CALC_INPUT_PAST_LAST_FORMAL` (D5), `ELABORATION_CALC_USAGE_RESULT_EXPRESSION` (D7). Names are proposals; the plan may rename.
- **The pre-check must run before `declaration_id_for(member)`** (`elaborate.py:1971`): in `p_mixed2` the second `a` has no qualified name, which is today's `SI_ID_UNSTABLE`.
- **Replacing a target node:** remove it from both `self._attrs` and `self._graph.attrs`; if it was an alias, also drop its `_PendingAlias`, or the orphan resolves later.
- **Every writer-identity read a dotted writer reaches in `_create_value_node`**, each needing the passed identity or the base instead: `writer_id = declaration_id_for(writer)` (`elaborate.py:1029`, raises for a dotted writer); the site lookup (`:1054`, switch to the raw element id); `_value_site`'s `declaration_id_for(writer)` (`:1195`, reached for a dotted writer owned by a part def; pass `OCCURRENCE_OVERRIDE` as the literal path sets it, `:1266`); the computed node's `calc_def_qualified_name` from the writer's owner (`:1111-1113`, gives the dotted owner's name, for example `h`, where the block form gives `h::inner`) and `output_metadata.qualified_name` from the writer (`:1118`, empty for a dotted writer; use the base declaration's); and the alias's `alias_shape` from the writer's owner (`:1067-1070`). The plan checks that projection takes no identity from the two names.
- **Chain reads:** the shared dotted predicate and the count reader read chains only through `relationship_has_path` and `exact_path_from_relationship`, which go through `_relationship_segments`, already a reviewed row (`tests/conformance/test_expression_evidence_ownership.py:113-125`). Any new direct read of `chaining_features` (or of `referent`, for membership referents, if read outside the inventory) needs its own `REVIEWED_ROWS` entry with a proof test.
- **D2's "usage-level redefinition" test**, inside the shared function, is: the node's writer is not the slot's root declaration and its value site is `OCCURRENCE_OVERRIDE` (`_value_site`, `elaborate.py:1191-1197`). An attribute declared directly in a part usage is its own root and does not trip it.
- **The count's dotted writers** are found in `occurrence.py` by the same predicate as D1, their paths from the shared factory, their value read by `_constant_integer_value` (`occurrence.py:838`) as today. Matching walks the parent's ancestors in the occurrences built so far (the local dict in `build_occurrence_index`), by slot. The count check needs the recorded writer per (parent occurrence, bound slot) and a writer per value node; keep both as elaborator-side maps, not graph fields, so the snapshot encoding does not change.
- **Membership referents** come from the inventory row for the part usage, or for the dotted feature (`site_for` + `require_exact`), not a new expression walk (the inventory module's rule, `expression_evidence.py:1-30`). Compare their slots with the named members' slots, so a redefined named member still matches. A list inherited through `part :>> servers;` is found on the redefined declaration, as `_owns_non_part_feature` does (`occurrence.py:1099-1104`).
- **Message for an input past the last formal** (`k5`): the input has no parameter at its position in the definition; name the definition's parameter count and say to bind an existing parameter by name with `:>>`.
- **Messages** state the cause, the formal or part involved, and the form that works. Positional, for the reversed case: SysIDE binds `small` to `Sub::a` by position (-7); write the definition's names in its order to say that, or `in :>> b = small;` to bind by name (7). Membership: name `part a : Server :> servers { ... }`. Result expression: put the expression in a calc def and type the usage by it.
- **Stored answers to re-capture:** the five result-expression cases (generated → refused); `g2__usage_override_of_referenced_bound` (count 2 → 3, `loss` entry removed). `test_silent_loss_seams.py:24,26` lists both loss families and must drop them.

## Potential Risks

- **Six fusion-tea design roots that check clean today stop generating** (positional refusal; Q1). Mitigation: the message gives both fixes, D5 reports every input in one elaboration run, and the fusion-tea `:>>` fix can land with this branch (the owner's sequencing question).
- **D2 newly refuses some correct builds.** It refuses `dotted_outer_block_inner` (4.0, correct today), and may refuse a corpus root that builds the right number by luck of order. The review's scan found none in one direction; the other direction (outer block over inner dotted) must be scanned before implementation ends. Mitigation: the whole-corpus byte check lists any.
- **Session-local inventory keys for dotted sites.** The keys are UUIDv4 values valid within one load. Mitigation: they never enter the graph or the snapshot; the node takes the target's stable declaration id.
- **The dotted-chain match in the count reader disagrees with the deep pass's resolution.** The match accepts named members (R1 of the D3 re-review), which closes the one known valid case. Mitigation for anything left: D3's run-time count check refuses the model by name instead of building it.

## Integration Strategy

All changes are inside elaboration, so `check` and `generate` change together, and from-snapshot generation is unaffected (it reads a sealed graph). At close: agentic-mbse guidance for the dotted, count and positional warnings is corrected or a follow-up is filed (spec criterion), backlog rows are closed or rewritten, RG1-2 and RG1-3 are answered by this item, and a row is filed for the general unread-values check and for the SysIDE `owned_members` view quirk.

## Validation Approach

- **Accepted shapes, against TEAx:** fixtures for `dotted/nest_expr`, `nest_neg`, `xnest_const`, `xnest_neg`, `xnest_other`, `d_shadow_dotted`, a dotted expression in a specializing def, `:>> cells.capacity = q`; `default_count_usage`, `default_count_spec`, `control_attribute_keyword`, two usages with different counts, `c_dotted_count`, `dotted_count_through_named_member` (3 cells per pack, total 6); `p_explicit_rename`, `positional_byname`, `p_inorder`; s7. Each value checked against the spec's number (native for the redefining feature, by hand where native does not expand copies).
- **Refusals, through the refusal practice:** `list_only`, a list disagreeing with subsetting, a list shorter than the count, `(a, a, b)`, `part engine : Engine = e1`, the package-level list (`membership_package`), the dotted list (`membership_dotted`); `k5` (input past the last formal); `positional_reversed`, `p_renamed`, `p_fewer_other`, `p_mixed`, `p_mixed2`; `result_expression` and the five result-expression cases; the two-dotted-writer and dotted-under-block probes (`dotted_two_writers_*`, `dotted_inner_block_outer`) and `dotted_outer_block_inner` (newly refused, correct today); a count reached by two dotted writers.
- **Controls unchanged:** the dotted literal controls, `nest_block`, `xnest_long`, `d_shadow_block` 200/400, `calc-usage-result__no_bare_result__other_expression_site`.
- **Invariant tests:** a dotted target that another attribute aliases (invariant 8); a mutation that makes the count reader pick a different writer is caught by the count check (invariant 1); `test_dotted_override_expression_reaches_package` (`tests/conformance/test_redefinition_forms.py:125`) without `xfail`. That test only asserts the input `nest_expr__h__inner__x` is not 1.0. Under D1 the value becomes a computed node, so the input disappears and the test passes without checking 16. The TEAx fixture for `nest_expr` is what pins the number.
- **Whole-corpus byte check, dc3 and fusion-tea** by the spec's methods. The fusion-tea fallback (run `check` on both sides and list refusals) will not show the 13 usages if run on the whole `models/` tree: a raised refusal stops the run, and that tree already stops on main at an unrelated `SI_RENDERING_COLLISION` in `designs/aries_cs_transfer/nominal_brayton.sysml:60`. It has to be run per design root, with the library, for the list to be complete.

## Next-Stage Handoff

- **Fixed:** D1-D7 and the invariants. The port key stays the member's identity. The literal dotted branch is untouched apart from the D2 check.
- **Open:** exact reason names and message wording; where the shared dotted predicate lives (the import-boundary test, `tests/unit/test_elaboration_import_boundaries.py`, decides); the exact signature of the shared precedence function.
- **De-risk first:** land the shared precedence function with `_select_writer` calling it and confirm the corpus is byte-identical. Then scan the unscanned D2 direction. Then run the whole-corpus byte check after D1+D2, before the other shapes, to see whether D2 refuses anything that builds today. Then the fusion-tea check after D5, so the owner sees the list early.

## Questions for the owner

Where things stand: the spec chose to refuse an unprefixed calc input whose name differs from the formal SysIDE binds, and the design keeps that as its working assumption. Example: `calc diff : Sub { in b = small; in a = big; }` gives 7 today and SysIDE says -7. The cost in fusion-tea, from the review's per-design check: 6 of the 9 design roots that check clean today would stop generating (`combinations`, `component_alternatives`, `costed_loop_brayton`, `whole_plant_conversion`, `generic_mfe`, `stellarator_09`). In 4 of fusion-tea's 13 usages (the `heat_exchangers::evaluate` swaps of `pbli_available_in` and `divertor_available_in`) both readings bind the same value, so nothing numeric is at stake there; in the other 9 the readings differ. The 6 `aries_*` usages are in roots that already refuse on main. Building by position would silently change the 9 usages' numbers to a reading the authors did not mean. Refusing only when the readings differ is out, because the model fix is one token per input (`in :>> name = ...`) and the rule would serve only the 4 same-value usages.

**Q1: keep the refusal?** I recommend yes. **Q1b: should fusion-tea's `:>>` fix (125 inputs, a cross-repo follow-up) land before this branch, together with it, or after?** I'd land it together, so fusion-tea is never left with six roots that do not generate.

**Q2 (smaller): the extra dotted variants.** Two dotted overrides on one target, or a dotted override under an outer block override, build by document order today (probes give 3.0 and 5.0 where the model means 4.0 and 6.0). D2 refuses them. It also refuses `dotted_outer_block_inner`, which builds the correct 4.0 today: that is the price of the simple rule. I'd keep it rather than implement outer-wins precedence, since no corpus or consumer model uses these shapes. Say if you want precedence built instead.

## Spec corrections to apply

Found while designing; the spec itself is unchanged. Each is a correction for the coordinator to apply to `spec.md`.

1. **Docs criterion:** besides `docs/architecture/modeling-assumptions.md:242` and `:723`, three more passages become false and must be corrected: the dotted passage at `:368-400`, the count passages at `:749-754`, and the positional pointer at `:758`.
2. **fusion-tea criterion:** the fallback "run `check` on both sides and list the refusals" must run per design root, with the library (as the review did, `design-review-probes/fusion_per_design/`). On the whole `models/` tree a raised refusal stops the run, and that tree already stops on main at an unrelated `SI_RENDERING_COLLISION` (`designs/aries_cs_transfer/nominal_brayton.sysml:60`).
3. **Dotted test criterion:** `test_dotted_override_expression_reaches_package` (`tests/conformance/test_redefinition_forms.py:125`) only asserts the input `nest_expr__h__inner__x` is not 1.0. Under D1 that input disappears (the value becomes a computed node), so the test passes without checking 16. The criterion should also require the `nest_expr` TEAx value 16/32, or the test should assert the computed value.
4. **Count criteria:** `g2__usage_override_of_referenced_bound` changes from 2 copies to 3, so its stored answer is re-captured and its `loss` entry removed, and `test_silent_loss_seams.py:26` drops its family. The spec does not list it.
5. **Membership criteria (from the review):** add the package-level list and the dotted list as refused variants, each pinned by a case.
6. **Count criteria (from the D3 re-review):** add `dotted_count_through_named_member` (`evidence/design-review-probes/dotted_count_through_named_member`, `:>> packs.cell_count = 3` beside `part a : Pack :> packs`) as an accepted fixture: 3 cells per pack, total 6. Today it builds 2 per pack, total 4.

## Appendix A: what I did not check

- Native SysIDE values for the dotted two-writer and dotted-under-block probes. The "model means 4 and 6" reading is by hand (B2), and the probe numbers are the package's input values, not TEAx runs.
- Whether any fusion-tea root instantiates `mfe_power_core::Divertor` (the `divheat` usage), which would add a newly refused root (also not checked by the review).
- The D2 direction "outer usage-level block over inner dotted override" in the corpus.
- Whether the shared precedence function can take today's `_select_writer` logic without any byte change; that is the plan's first step.
- KerML's text on implied positional redefinition and on a usage's result expression. SysIDE accepts a calc usage's own result expression next to a definition's `return` parameter, but rejects a constraint usage's own predicate next to its definition's ("An expression may own or inherit at most one result expression"); I did not take this further.
- Calc usages that redefine another calc usage, or are typed by a calc def that specializes another, combined with renamed inputs. The review confirmed `is_implied` on these forms; I did not trace port names through them.
- No code was changed and no part of the design was prototyped in `src/`.

## Appendix B: probe index

All under `evidence/design-probes/`.

- `scripts/calc_inputs.py`: `is_implied` and target per calc input. `scripts/shape_scan.py`: the five-shape scan. `scripts/dotted_uses.py`: reference uses of dotted values. `scripts/result_expr*.py`, `scripts/owned_members_views.py`: the `owned_members` quirk. `scripts/probe.sh`: check and generate for a probe folder (deletes nothing).
- `shape_scan/consumers.txt` (dc3, fusion-tea), `shape_scan/corpus_generating.txt`, `shape_scan/corpus_refusing.txt`, `shape_scan/dotted_uses.txt`, `shape_scan/fusion_check_main.txt`.
- `owned_members_views/`: the model and `views.txt` for the `owned_members` quirk. `owned_members_constraint/` (non-asserted constraint usage with its own bound input: builds, constraint excluded as unassessed) and `owned_members_assert/` (asserted: refused, `SI_OCCURRENCE_MISSING`): check outputs.
- `dotted_two_writers_def_usage/`, `dotted_two_writers_nested/`, `dotted_two_writers_reordered/`, `dotted_inner_block_outer/`, `dotted_outer_block_inner/`: model, `check.txt`, `generate.txt`, `exits.txt`, `values.txt` (generated packages not committed).

---

Next Step: after approval, `/_my_design_review` in a fresh session, then `/_my_plan`. File decision records only after approval; D2 and D4 are the likely candidates under `.project/adr/README.md`'s density bar.

## Integration decisions

2026-12-31, under delegated technical authority for the TEA program.

- Q1. Keep the refusal for unprefixed calc inputs whose written name and positional parameter disagree. Reordering the inputs by written name would report numbers that differ from SysIDE. Authors can express the intended association explicitly with `:>>`.
- Q1b. Apply the [fusion-tea correction](follow-ups/fusion-tea-byname-inputs.md) first. It works on the prior generator and preserves the numerical intent of the generated packages. Confirm the named bindings against the corrected generator before local adoption.
