# Design Review: No silent wrong numbers from five model shapes

**Design:** `.project/active/silent-wrong-numbers/design.md` (at `3ff05738`)
**Spec:** `.project/active/silent-wrong-numbers/spec.md`, with `spec-review.md` Resolutions (`[AGENT]` under the owner's delegation)
**Review File:** `.project/active/silent-wrong-numbers/design-review.md`
**Product lens:** `.project/active/silent-wrong-numbers/product-lens.md`, design block of 2026-10-28
**Probes for this review:** `evidence/design-review-probes/` (scripts in `scripts/`)
**Date:** 2026-10-28

---

## The Point

Five valid SysML shapes build a package whose number differs from what the model means, with `check` and `generate` both exiting 0 and no warning: a dotted override with an expression (`:>> inner.x = q * 2.0` gives 1.0 for 16), a count read from a redefined Integer default (2 cells for 3), a written-out membership list (`servers = (a, b)` gives 20 for 35), calc inputs written out of order without `:>>` (7 where SysIDE says -7), and a calc usage with its own result expression (run fails, or 2.0 for 3.0). The product's identity is that the generator rebuilds the math the model states as SysIDE parses it, or refuses by name (P-004, P-003, ADR 0004). The owner's words are "no silent wrong numbers" and "take on as much as you can". Each build-or-refuse choice in this item is `[AGENT]`, made under that delegation, and the owner can reverse it.

## Fundamental Assessment

**Concerns. The approach is right for four of the five shapes. One decision, D3 (the count reader), needs rework before plan.** The rest can proceed with the revisions listed below.

Why the approach is right: each shape is a value SysIDE already resolved that the generator either skips or reads in the wrong place. The design fixes each at the point where the value is read, reuses the existing value builder, deep pass, named-member index and refusal practice, and adds no new pass. I checked the code claims it rests on against `src/sysml_codegen/` and they hold (details under Dimension 1). The refusals it chooses are the cheap and safe side of each choice, and no decision builds a number a modeller did not write.

What has to change: D3 gives the count reader its own copy of two rules the value builder and deep pass already own. These are which writer wins in an occurrence (`_select_writer`, `elaborate.py:971-1011`) and which occurrence a dotted chain reaches (deep pass, `elaborate.py:1226-1235`). Only a test over existing fixtures holds the two copies equal. The product lens flagged this as the structural smell "the solution changes who owns an invariant without saying so" (lens design-F1). I agree it fired, and I escalate it here. The design does say "two copies of one rule" (Potential Risks). It does not say that it also re-derives dotted-chain targets a second way. It also does not weigh this against ADR 0009 ("resolutions are stored in a single authoritative mapping, not re-derived") or against ADR 0019, where the owner retired a copy that only a parity test held. Today's count bug is exactly what such drift produces: the package shows `cell_count` 3 and builds 2 cells. A fix that can reproduce that bug through a new route is not done.

**On the verdict rule.** `_my_design_review.md` says that a fired structural smell means stop at Stage 0 and recommend Rework. I recommend **Rework, limited to D3 and invariant 1**. The other decisions carry forward with the revisions below. I continued past Stage 0 for two reasons. The smell is confined to one decision, and its fix does not change the approach. The orchestrator also asked for specific checks (a)-(d) and for evidence on Q1 and Q2, which the design agent needs either way. If the owner wants the whole design reworked instead, that is the stricter reading of the rule.

---

## Dimensional Review

### 1. Spec Compliance

**Assessment:** Concerns

Every spec criterion has a design element, and the code claims hold. I checked the cited lines: the qualified-name filter (`expression_evidence.py:295`), the literal-only deep pass (`elaborate.py:1214`, write at `:1265`), the `AttributeUsage`-only writer list (`occurrence.py:1212-1216`), the per-owner filters in `_modeled_integer_bound` (`occurrence.py:775-822`), the value builder's slot-wide candidates and `_select_writer` (`elaborate.py:902-1011`), the calc port keyed and named by the member (`elaborate.py:1979-1984`) while metadata comes from the effective formal (`:1987`), schema field names from port names (`generation/modules.py:444-451`), port order by formal id (`project.py:179-182`), and that a declaration id is SysIDE's raw element id (`identity.py:70-87`). Line numbers are off by one or two in places, which does not matter.

The four checks I was asked to make:

- **(a) The `owned_members` claim holds, and it is wider than stated.** For an element that owns a result expression, SysIDE 0.8.4 returns that one expression twice (same element id) and leaves out the input parameters. The same happens in `owned_features` and `owned_elements`, not only `owned_members`. `inputs` still lists the input (`design-review-probes/owned_members_identity/identity.txt`). Other readers of these views exist: `extraction/extractor.py:114,160,201,460` and `elaborate.py:1545,1933`. I found no building route through them. A calc def with only a bare result expression is already refused for having no output, and D7 refuses the calc usage before its members are read. Constraint definitions and usages show the same quirk (`K`, `k2`). Constraint inputs are a spec non-goal, so this does not block anything. The design should say in one line that it relies on these routes being closed (lens design-F3).
- **(b) `is_implied` marks unprefixed calc inputs reliably in every form I tried.** It is true for in-order, reversed and typed inputs (`in b : Real = small`), for inputs on a calc def that specializes another, for a calc usage that redefines a calc usage in a specializing part def, and for the unprefixed member in a mixed usage. It is false for `:>>`, for `redefines` and for the explicit member in a mixed usage (`design-review-probes/implied_flags/flags.txt`, 11 usages). There is one gap in what D5 assumes. An unprefixed input past the end of the definition's parameters (`k5`'s `c`) has no redefinition at all. D5's pre-check does not see it, and it falls through to the existing `ELABORATION_BOUND_INPUT_FORMAL_MISSING` raise (`elaborate.py:2181-2190`). That is a refusal, but it is an invariant-error message, and it stops the run rather than being collected by `_diagnose`. I also found that a calc def can rename a parameter by position (`calc def Sub3 :> Sub { in c : Real; }` makes `c` redefine `Sub::a`). That shape is refused today anyway, because a specializing calc def with an inherited return has no extracted output (`design-review-probes/def_implied_rename/check.txt`).
- **(c) D3's precedence matches the value builder on paper, for the writer order.** The order is: exact usage writer, then any usage writer the occurrence's usage redefines, then the most specific definition writer. Two parts do not line up, and both come from having two copies. First, D3 finds dotted writers by walking ancestors in the half-built occurrence dict and matching part steps. The deep pass finds them with the path factory (`exact_path_from_relationship`) and `_resolve_semantic_reference(plural=True)`. These can disagree on chains through redefined parts, multi-valued parts or named members, and nothing but a fixture test would notice. Second, D3 says nothing about package-level writers (`occurrence.py:823-830` has a branch for them today) or about a bound attribute declared in an outer part rather than beside the collection. Both refuse today, and the design should say they still refuse.
- **(d) The membership exception (s7 form) cannot accept a list that disagrees with its subsetting parts or its count, for a list on the collection's own declaration.** The check needs two things: the referents equal the collection's named members, and the parent holds no unnamed copy. Together these imply that the list names exactly the subsetting parts and that they fill the count. A shorter list, a different list, a single part with a value, and a list of plain siblings all fail the equality. I found two gaps that are not on the declaration. A **package-level** list builds 20 for 35 today, and the design leaves it as an open question (`design-review-probes/membership_package`, lens design-F2). A **dotted** list, `:>> rack.servers = (a, b)`, also builds 20 for 35 today (`design-review-probes/membership_dotted`). D4 only looks at the declaration's value. D1 will send this dotted value to the deep pass, which will probably refuse it as "does not target an attribute node" (`elaborate.py:1244-1254`). I did not run that. Two smaller points: compare referents and members by slot, not by declaration, so that a redefined named member still matches. And say whether a duplicated referent, `(a, a, b)`, counts as one member or is refused.

Capture fidelity: the design carries the spec's `[INFERRED]` items as `[AGENT]` choices and says they can be reversed. The `d_shadow_dotted` referent (16/32) is kept. I found no item that was hardened silently.

### 2. Pattern Consistency

**Assessment:** Concerns

The refusals follow the repo's practice: a `SiteReason`, a case, a site-account row and a mutation, collected through `_diagnose` where the existing deep-override refusals already are (`elaborate.py:1236-1255`). The design does not mention one rule that applies. Any new read of a reviewed selector needs a row in `REVIEWED_ROWS` (`tests/conformance/test_expression_evidence_ownership.py:113`). D1's shared dotted predicate reads `chaining_features`, and the count reader's dotted matching would read it too. D3 departs from ADR 0009 and ADR 0019 (see the Fundamental Assessment).

### 3. Abstraction Quality

**Assessment:** Concerns

Most decisions add no abstraction. They change one reader each, which is the right size. D1 widens `_create_value_node` with an identity and a resolution scope, and widens the two pending records with a scope. That is the smallest change that keeps one value builder. But the design undercounts where `_create_value_node` reads the writer's identity. `declaration_id_for(writer)` is its first line (`elaborate.py:1029`). `_value_site` calls it again for a writer whose owner is not a part usage in an occurrence scope (`:1195`), which is the case for a dotted override in a part def. The computed node also takes `output_metadata.qualified_name` and `calc_def_qualified_name` from the writer (`:1111-1119`), and these come out empty or as the owner's name for a dotted writer. The plan needs the full list.

D3 is the abstraction problem. See Dimension 4.

### 4. Duplication Avoidance

**Assessment:** Fail

D3 creates two copies of writer precedence and two derivations of dotted targets. The design's reason for not sharing `_select_writer` is that it raises through elaborator sites, so site IDs would churn, and that it also selects calc usages. That reason argues against moving the whole method. It does not argue against sharing the rule. A smaller design that meets the same criteria:

1. Put the precedence in one pure function in `occurrence.py`. It takes the candidate writers and the occurrence facts (effective usage, type closure) and returns the tied set, without raising. `_select_writer` and the count reader both call it, and each raises its own reason. The site account does not change for `_select_writer`.
2. The count reader gets dotted chains from the same path factory the deep pass uses (`exact_path_from_relationship`). It does not match part steps by hand.
3. Replace "invariant 1 as a test over fixtures" with a check at run time. After the deep pass, for each occurrence whose collection count came from a referenced bound, compare the count used with the bound attribute's value node in that occurrence. If they differ, refuse by name. This turns any future drift into a refusal on every model, not only on fixtures. It is about fifteen lines and replaces a test that cannot see consumer models.

If the design agent finds point 1 or 2 impossible because the occurrence tree is only partly built at that moment, point 3 alone still removes the silent-number risk. The design should then record why it accepts two copies against ADR 0009.

### 5. Data Structure Clarity

**Assessment:** Pass

The new data is small and typed: an optional scope on `_PendingExpression` and `_PendingAlias` (`elaborate.py:312-316`, `:366-370`), an optional identity on `_create_value_node`, and one new `ElaborationCode`. Session-local UUIDv4 keys for dotted sites stay in the inventory and never enter the graph. I checked that `declaration_id_for` refuses non-v5 ids (`identity.py:83`), so a session-local key cannot leak into the graph by accident.

### 6. Route Safety

**Assessment:** Concerns

There are no routes in the web sense. Read here as "every path ends in the model's number or a named refusal", there are three fallbacks the design leaves open:

- Package-level membership lists and dotted membership lists, which build 20 for 35 today (Dimension 1 (d)). The design must give each an outcome, pinned by a case.
- An unprefixed calc input past the definition's last parameter. It ends in an invariant error, not a `_diagnose` refusal (Dimension 1 (b)). This is acceptable if the message is reworded to name the binding. It does not need its own mechanism.
- D5 says "all such inputs in a model are reported in one run". That holds only within elaboration's `_diagnose` collection. A model that also hits a raise elsewhere (for fusion-tea, `SI_RENDERING_COLLISION` in projection) still stops at the first raise. The design already says this for the fusion-tea fallback. The same applies to the promise in D5's message.

### 7. Bets & Decisions Integrity

**Assessment:** Concerns

The bets are honest, and each one says what fails if it is false. What I found when I checked them:

- **B1 holds** on 11 usages, including specialization and calc-usage redefinition (Dimension 1 (b)).
- **B3 holds for D2's first condition and for the direction of D2's second condition I could scan.** No generating corpus root has a dotted override whose target, as SysIDE resolves the chain, is a usage-level redefinition, and none has two dotted overrides with the same owner and chain (`design-review-probes/dotted_over_usage_writer/scan.txt`: 197 roots, 25 dotted, 0 hits). The scan catches the `dotted_outer_block_inner` shape. It does not catch the other direction (an outer block in a usage over an inner dotted override, `dotted_inner_block_outer`). That direction is still unscanned.
- **B4 is right, and it matters less than the design implies.** See Q1 below. For 4 of the 13 usages, both readings bind the same value.
- **Hidden bet, D2's second condition.** It refuses `dotted_outer_block_inner`, which builds the model's 4.0 correctly today (`design-probes/dotted_outer_block_inner/values.txt`). Q2 describes D2 as closing two wrong shapes and does not say that it also newly refuses one correct shape. That is acceptable (a refusal is never a wrong number, and the corpus has none of these), but the owner should know it when answering Q2.
- **Hidden bet, D1.** The design assumes that replacing an attribute node after value building is safe because every consumer resolves later, by key. That is true for pending aliases, pending expressions and calc bindings, which all come later in the fixed order. The design should state it as an invariant, so that the plan's test covers a dotted target that another attribute already aliases.
- **D3's rejected alternative** is weaker than it reads (Dimension 4).

### 8. Reader Comprehension

**Assessment:** Pass

The Core Concept states the idea plainly before the mechanism, and the per-shape list is easy to follow. Some labels are used without saying what they are: "s7" (the subsetting-plus-list form from the earlier double-count report), "the five cases" (the five `other_expression_site` refusal fixtures), "RG1-2"/"RG1-3", and `g2__*`. One clause each would fix this. None of it blocks understanding.

---

## Owner questions: evidence for Q1 and Q2

### Q1: keep the refusal for fusion-tea's unprefixed, renamed calc inputs?

**I agree with keeping the refusal, but the design's Q1 gets the cost wrong, and the owner should see the real cost.** I looked for evidence that would support not refusing. It does so only for a minority of the usages.

All 125 inputs are reorderings of the definition's own names, not names the definition lacks. Today the generator builds them by name, which is what the authors meant (the ledger says so). SysIDE reads them by position. Comparing, for each usage, what each formal would get under the two readings (`design-review-probes/fusion_readings/readings.txt`):

- **4 usages: both readings bind the same value.** These are the `heat_exchangers::evaluate` usages in `combinations_loop_brayton`, `component_alternatives`, `costed_loop_brayton` and `whole_plant_conversion`. Each swaps `pbli_available_in` and `divertor_available_in`, but both are bound to the same expression (`idle_branches.available`). There is no number at stake. Refusing these protects nothing.
- **9 usages: the readings disagree.** Today's packages give the by-name numbers, which differ from SysIDE's reading of the same text. These are today's silent wrong numbers by the product's definition, or the authors' intended numbers by theirs. A refusal is the only option that does not pick between them silently.

Which designs that pass `check` today would newly refuse, from a per-design check on this branch, where `src/` equals main (`design-review-probes/fusion_per_design/summary.txt`)? Six roots: `combinations`, `component_alternatives`, `costed_loop_brayton`, `whole_plant_conversion`, `generic_mfe` and `stellarator_09` (checked together with `generic_mfe`, whose `'MFE Power Plant'` it uses). `generic_ife`, `hif_ife` and `magnet_materials` have none of these usages and still pass. The six `aries_*` usages, including the 57-input `plant_ledger`, are in `aries_cs_transfer` and `aries_cs_integrated`. Those already refuse on main with `SI_RENDERING_COLLISION`, so nothing new is lost there. The design says "each would stop generating". In fact six of the nine design roots that check clean today would stop, and four of them stop only because of usages whose number cannot change.

The alternatives, and what each costs:

- **Keep the refusal (design, and my recommendation).** Six fusion-tea roots stop until their inputs get `:>>` (mechanical, 125 lines). No number moves silently. The real decision is sequencing: land the fusion-tea fix (a cross-repo follow-up adding `:>>`) before or together with this branch, so fusion-tea is not left broken.
- **Refuse only when the two readings bind different values.** The four same-value usages build, and their numbers are unchanged under either reading. This is about 15 lines (compare the two members' exact referents or literals, and refuse unless they are equal) plus one case. The newly refused roots drop to three or four (`combinations` through `plasma_chain`, `generic_mfe`, `stellarator_09`, and any root that instantiates `mfe_power_core::Divertor`, which I did not check). I do not recommend this. The model text is still ambiguous, the fix in the model is a one-token edit, and the rule adds a branch that serves only these four usages. It is the only version of "don't refuse" that the evidence supports.
- **Build by position (the spec's reversible alternative).** This silently changes the nine usages' numbers to readings the authors did not mean, three of them in designs that generate today. I do not recommend it.

### Q2: refuse two dotted overrides on one target, and a dotted override under or over a usage-level block override?

**Agree with refusing.** The corpus has none of these shapes (B3 scan above). Implementing outer-wins precedence would need a level for every writer, and no model needs it. The owner should know one thing the design does not say: D2 also refuses `dotted_outer_block_inner`, which builds the right number (4.0) today. That is the price of the simple rule. I would keep paying it rather than add precedence for a shape nobody writes.

---

## Issues by Severity

### Critical

- **C1. D3 re-derives writer precedence and dotted targets in a second place, held together only by a fixture test.** This is the fired lens smell (design-F1), and it is against ADR 0009 and the ADR 0019 precedent. Rework D3 as in Dimension 4: one pure precedence function, the shared path factory, and a run-time count-versus-value check that refuses on disagreement. - Duplication / Fundamental

### Major

- **M1. Package-level membership lists have no outcome.** `mp` builds 20 for 35 today. D4 must cover them, pinned by a case (lens design-F2). - Spec Compliance / Route Safety
- **M2. A dotted membership list (`:>> rack.servers = (a, b)`) builds 20 for 35 today, and D4 does not name it.** Give it an outcome (probably the deep pass's existing non-attribute refusal under D1), pinned by a case. - Spec Compliance
- **M3. Q1 gets the consumer cost wrong.** The real cost is six of the nine fusion-tea design roots that check clean today, four of them only because of same-value swaps. The six `aries_*` usages already refuse. Replace the Q1 facts with these, and add the sequencing question: does the fusion-tea `:>>` fix land before or with this branch? - Bets / Reader
- **M4. D2 newly refuses a shape that builds correctly today (`dotted_outer_block_inner`, 4.0).** Say so in D2 and Q2. The scan for the other direction (outer block over inner dotted) is still open. - Bets

### Minor

- **m1.** List every identity read in `_create_value_node` and `_value_site` that a dotted writer reaches (`elaborate.py:1029`, `:1195`, `:1111-1119`), not only the site lookup. - Abstraction
- **m2.** Add the `REVIEWED_ROWS` entry for the new `chaining_features` reads. - Pattern
- **m3.** An unprefixed input past the definition's last parameter ends in `ELABORATION_BOUND_INPUT_FORMAL_MISSING` as an invariant raise. Reword it to name the binding cause, or let D5's pre-check catch "implied input with no redefinition". Add `k5` from `implied_flags` as a case. - Route Safety
- **m4.** D4: compare referents to named members by slot, and say what `(a, a, b)` does. - Spec Compliance
- **m5.** Record in one line that the `owned_members` quirk also hits `owned_features`/`owned_elements`, and that constraint routes are left alone because constraint inputs are a non-goal (lens design-F3). - Bets
- **m6.** State D3's outcome for package-level writers and for a bound attribute declared outside the collection's owner (both refuse today). - Spec Compliance
- **m7.** State as an invariant that nothing reads a target attribute node between value building and the deep pass, and test a dotted target that another attribute aliases. - Bets
- **m8.** Say what "s7", "the five cases", "RG1-2/RG1-3" and `g2__*` are on first use. - Reader

---

## Recommendations

1. Rework D3 and invariant 1 as in Dimension 4 (C1). If sharing is impossible, at least add the run-time count-versus-value refusal, and record why two copies are accepted.
2. Give package-level and dotted membership lists an outcome, each pinned by a case (M1, M2).
3. Rewrite Q1 with the per-design facts and the sequencing question, and add D2's newly refused correct shape to Q2 (M3, M4).
4. Fold the minor items into the design's Implementation Notes. None of them needs a new mechanism.

## Product-lens dispositions (design stage)

- **design-F1 (smell fired, D3):** escalated, and controls this review's verdict. Disposition: C1.
- **design-F2 (package-level membership):** accepted, confirmed by probe. Disposition: M1.
- **design-F3 (`owned_members` reader):** accepted as a one-line record (m5). No guard is needed, because D7 closes the only calc route and constraint inputs are a non-goal.
- **design-F4 (which fusion-tea designs generate):** done in this review. Results under Q1 and M3.

## What I did not check

- Native SysIDE or TEAx values for any new probe except the two membership probes (TEAx, 20.0 each). The "model means 35" for those is by hand, the same as the spec's reproducer.
- Whether D1's deep pass actually refuses a dotted membership list. That code does not exist yet, and I reasoned from `elaborate.py:1244-1254`.
- The outer-block-over-inner-dotted direction of D2's second condition in the corpus.
- Whether any fusion-tea root instantiates `mfe_power_core::Divertor`, so whether `divheat` adds a further newly refused root. I did not run fusion-tea `generate`, only `check`, per design root, on this branch (where `src/` is identical to main).
- KerML's text on implied redefinition of parameters by position. I relied on SysIDE's behaviour.
- The documentation and agentic-mbse guidance lists in the design's Implementation Notes.
- I did not prototype any decision in `src/`.

---

## Resolutions

Resolved 2026-10-28 by the orchestrating session under the owner's delegation. Each is `[AGENT]`; the owner can reverse it.

- **[C1]** Accepted. The writer precedence lives in one pure function that `_select_writer` and the count reader both call, and the count reader reaches dotted targets through the shared path factory the deep pass uses. With one owner there is no second copy to hold equal, so the fixture parity test (invariant 1) is dropped. Add a run-time refusal only if the redesign leaves a route where the count and the bound attribute's value can still come from different writers; say which.
- **[M1, M2]** Package-level and dotted membership lists are refused with the same code and message as other lists, each with a case. Do not widen the s7 exception.
- **[M3]** Rewrite Q1 with the per-design facts (6 of 9 clean roots newly refuse; 4 usages bind the same value either way; the `aries_*` usages already refuse on main). The refusal stays (orchestrator lean; the question is with the owner). Refuse-only-when-readings-differ is out, because the model fix is one token per input and the rule would serve 4 usages. The sequencing of fusion-tea's `:>>` fix is the owner's question.
- **[M4]** Accepted. State that D2 newly refuses `dotted_outer_block_inner`, which builds the correct 4.0 today, and that the other scan direction must run before implementation ends.
- **[m1-m8]** Accepted as written in the review.

---

**Overall:** Rework, limited to D3 and invariant 1. The other decisions carry forward with M1-M4 and the minor items as revisions.
**Next Steps:** Once resolutions are recorded, return to the design-agent session (or re-run `/_my_design`) and point it at this review. The reviewer does not edit the design. Q1 and Q2 go to the owner with the evidence above.

---

## Re-review (D3), 2026-10-28

**Design:** `design.md` at `daf42a59`. **Scope:** only what C1 and the Rework covered: the revised D3 (one shared precedence function, dotted chains through the path factory, D2's conflict rule inside the function), the run-time count check, and invariant 1. I also say briefly whether M1-M4 and m1-m8 were applied. The rest of the review stands and was not redone.

**Updated verdict: Revise. The Rework is resolved, with one Major left (R1) to fix in the design before plan.** The revised D3 has one owner for writer precedence, takes dotted chains from the same path factory the deep pass uses, and drops the fixture parity test. The run-time check is the right size for the one route the design says is still derived twice. But the design claims "no valid model reaches it", and a valid model does.

### What I checked against the code

- **The shared function can be pure and live in `occurrence.py`.** Everything it needs is already there: `_most_specific_definition` (`occurrence.py:686-690`, `:693`), `semantic_owner` and `SysideAdapter.is_instance`, and the slot index's `redefines` (`occurrence.py:547`). It does not need `_value_site`, which is elaborator-side (`elaborate.py:1191-1197`). D2's "usage-level redefinition" test reduces to "the writer is not the slot's root declaration and its owner is a part usage", which can be computed from the parser alone.
- **`_select_writer` keeps its behaviour and its sites** if it calls the function with no dotted writers and keeps its own raise (`elaborate.py:1013-1024`). It is also called for calc usages (`elaborate.py:1308`), and the same holds there.
- **Dotted chains through `exact_path_from_relationship` (`extraction/binding_source.py:210`) and `relationship_has_path` (`:273`) are already a reviewed row** (`_relationship_segments`, `tests/conformance/test_expression_evidence_ownership.py:113-125`). This is correct, and m2 is satisfied.
- **The run-time check fits the existing machinery.** Elaboration collects diagnostics and raises them together at the end of `run()` in strict mode (`elaborate.py:787-799`). `SI_INTERNAL_DEFECT` exists (`diagnostics.py:37`). The site account already has a class for internal invariants (178 rows in `tests/expectations/refusal_cases/site_account.csv`). The check is about fifteen lines and needs two elaborator-side maps, not graph fields. That is not overengineering for what it guards.

### Remaining issues

- **R1 (Major). A valid model reaches the count check, so it is not an internal invariant.** The count reader matches the factory path's part segments by slot against the collection's parent path. The deep pass instead resolves the chain with `_resolve_semantic_reference(plural=True)`, and that reaches **named members** of the collection the chain names. On this branch (where `src/` equals main), `part rack : Rack { :>> servers.x = 5.0; }`, with `part a : Server :> servers` beside `servers`, sets both `rack.a.x` and `rack.servers[0].x` to 5.0 (`design-review-probes/dotted_through_named_member`). The count form of the same model is `:>> packs.cell_count = 3`, with `part a : Pack :> packs` (`design-review-probes/dotted_count_through_named_member`; today it builds 2 cells per pack, total 4, where the model means 3 cells per pack, total 6). Under the revised D3, the deep pass would put the dotted writer on `rack.a.cell_count`. The count reader would not match `rack.a`, whose step slot is `a`, not `packs`. So the check would refuse a valid model with "SI_INTERNAL_DEFECT: the generator disagrees with itself". This is not a silent number, but it is a false claim in the design. The account row and mutation witness the design plans would be wrong, and the modeller would get a message that blames the generator for a model that is fine. The fix is small. When matching a path segment, also accept an occurrence whose `member_of_slot` is the segment's slot (`ExactOccurrence.member_of_slot`, set at `occurrence.py:1323-1348`). Add `dotted_count_through_named_member` as an accepted fixture (3 cells per pack, total 6). Keep the check as the backstop for what is left. If the design agent cannot make the match agree, the alternative is to refuse dotted count chains through a collection that has named members, with a named reason and a case. Either way, the design should say that the check is reachable only through a generator defect, and why.
- **R2 (Minor). Say where the scope filter lives.** Today the value builder filters candidates by scope before `_select_writer` (`elaborate.py:956-967`, using `_scopes_for_owner`, `:858`). The count reader runs on the half-built occurrence dict and cannot call that. If the shared function takes the whole slot list and applies the filter itself (usage writer owned by the occurrence's usage or by one it redefines; definition writer in the type closure), the filter has one owner. If each caller filters, that is a second copy. The count check would catch the copies disagreeing, but only as `SI_INTERNAL_DEFECT`. One sentence in D3 settles it. I recommend the function filtering.
- **R3 (Minor). Keep a real model refusal from also showing a defect.** If the deep pass diagnoses a dotted count writer (for example `OVERRIDE_TARGET_MISSING`, `elaborate.py:1236-1245`, which collects and continues), the target's value node keeps the base writer. The count check then also reports `SI_INTERNAL_DEFECT` beside the real refusal. The check should skip a (scope, slot) the deep pass already diagnosed.

### M1-M4 and m1-m8

- **Applied as resolved:** M1 and M2 (D4's package-level and dotted bullets; the dotted check runs before the deep pass), M3 (Q1 rewritten with the per-design facts, plus Q1b on sequencing), M4 (D2, B3, Q2 and Potential Risks), m1 (every identity read listed with its line), m2, m3 (D5's pre-check covers an input past the last formal, with a message), m4, m6 (D3 "Unchanged outcomes"), m7 (B6 and invariant 8), m8 (the labels line under Related Artifacts).
- **Not applied: m5.** The Research Findings and B5 still describe only `owned_members`. They do not say that `owned_features` and `owned_elements` show the same quirk, or that constraint routes are left alone because constraint inputs are a spec non-goal. One line each, in the design.

### What I did not check in this pass

- I did not run TEAx on `dotted_through_named_member` (I read its generated input values). For `dotted_count_through_named_member`, the 3-cells-per-pack, total-6 meaning is by hand.
- The revised D3 is not implemented, so R1 is reasoned from the design text and today's deep-pass behaviour, not observed.
- I did not re-read the design sections outside D3, M1-M4 and m1-m8, and I did not review the spec corrections in `2dda85df`.

**Overall (after re-review):** Revise. Fix R1 in the design (named-member matching in the count reader plus a case, or a named refusal), and add R2, R3 and m5 as one-line notes. No further review round is needed for these if the design agent records how each was applied.

### Re-review resolutions (orchestrator, 2026-10-28)

R1 resolved by the first fix (the count reader also matches `member_of_slot`; `dotted_count_through_named_member` becomes an accepted fixture; the check stays as backstop). R2, R3 and m5 accepted. Applied in `design.md` at `be9c1fdd`. Verified by reading the diff against `307d7b30`: each of R1, R2, R3 and m5 is present in D3, B5, Implementation Notes, Potential Risks, Validation Approach and spec correction 6. No third review: the fixes are small and checkable from the text. R1 is design text only and is proven at implementation by its fixture.
