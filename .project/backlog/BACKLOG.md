# Product Backlog

**Updated:** 2027-01-02

Current work and independently justified follow-ons. Owner-originated rulings retain their source authority; agent proposals remain challengeable. Historical closed work is available through Git and durable registers.

## Active Work

No active implementation items. ELABORATE-FIRST and PR-readiness cleanup are closed; their bounded certification and historical authority are recorded in [CURRENT_WORK](../CURRENT_WORK.md).

## Capabilities and Diagnostics

### [CONSTRAINT-READS-BOUND-INPUT] Same-part calculation inputs — resolved 2027-01-02 `[AGENT]`

The [dc3 U5 case](../research/20261231-calculation-coverage.md#a-constraint-checks-the-calculation-input-it-names) now generates for an explicit attribute or calculation output bound to the named input. Preserve existing refusal for an independently adjustable literal or absent source.

### [RETURN-RESULT-ARITHMETIC] Named result as an operand — resolved 2027-01-02 `[AGENT]`

Reproduced dc3 U7 and ES-011. The [return type lookup](../research/20261231-calculation-coverage.md#arithmetic-on-a-named-return) now checks the resolved output declaration before following library redefinitions. Named return and output attribute both build. Live and snapshot evaluation agree on four outputs at two supply levels.

### [INDEXED-ELEMENT-EXPRESSION-SUPPORT] Valid indexed element references — unscheduled `[AGENT]`

SysIDE preserves an authored index; codegen currently refuses before graph construction with `SI_INDEXED_SOURCE_UNSUPPORTED`. Adding execution semantics needs a separate scoped capability. Earlier agent filings proposed P1 and P3; they are consolidated here without assigning an owner priority. Sources: parser Phase-4 design D5/D7/D8 (Git history), `tests/fixtures/indexed_expression_source/model.sysml`, and `tests/conformance/test_expression_evidence_integrity.py`.

### [OUTPUT-ALIAS-DUPLICATE-SOURCE-SILENCE] Multiple aliases for one source — resolved 2027-01-01 `[AGENT]`

Keep one file per producer because the runtime uses the canonical channel as its key. Both `check` and `generate` warn once per channel with the selected filename and every other distinct candidate. All names remain in `graph.output_aliases`. Live and snapshot coverage in `tests/conformance/test_output_alias_notice.py`.

### [POSITIONAL-FORMAL-REDEFINITION] Improve skipped-formal diagnostics — resolved by `silent-wrong-numbers` (2026-10-28)

**Premise corrected, most of it done (silent-wrong-numbers, 2026-10-28).** The premise below ("current elaboration follows parser redefinition identity") was not true for calc inputs on main: a calc port took the member's own name, so `in b = small; in a = big;` was wired by name (7) while SysIDE binds by position (-7), and a rename crashed at run. Constraint inputs did follow the parser. On the branch every calc input binds the parameter SysIDE resolves and the port takes that parameter's name (`_collect_bound_members`, `src/sysml_codegen/elaboration/elaborate.py`). The positional variants are refused with `SI_BINDING_AMBIGUOUS`, every such input in one run:
- an unprefixed input whose name differs from the parameter at its position, including the original skipped-defaulted-parameter shape (`in pi : Real default 3.0; in b : Real;` used as `{ in b = small; }`, which main refused as `SI_RENDERING_COLLISION` "distinct inputs render to one parameter name"; probe `.project/active/silent-wrong-numbers/evidence/phase8-probes/skipped_default/`): the message names the parameter SysIDE binds, `in a = small;` to bind by position and `in :>> b = small;` to bind by name (`elaboration_calc_input_name_not_formal`; cases `calc-input-formal__name_not_formal__{reversed, renamed, fewer}`; `tests/conformance/test_calc_input_name_message.py`);
- an input past the last parameter: names the definition's parameter count and `in :>> <parameter> = ...;` or removing it (`elaboration_calc_input_past_last_formal`; case `calc-input-formal__past_last_formal`);
- two inputs on one parameter (`in :>> b = small; in a = big;`): names the parameter and both inputs, but also names the parameter left unbound and its form (below) (`elaboration_calc_input_formal_repeated`; cases `calc-input-formal__repeated_formal`, `calc-input-formal__name_not_formal__mixed`).

**Closed.** The repeated-parameter message now also names each parameter no input binds and the form for it: `in :>> b = small; in a = big;` gives "No input binds PM::Sub::a. Bind each parameter once, by name: `in :>> a = big;`", and `in a = big; in :>> a = small;` gives "No input binds PM2::Sub::b … `in :>> b = ...;`" (no input there is named `b`). Pinned by `tests/conformance/test_calc_input_name_message.py::test_repeated_formal_names_the_unbound_parameter`. Every positional variant's message now names the cause, the parameter and the form. The rest of this entry is the original.

Current elaboration follows parser redefinition identity. The August 21 filing's name-matching/positional-codegen premise is superseded; it does not establish a binding defect. A clearer refusal should identify the skipped formal and corrective declaration order. Customer examples and the original four sites remain in the August 21 backlog revision and `models/stellarator_migration_ledger.md` in fusion-tea; `tests/fixtures/modeled_default_fidelity/PROVENANCE.md` records parser positional behavior.

**Observed at `6190f996` (2026-10-22, agentic-mbse generated-results-guidance Phase R; no ruling).** Unprefixed calc-usage inputs written in a different order from the definition are wired by declared name, not by position. In `calc def Sub { in a : Real; in b : Real; return r : Real = a - b; }` used as `calc diff : Sub { in b = small; in a = big; }` with `big = 10.0`, `small = 3.0`, `check` and `generate` exit 0, the package wires `a ← big`, `b ← small` and returns `diff.r` = 7.0; native SysIDE 0.8.4 binds by position and gives −7.0. The by-name control (`in :>> b = small; in :>> a = big;`) gives 7.0 on both routes. This differs from this row's "current elaboration follows parser redefinition identity". Which reading the generator should follow is the owner's call (RG-1). Reproducer: agentic-mbse `b27427da:.project/active/generated-results-guidance/evidence/probes/positional_reversed/model.sysml` (control `positional_byname`), results in `evidence/risk1-reruns.md` there. The earlier agentic-mbse draft finding (same case at `b5663c07`, generated 7, native −7) is filed here: agentic-mbse `.project/completed/20261018_positional-binding-check/evidence/upstream-codegen-finding.md`.

- **[SCALAR-FUNCTION-VOCABULARY] Implemented 2026-12-31** in the scalar-functions pair with agentic-mbse 258fa41f. See [supported expressions](../../docs/architecture/modeling-assumptions.md#supported-operators). Exact standard RealFunctions declarations only. The historical fusion-tea revert rows do not describe equivalent current behavior. DT Fusion Power requires bypass and profile integration. Lifecycle Calendar superseded Levelized Replacement Cost. Keep those models unchanged.

- **[DEEP-QUALIFIED-OUTPUT-WIRING] Wire a deep qualified reference to its concrete calculation output — P2 `[AGENT]`.** The authored shape is `measurement_system::station::array::sensor::core::metric_value` in `tests/fixtures/deep_cross_scope_probe/design.sysml`. The current contract is `SI_OCCURRENCE_MISSING` because no producer exists in the consumer domain, with no captured snapshot. Transition A2 owns that refusal. Implement exact producer wiring as a separate capability; do not restore the removed globally-sole substitution. On 2026-12-31 the SysIDE 0.8.4 live probe found a FeatureReferenceExpression and its Membership with only the output declaration as referent. The six syntax names give no resolved usage identities. The refusal now explains how to write a dotted path. The two-producer execution test in `tests/execution/test_deep_producer_teax.py` returns 13 and 28 with the dotted spelling. Keep this open for parser evidence of each qualified member.

### [CALC-USAGE-BINDING-LOST-WITH-RESULT-EXPRESSION] A calc usage with its own result expression also loses its input binding — resolved by `silent-wrong-numbers` (2026-10-28)

**Resolved.** A calc usage that owns its own result expression is refused before its inputs are read, with `SI_EXPRESSION_SOURCE_UNSUPPORTED` / `elaboration_calc_usage_result_expression`; the message says to put the expression in a calc def and type the usage by it (`_refuse_own_result_expression`, `src/sysml_codegen/elaboration/elaborate.py`). This answers RG1-3. The five `…__other_expression_site` cases that generated now record that refusal, and `calc-usage-result__bare_result__other_expression_site` loses its `loss` block; new case `calc-usage-result__own_result_expression`. The control `calc-usage-result__no_bare_result__other_expression_site` is unchanged. The cause was confirmed in design review: SysIDE 0.8.4 lists an element's own result expression twice in `owned_members` (also `owned_features` and `owned_elements`) and leaves out its inputs; it is filed as `[SYSIDE-RESULT-EXPRESSION-MEMBER-VIEW]`. No other building route reads inputs from that view on such an element (`.project/active/silent-wrong-numbers/design.md`, B5). The original entry follows.

Found in Item 2a P4. In `calc m : Twice { in v = x; v * 3.0 }` the generator ignores the usage's result expression (RG1-3, a candidate refusal for the owner) and also drops the `in v = x` binding: `v` becomes a `library_default` entry point with a null default, and `x` gets no entry point. The same usage without the result expression binds `v` to `x`. Pinned by case `calc-usage-result__bare_result__other_expression_site` (model `tests/fixtures/refusal_cases/`; stored answer `tests/expectations/refusal_cases/cases/`), whose `contract_parameter` and `entry_point` seams record today's output, so a fix fails that case visibly and its answer is re-captured; control `calc-usage-result__no_bare_result__other_expression_site`. Suspected cause, not confirmed: `_collect_bound_members` (`src/sysml_codegen/elaboration/elaborate.py`) iterates `getattr(usage, "owned_members", None) or ()`, and on this usage that iteration yields the operator expression twice and never the `in v` member, while `.collect()` yields both; the `or ()` truth test may consume SysIDE's lazy iterator. Recorded rather than fixed in Item 2a because the fix changes generated output, which is outside that item's scope. If the owner accepts RG1-3's refusal, this shape stops generating, and the defect remains for any other path that reads `owned_members` the same way. Source: `c381fb00:.project/active/subset-profile-conformance/rg1-recommendations.md` RG1-3.

**Re-run at `6190f996` (2026-10-22, agentic-mbse generated-results-guidance Phase R).** The case model still passes `check` and `generate` (exit 0). Running the package once with its own inputs fails before any module runs: `ValidationError … fx__site__m__v  Input should be a valid number [input_value=None]`. So at the model's own values the loss is loud at run time, not a wrong number. Not checked: what a modeller gets after filling in `fx__site__m__v` by hand. Native SysIDE evaluates the usage's result expression to 3.0; the definition's body with the usage as scope gives 2.0. Reproducer: agentic-mbse `b27427da:.project/active/generated-results-guidance/evidence/probes/result_expression/`, results in `evidence/risk1-reruns.md` there.

### [CALC-DEF-KEYWORD-MEMBER-STUB] Calc members named with a Python keyword — resolved 2026-12-31

The declaration and the reference use the same identifier sanitizer. The generated calc with intermediate `if` returns 5 for input 2 in teax.

Original report follows.

RG1-8. In `calc def C { in v : Real; attribute 'if' : Real = 2.0 * v; return r : Real = 'if' + 1.0; }`, `r` compiles to a `MANUAL_REQUIRED` stub with cause `compile_reference_unresolved`. The extractor registers the member through `core.qualified_names.sanitize_name`, which suffixes reserved words (`if_`), while the renderer resolves the reference through `expression_compiler._sanitize_name`, which does not (`if`), so the lookup misses. A leading digit (`'1x'`) behaves the same. Pinned by codegen-home case `calc-def-output-stub__python_keyword_member` (stored stub cause and a `calc_compilability` seam reading `manual_required`), so a fix shows as a changed stub list and seam; control `calc-def-output-stub__compiled_control`. This is the divergence [SANITIZER-MERGE] records as deliberate, and it shows that the two sanitizers do not match by construction for calc def members with reserved-word names. The stub fails safe, so acceptance does not change; Item 2a recorded it as a defect rather than fixing it because a fix changes generated output. It also shadows the renderer's not-Python check (`render_calc_expression`), which no model reaches while this mismatch stands (`tests/expectations/refusal_cases/mutations.json`, unwitnessed). Source: `c381fb00:.project/active/subset-profile-conformance/rg1-recommendations.md` RG1-8.

### [REGISTRY-CALC-DEF-SIMPLE-NAME-DEDUP] Two library calculations with one simple name — resolved 2026-12-31

Deduplicate on qualified module type. With x = 2, alternating references to LibA, LibB and LibA return 4, 6 and 4. The former registry missed LibB.

Original report follows.

**Confirmed at `6190f996` (2026-10-22, agentic-mbse generated-results-guidance Phase R).** Model: packages `LibA` and `LibB` each declare `calc def Twice { in v : Real; return r : Real = <2.0 or 3.0> * v; }`, and `part def Site { attribute x : Real = 1.0; calc a : LibA::Twice { in v = x; } calc b : LibB::Twice { in v = x; } }` with `part site : Site;`. `check` and `generate` exit 0 ("Generated module registry with 2 modules"). Both `modules/liba/twice.py` and `modules/libb/twice.py` are written and `pipelines/pipeline.yaml` names both `liba.TwiceModule` and `libb.TwiceModule`, but `__init__.py` imports and registers only `liba.TwiceModule`. Running the package fails: `PipelineValidationError: Module type 'libb.TwiceModule' is not registered`. Native SysIDE gives `a.r` 2.0 and `b.r` 3.0. So the loss is not silent: the package builds and then cannot run. Reproducer: agentic-mbse `b27427da:.project/active/generated-results-guidance/evidence/probes/calc_def_simple_name/model.sysml`, results in `evidence/risk1-reruns.md` there. A fix changes what the generator builds, so it waits on the owner's RG-1 call.

Filed as unconfirmed (read from the code in Item 2a P6, not reproduced then): `_registry_class_entries` (`src/sysml_codegen/generation/registry.py:155`) keeps one registry entry per `calc_def_name`, the calc def's simple name (`seen_names`), so two calc defs named `Twice` in different packages may both generate a module while the registry lists one `TwiceModule` class. Probing it was not in Item 2a's scope (the orchestrator's ruling on Phase 6, 2026-10-19), so no case pins it. Source: `c381fb00:.project/active/subset-profile-conformance/plan.md` § Phase 6 Completion, "Other findings".

### [SI-TYPE-INVALID-MESSAGE-PRINTS-QN-OBJECT] Name the usage in typing errors — resolved 2027-01-01

Use the source spelling, including its SysML namespace separators. The licensed untyped and subsetting-only cases now name `fx::Site::c` and `fx::Site::c2`. Use the local name if there is no qualified name, then `<unnamed>`. The code, reason, refusal decision and source line are unchanged. See `tests/conformance/refusal_cases/test_check_matches_stored_answers.py`.

### [ITEM-OWNED-PART-REFUSED] Identify unsupported ownership at the nested part — resolved 2027-01-01

[RG1-12](../research/20261231-calculation-coverage.md) keeps the refusal. A rack declared inside an item cannot acquire its own package identity. Report `SI_PART_OWNER_UNSUPPORTED` with the part and owner names and the part's location before constructing an invalid occurrence. An item definition can trigger this even when unused. The graph still checks for missing package metadata on decoded records. The source cases cover item definitions and item usages on all three public routes in `tests/integration/test_part_ownership.py`.

### [ATTRIBUTE-MULTIPLICITY-DEFAULT-COUNT] A part count read from a redefined Integer default builds the default count — resolved by `silent-wrong-numbers` (2026-10-28)

**Resolved.** A count read from an attribute now comes from the same writer as the attribute's value, chosen by the shared writer rule (`writer_precedence`, `src/sysml_codegen/elaboration/occurrence.py`): a part usage's override, then a specializing definition's, then the default, with or without the `attribute` keyword. A dotted override of the count is read too. Two override writers with no order between them are refused (`SI_REDEFINITION_INVALID` / `occurrence_count_writers_incomparable`, case `count-writers__two_dotted_writers`), and a check after the deep pass refuses any count whose writer differs from the attribute's value node (`SI_INTERNAL_DEFECT` / `elaboration_count_writer_disagrees`, unit test `tests/unit/test_elaboration_occurrence.py::test_count_check_refuses_when_recorded_writer_differs`). This answers RG1-2. Real TEAx: `tests/execution/test_default_count_teax.py` (3 cells and 9.6 for the usage form, 3 cells for the definition form). `g2__usage_override_of_referenced_bound` now builds 3 racks. The agentic-mbse guidance update this entry asks for is written out in `.project/active/silent-wrong-numbers/follow-ups/agentic-mbse-guidance.md` § 1, applied in dd080326 (`[SWN-CROSS-REPO-FOLLOW-UPS]`). The original entry follows.

In `part def Pack { attribute cell_count : Integer default := 2; part cells : Cell[cell_count]; }`, redefining the count to 3 in a usage (`part pack : Pack { :>> cell_count = 3; }`) or in a specializing part def (`part def BigPack :> Pack { :>> cell_count = 3; }`, used by `part pack : BigPack;`) passes `check` with exit 0, and `generate` exits 0 with no warning but writes only `pack__cells[0]` and `pack__cells[1]`. The same model with `Cell[3]` writes three. So the generator silently builds the wrong number of parts. Reproduction: agentic-mbse `.project/completed/20261022_retire-subset-profile/evidence/guidance-examples/m_attr` and `m_attr_spec`, control `m_ok`; re-run 2026-10-21 at sysml-codegen `4e037a88`. Cause not investigated. No case under `tests/fixtures/refusal_cases/` pins it. A fix changes what the generator accepts or how it builds (refuse the shape, or build the redefined count), so it waits on the owner's RG-1 call.

**Re-run at `6190f996` (2026-10-22, agentic-mbse generated-results-guidance Phase R): confirmed.** Both forms pass `check` and `generate` (exit 0) and build 2 cells; native SysIDE gives `cell_count` 3 in scope `pack` (and in scope `BigPack` for the specializing form). With `Cell { capacity = 3.2; }` and `total = sum(cells.capacity)`, the package returns `pack.total` 6.4 where the model means 9.6. Reproducers: agentic-mbse `b27427da:.project/active/generated-results-guidance/evidence/probes/default_count_usage/` and `default_count_spec/`, results in `evidence/risk1-reruns.md` there.

**When this lands, update agentic-mbse guidance.** The warning "If you give it a default instead (`default := 2`) and redefine it later …" under limit 2, "Part multiplicities are exact", in `project_templates/MODELING_GUIDE.md.template` ("Three Structures the Code Generator Refuses") and `skills/sysml-conventions/SKILL.md` (same heading). Remove it if the generator builds the redefined count; restate it as a refusal if the generator refuses the shape.

### [REPEATED-ROLLUP-REGISTRY-COLLISION] Repeated subassemblies with computed rollups — integrated 2026-12-31

The [implementation audit](../completed/20261230_repeated-rollup-collision/audit.md) covers the shared class per module type and separate wiring per occurrence. The distinct-parent collision is recorded below.

### [REPEATED-ROLLUP-SHAPE-ALIAS-LIMIT] Resolved 2026-12-31

Two first copies can share an immediate parent name, including when a subtype changes a repeated part's leaf count. Retain existing imports where possible. On a remaining aggregation collision use the full module path with segment lengths. This keeps the import independent of registry order even when names contain underscores. Preflight and emission both use `_alias_entries`. The final refusal still protects unrelated colliding classes. See `tests/execution/test_repeated_rollup_teax.py` for the original `divnamed` and `specialized` cases, per-copy values and perturbations.

### [NESTED-OVERRIDE-LEAKS-TO-SIBLING] A value override inside one part's child group also changes the same group in a sibling part of the same type — resolved by `repeated-rollup-collision` (2026-10-26)

**Resolved.** Cause: `OccurrenceIndex.occurrences_for_declaration` (`src/sysml_codegen/elaboration/occurrence.py`) returned every occurrence in the declaration's redefinition-family slot, so anything owned by a redefining part usage (a value, a deeper chain, a new attribute, a constraint) reached every other copy of the redefined part. It now keeps only occurrences whose effective declaration is that declaration or redefines it (design D9; native SysIDE agrees, `.project/completed/20261230_repeated-rollup-collision/evidence/leak-investigation/report.md`). `leak_rollup` now computes `a` 30.0, `b` 60.0, total 90.0 in real TEAx. Tests: `tests/conformance/test_sibling_override_leak.py` over `tests/fixtures/repeated_rollup/leak_rollup` and `tests/fixtures/sibling_override_leak/`, and `tests/execution/test_repeated_rollup_teax.py`. Three named-subset cases the leak had refused now build and show `[NAMED-SUBSET-DOUBLE-COUNT]`. The original entry follows.

In `Top { part a : Sub; part b : Sub { part :>> leaf[3] { :>> capital_cost = 20.0; } } }` with `Sub { part leaf : Leaf[3]; }` and `Leaf { :>> capital_cost default 10.0; }`, `generate` exits 0 and writes `P__top__a__leaf[0..2]__capital_cost` = 20.0 as well as `b`'s; `a`'s should be 10.0. Reproduced on the stock generator at `e6c20bca` by the orchestrator. Cause not investigated; it is upstream of the registry (the values are wrong in `inputs/`). Native SysIDE not checked. Reproducer: `.project/completed/20261230_repeated-rollup-collision/repro/sibling_leak/`. Not fixed in `repeated-rollup-collision`, whose tests use one value per copy and so cannot see it.

**Widened by the `repeated-rollup-collision` audit (2026-10-26, should-fix 1).** The leak is now reachable in the rollup shape that item opened, as a silent wrong number. With `Sub` summing its three leaves (`Leaf` 10.0), `Top { part a : Sub; part b : Sub { part :>> leaf[3] { :>> capital_cost = 20.0; } } }` was refused on `e6c20bca` (`REGISTRY_CLASS_NAME_COLLISION`); on the branch it generates and real TEAx gives `a` = 60.0 (should be 30.0), `b` = 60.0, total 120.0 (should be 90.0). It is also reachable through a specializing part definition, not only a nested usage override: `part def Sub20 :> Sub { part :>> leaf[3] { :>> capital_cost = 20.0; } }` with `b : Sub20` gives 120.0 on the branch (refused on base), and base gives the same wrong 120.0 for the non-rollup version of that case. The wrong values are already in `inputs/m_params.json` (`P__top__a__leaf[0..2]__capital_cost` = 20.0), so the cause is upstream of the registry. Impact: a dc3 model with one rack variant set by a nested value override would cost silently wrong, where before it could not be built. Audit models, copied from the audit scratch folder: `.project/completed/20261230_repeated-rollup-collision/repro/leak_rollup`, `leak_array`, `leak_array_norollup`.

### [NAMED-SUBSET-DOUBLE-COUNT] A named subset (`server_1 :> servers`) is built as an extra copy beside the indexed ones — resolved by `named-subset-members` (2026-10-26)

**Resolved.** A part usage that subsets another user part usage is now one member of it (option A, `[AGENT]` recommended, ratified by owner 2026-10-26). Membership is read once by slot in `build_occurrence_index` (`src/sysml_codegen/elaboration/occurrence.py`, `_read_named_membership`), so a redefinition of a member stays a member. A collection builds only the copies its count leaves over, numbered from zero, and each named member is also filed under the collection's slot, so `sum(servers.power)` reaches every member once. Shapes the generator cannot count are refused by name (`occurrence_named_members_exceed_count`, `occurrence_named_member_form`, `occurrence_named_member_not_sibling`, `occurrence_named_member_collection_owns_features`); they are listed as product limits in `docs/architecture/modeling-assumptions.md` § 6. The six `candidate-es-008` cases now build 4 PSUs with per-copy values, pinned by `attr_value` seams. Real TEAx: `tests/execution/test_named_subset_members_teax.py` (25, 35, 35, 25, 25, 25; base gives 20 in each). dc3 is unchanged (`.project/completed/20261230_named-subset-members/evidence/corpus-receipt.md`). Two limits are filed: `[NAMED-MEMBER-FOREIGN-COLLECTION]` and `[NAMED-MEMBER-COLLECTION-VALUES]`. The original entry follows.


In `Rack { part servers : Server[2]; }`, a usage `part rack_1 : Rack :> racks { part server_1 : Server :> servers { ... } part server_2 : Server :> servers { ... } }` gets four servers in a `Server[2]`: `servers[0]`, `servers[1]`, `server_1` and `server_2`. The named racks do the same one level up: `racks[0]` and `racks[1]` are built beside `rack_1` and `rack_2`. The named copies carry the overrides and the indexed copies keep the definition defaults, so a rollup over `servers` or `racks` would count every server twice. Whether SysML counts `server_1 :> servers` as one of the two `servers` was not checked against native SysIDE. A single named subset with one override (`candidate-es-008__one_subset_redefines__part_usage`) already built this way before the leak fix. Before the fix its one 0.95 override also leaked into 11 of its 12 PSU copies; after it, only `rack_1.server_1` holds 0.95 (`.project/completed/20261230_repeated-rollup-collision/evidence/corpus-receipt.md`).

Three cases were refused only because of `[NESTED-OVERRIDE-LEAKS-TO-SIBLING]` (`SI_REDEFINITION_INVALID`, `elaboration_value_writers_incomparable`) and now build with this double count: `candidate-es-008__nested_named_subset__part_usage`, `..._single_rack` and `candidate-es-008__sibling_subsets_redefine__part_usage` (models `tests/fixtures/refusal_cases/`, stored answers `tests/expectations/refusal_cases/cases/`). Their stored answers pin today's output with `attr_value` seams on `fx::Psu::efficiency` and on each override: for example the nested case holds eight default PSU efficiencies (0.9) beside the four overridden ones (0.95), for a model with four servers. A fix shows as a changed answer. In the sibling case each `rack_n` holds one unindexed `servers` copy (from `part :>> servers { ... }` with no multiplicity) beside the indexed `racks[0..1].servers[0..1]`; not investigated. Source: `.project/completed/20261230_repeated-rollup-collision/evidence/leak-investigation/report.md`.

### [REDEFINITION-DROPS-COUNT] A part redefinition that does not restate its count builds one copy — resolved by `named-subset-members` (2026-10-26)

**Resolved.** A part usage with no multiplicity now takes the one it redefines, with its `ordered` and `nonunique` flags (SysML Part 1 7.6.3; `_stated_multiplicity`, `_is_ordered`, `_is_nonunique` in `src/sysml_codegen/elaboration/occurrence.py`). s8 sums 30.0 in real TEAx. `part-multiplicity__redefinition_drops_bounds__expanded_part_usage` builds `servers[0..1]`; `g1__redefinition_drops_ordered_bounds` is refused as ordered; a redefinition of two parts with different counts that states none is refused (`occurrence_multiplicity_inherited_ambiguous`, case `part-multiplicity__inherited_ambiguous__expanded_part_usage`). This answers RG1-1 and closes the `g1-redefinition-drops-bounds` silent-loss family. The original entry follows.


`part :>> servers { :>> power = 15.0; }` inside a part whose inherited `servers : Server[2]` builds one `servers` copy, so `sum(servers.power)` gives 15 where SysML implies 30. Cause: `_multiplicity_indices` reads only the usage's own multiplicity and returns one unindexed copy when none is written (`elaboration/occurrence.py:833-835`). Evidence: `.project/completed/20261230_repeated-rollup-collision/evidence/double-count/report.md`, shape s8.

### [NAMED-MEMBER-FOREIGN-COLLECTION] A named subset of a collection owned by another part or package is refused — limit, unscheduled, owner Reid Westwood `[AGENT]` (filed 2026-10-26, named-subset-members design D6)

`part def Hall { part spare : Server :> rack::servers; }`, or reusing a package part by subsetting it (`part def Site { part facility :> ac_facility; }`), is refused `occurrence_named_member_not_sibling`. The generator cannot place the part into a collection that belongs to another parent, and building it beside that collection would add a part outside the collection's count and its sums. Two `candidate-es-009` cases that built and read `facility.area` correctly before are refused for this reason (owner informed 2026-10-26); the working form is to type the part by a definition (`part facility : Fac;`). Supporting it means placing a member into another parent's population. Cases: `named-member__not_sibling__part_usage`, the four `candidate-es-009__*subsetting*` cases.

### [NAMED-MEMBER-COLLECTION-VALUES] Values written in a collection's own body are refused when it has named members — limit, unscheduled, owner Reid Westwood `[AGENT]` (filed 2026-10-26, named-subset-members design D7)

`servers : Server[2] { :>> power = 12.0; }` with `server_1 :> servers` beside it, including when the write sits in a specializing definition's `part :>> servers { ... }`, is refused `occurrence_named_member_collection_owns_features`. KerML gives `server_1` the collection's values, but the generator attaches a write only to occurrences of the declaration that owns it, so the unnamed copy would get 12.0 and `server_1` would not (r11 would sum 22 where KerML gives 24). Supporting it means carrying a collection's own writes to its named members. Cases: `named-member__collection_owns_features__part_usage`, `…__specializing_def`.

### [MEMBERSHIP-LIST-IGNORED] A written-out membership list for a collection is ignored — resolved by `silent-wrong-numbers` (2026-10-28)

**Rechecked 1 January 2027.** Require a flat list of references. The old check accepted an extra literal or altered expression if the referenced part names still matched. See the [regression tests](../../tests/conformance/test_membership_values.py).

**Resolved by refusal.** A membership list (`part :>> servers = (a, b);`, also at package level, as a single value and as a dotted override) is refused with `SI_MULTIPLICITY_UNSUPPORTED` / `elaboration_membership_list_unread` unless it restates the subsetting: every listed part is a named member of the collection, each listed once, and no unnamed copy is left over (`_check_membership_lists`, `src/sysml_codegen/elaboration/elaborate.py`). The message names the form to write, `part a : Server :> servers { ... }`. s7 with the subsetting restated still builds 35 (`membership_list/list_with_subsets`, `tests/execution/test_named_subset_members_teax.py`). Cases `membership-list__*` (7). The list itself is still not read; reading it is not needed while the subsetting carries membership. The original entry follows.

`part :>> servers = (server_1, server_2);` collapses to one `servers` copy with the default, so `sum(servers.power)` gives 10; native SysIDE gives 35. Checked 2026-10-26 (`named-subset-members` audit and round 2): at `ed736479` s7 gives 10, as above. On that branch s7 gives 35.0, but only because `server_1` and `server_2` also subset `servers`, which makes them its two members; the list itself is still not read. A list of parts that do not subset the collection (`part :>> servers = (a, b);` with `a` 15 and `b` 20) gives 20.0 on the branch (two default copies) and 10.0 at `ed736479`, where the model means 35, so the list-only form is still a silent wrong number. This is the form SysIDE's docs recommend for stating membership (`agentic-mbse/docs/syside/examples/unit_evaluation.md:129`). Either read the list or refuse it. Evidence: `.project/completed/20261230_repeated-rollup-collision/evidence/double-count/report.md`, shape s7.

### [STUDY-VERIFY-ARITHMETIC] `study verify` and `study indicators` refuse constraints that use `+`, `-`, `/` or `^` — resolved (2026-12-31)

**Resolved.** Both tools follow binary `+ - * / ** ^`, unary signs and unit annotations. `study indicators` traces every occurrence in order. `study verify` computes from literals, declared inputs and independent oracle channels. It names the constraint on division by zero, fractional powers of negative bases, overflow and nonfinite intermediate values. `tests/study/test_predicate_operands.py` covers the nested maximum used for battery duration, repeated operands, missing evidence and invalid arithmetic.

The original report mentions `sum`. The generator expands it in upstream calculations (`elaboration/project.py`). A predicate uses the resulting scalar through its published binding. The executable constraint profile blocks direct function calls in predicates (`_walk_value` in agentic-mbse's `sysml/executable_profile.py`).

**Original report** (dc3 U11, filed 2026-10-27 in `765e2e42` with Reid Westwood's approval)

`evaluate_operand` (`src/sysml_codegen/study/verify.py:189-191`) evaluates literals, bound features and binary `*` only; any other operator raises `VerifyError("unsupported arithmetic operator ...")`. `operand_leaves` (`src/sysml_codegen/study/indicators.py:470-474`) admits only `*` and the comparison/`and` nodes, so `study indicators` refuses the same constraints. The generator itself accepts `+ - * / ** ^` and `sum`, so a model that generates and runs cannot have its verdicts re-derived. Observed at `7fd206f8` and unchanged at `cc6ac4d0`. dc3 case: the bus-fit checks (`+`) and the battery-duration validity checks (`-`, `/`, `^`, one per design, e.g. `ac_battery_duration_validity`); `study verify` writes no summary and `study indicators` refuses every axis declaration ("unsupported nested operator '/'"). dc3's workaround was a native oracle spot check (13 cases, 219 channels bit-identical) recorded as a deviation: dc3 `exploration/ac_dc_baseline/studies/20261026-cost-optimal-sizing-r2/record.md` § 13, `.project/active/toolkit-upstream-findings.md` U11. Fix: evaluate the full generator arithmetic vocabulary (and nested operators in indicators) from declared inputs and oracle channels, with the same independence rule; division by zero and a negative base under a fractional power should refuse with the constraint id.

### [DOTTED-OVERRIDE-EXPRESSION-DROPPED] A dotted override with a non-literal right-hand side is dropped, and the package uses the base value — resolved by `silent-wrong-numbers` (2026-10-28)

**Resolved.** A dotted override with any right-hand side now replaces the target's value node, and the expression is resolved in the dotted feature's own scope (`h` for `:>> inner.x = q * 2.0`), not inside the nested part (`_apply_dotted_redefinitions`, `src/sysml_codegen/elaboration/elaborate.py`; predicate `is_dotted_value_redefinition`, `extraction/binding_source.py`). Real TEAx: `tests/execution/test_dotted_override_teax.py` (16 tests; `nest_expr` 16/32, `nest_neg` -5/-10; dotted equals block where no name is shadowed; `d_shadow_dotted` 16/32 against `d_shadow_block` 200/400 where one is). Two overrides of one target with no order between them are refused (`SI_REDEFINITION_INVALID` / `elaboration_deep_override_writers_incomparable`, cases `deep-override__two_dotted_writers__*`, `deep-override__dotted_under_outer_block`, `deep-override__block_under_outer_dotted`). `tests/conformance/test_redefinition_forms.py` runs without its `xfail`. The agentic-mbse guidance update is written out in `.project/active/silent-wrong-numbers/follow-ups/agentic-mbse-guidance.md` § 2, applied in dd080326. The original entry follows.

In `part def Host { attribute q : Real = 8.0; part inner : Inner; calc t : Twice { in v = inner.x; } }` with `Inner { attribute x : Real default 1.0; }`, the usage `part h : Host { :>> inner.x = q * 2.0; }` passes `check` and `generate` (exit 0, no warning), and the package's input `h__inner__x` is 1.0, not 16.0. `:>> inner.x = -5.0` is dropped the same way (a negative number is an operator node). `:>> inner.x = 5.0` is kept, and so is the block form `part :>> inner { :>> x = q * 2.0; }`. Cause: a dotted redefinition has no qualified name, so the value builder skips it (`elaboration/elaborate.py:908`) and only the deep-literal pass reads it, which skips non-literal nodes (`:1211-1214`). Either carry the expression or refuse the model; which is the owner's call. Evidence: agentic-mbse `.project/execution/evidence/redef-forms-20261024/nested/` and `independent/` (`xnest_*` cases). Pinned as an expected failure in `tests/conformance/test_redefinition_forms.py`; when this is fixed, update agentic-mbse `docs/patterns/semantic-operators.md`, `MODELING_GUIDE.md.template` and `skills/sysml-conventions/SKILL.md` ("Value overrides").

### [SILENT-LOSSES-UNREPORTED] String defaults and descriptive values — resolved 2026-12-31

String defaults at the calculation boundary are refused by name, including text parseable as a number. Descriptive String occurrences and their aliases emit a warning. See [String values](../../docs/architecture/modeling-assumptions.md#string-values).

Original report follows.

**Narrowed by `silent-wrong-numbers` (2026-10-28) to String values.** The second half of the original entry, a calc usage's own result expression, is now refused (`[CALC-USAGE-BINDING-LOST-WITH-RESULT-EXPRESSION]`, resolved). With it, the three further places the retired agentic-mbse copy reported as `omitted` (an unresolved conditional branch, an indexed reference, an unsupported callable) no longer generate anywhere: their one remaining generating site was that result expression, and the five `…__other_expression_site` cases now refuse. What is left is String values, which wait on the owner's RG-2 ruling.

A String attribute value stays an attribute node in the instance graph but never reaches the generated inputs (cases `string-value-omission__string_value__*`), and a calc def input with a String default that the usage leaves unbound becomes a `str` entry point with a `null` default (`candidate-es-010-refusal__string_library_default__unbound_input`); `docs/architecture/modeling-assumptions.md` § 10 has the detail. Until 2026-10-21 agentic-mbse's copy of the generator rules reported this as `omitted` (`e268357f:src/agentic_mbse/sysml/subset_profile_rules.toml:224`); that copy is retired (agentic-mbse ADR 0004), so nothing reports it now except agentic-mbse L6's `L6_DESIGN_ATTR_UNEXTRACTABLE`, which covers only attributes under `designs/`. Whether to report it (a `check` warning, guidance lines, or a refusal) is the owner's call, the open RG-2 question (`c381fb00:.project/active/subset-profile-conformance/rg2-string-policy.md`).

**Re-run at `6190f996` (2026-10-22, agentic-mbse generated-results-guidance Phase R; flagged only, RG-2).** Still dropped. `string-value-omission__string_value__attribute_value__read_by_attribute` passes `check` and `generate`; no channel, input or file in the package holds `fuel_unit`, `label` or `"liter"`; the package runs. Native SysIDE gives `gen.label` = `"liter"`. Reproducer: agentic-mbse `b27427da:.project/active/generated-results-guidance/evidence/probes/string_dropped`, results in `evidence/risk1-reruns.md` there.

### [DOTTED-LITERAL-OVER-ALIAS] Resolved 2026-12-31

In a nested part with an attribute defaulting to a sibling value 9, writing 5 by dotted redefinition still let the consumer read 9. The old literal shortcut updated the number but left the alias queued for resolution. Rebuild the affected node when it replaces an alias. Graph validation also rejects a literal and alias on the same attribute. The two [execution fixtures](../../tests/execution/test_dotted_override_teax.py) now produce 10 for twice the new value, where the dotted form previously produced 18. A control occurrence still reads its own source. This covers one loss mechanism in the general check below.

### [UNREAD-VALUES-CHECK] A general check that every value the model writes is read into the package or refused by name — in progress, owner Codex `[AGENT]` (filed 2026-10-28, `silent-wrong-numbers` close)

The [port comparison](../research/20261231-calculation-coverage.md#check-each-calculation-and-constraint-input) now checks active inputs per occurrence. Each calculation also has to match the inputs extracted from its definition.

The [live comparison](../research/20261231-calculation-coverage.md#apply-the-comparison-before-accepting-a-graph) now blocks generation and snapshot capture for missing or inconsistent feature values and predicate evidence. One unnamed attribute that previously vanished now refuses. The [reverse check](../research/20261231-calculation-coverage.md#check-each-effective-attribute-occurrence) now requires one effective writer per valued attribute target. A shared omission upstream of the source and graph inventories can still evade both checks.

The source pass now checks effective attribute writers, calculation inputs, active scalar and unresolved binding connectors and scalar value cardinality. Regenerate older snapshots from source to apply the connector check. See [the measured limits](../research/20261231-calculation-coverage.md). Admitted constraint occurrences now check formal writers, defaults, inline operands and predicate identity. Generation now re-reads all projected JSON defaults and pipeline wires before sealing. Before sealing, generation also checks parameter schemas, ordinary wrapper inputs, multi-output fields and the registry bindings for module types and custom schemas. The check now covers the constraint schemas, predicate assembly, per-occurrence evaluation and report. The completed projection is reconciled against typed ports and output aliases, including the selected dependency closure. Generation checks the wrapper call and newly written implementation against the compiled steps and results. The live attribute report records superseded writes, direct readers and uninstantiated part attributes. Dotted target sets are checked against occurrence scopes. The [selected report](../research/20261231-calculation-coverage.md#trace-a-selection) now accounts for projected attributes, aliases and input bindings. The [calculation input report](../research/20261231-calculation-coverage.md#calculation-input-sources) identifies superseded usage inputs and effective formals. The [membership report](../research/20261231-calculation-coverage.md#membership-lists) covers matched, superseded and inactive part lists. The [default inventory](../research/20261231-calculation-coverage.md#defaults-on-calculation-definitions) covers uninstantiated and overridden calculation defaults. Numeric input conversion now refuses integers that would round. The [constraint input inventory](../research/20261231-calculation-coverage.md#constraint-inputs) covers unused defaults and repeated inline operands. The [local name check](../research/20261231-calculation-coverage.md#calculation-local-names) stops two declarations from becoming the same local variable. Direct self-references now count as cycles. Compiler correctness and the semantics of retained implementations remain open.

[Explicit calculation specialization](../research/20261231-calculation-coverage.md#explicit-calculation-specialization) is refused because inherited outputs and defaults can disappear from the owned-member projection. Support requires resolving redefinitions by position as well as name.

The [calculation member report](../research/20261231-calculation-coverage.md#calculation-members) follows references from outputs to formal inputs, identifies unused intermediates and links unread input bindings to checks using the same source. This covers extracted members only. The direct member check below covers the loaded feature index.

The [source check](../research/20261231-calculation-coverage.md#check-the-authored-calculation-before-compilation) reconciles direct member identities, names, port directions and value expressions with the feature index before compilation. The upstream parse and inherited bodies remain outside this comparison.

Every silent wrong number `silent-wrong-numbers` fixed had the same form: the model wrote a value (a dotted override's expression, a count's override, a membership list, a calc usage's own result expression, an input's position) and the generator built a package that did not read it, with exit 0. Each shape was fixed on its own. A general check would catch the next one: after elaboration, every value-carrying element in the model is either read into the instance graph or named in a refusal, and anything else fails `check`. It was kept out of that item because it touches the whole extraction route and is item-sized on its own (`.project/active/silent-wrong-numbers/spec.md`, Non-Goals). Scope decided in [the coverage decision](../research/20261231-calculation-coverage.md). Attached attributes are checked at the graph boundary, including the winning writer and payload. Effective calculation inputs and modeled defaults are checked against actual ports. The [source value comparison](../research/20261231-calculation-coverage.md#reconcile-feature-values) now accounts for loaded FeatureValue relationships, including structured attributes in unused parts and omissions in behaviors. It reports unresolved sources independently. The [result comparison](../research/20261231-calculation-coverage.md#reconcile-result-expressions) joins result memberships and admitted predicate expressions to live occurrences. Sealed evidence routes, complete parser coverage and proof of manual implementations remain open.

### [SYSIDE-RESULT-EXPRESSION-MEMBER-VIEW] SysIDE lists an element's own result expression twice in its member views and leaves out its inputs — finding, unscheduled `[AGENT]` (filed 2026-10-28, `silent-wrong-numbers` design review)

For an element that owns a result expression, SysIDE 0.8.4 returns that expression twice (same element id) from `owned_members`, `owned_features` and `owned_elements`, and leaves out the element's input parameters; `inputs` still lists them. This is what dropped `in v = x` from `calc m : Twice { in v = x; v * 3.0 }` on main. Probes: `.project/active/silent-wrong-numbers/evidence/design-probes/owned_members_views/views.txt` and `evidence/design-review-probes/owned_members_identity/identity.txt`. Today no building route reads inputs from these views on such an element: the calc usage route is refused first (`[CALC-USAGE-BINDING-LOST-WITH-RESULT-EXPRESSION]`), an inline asserted constraint with its own bound input is refused (`SI_OCCURRENCE_MISSING`), and constraint routes were left alone because constraint inputs were that item's non-goal. Other readers of these views: `extraction/extractor.py:114,160,201,460`, `elaboration/elaborate.py:1545,1933` (line numbers at `cc6ac4d0`). If a later change admits a result expression on a calc usage, or reads constraint inputs from these views, read inputs from `inputs` instead. Not checked: other SysIDE versions, and whether it is reported upstream.

### [SWN-CROSS-REPO-FOLLOW-UPS] agentic-mbse guidance corrections and fusion-tea's `:>>` inputs after `silent-wrong-numbers` — implemented locally 2026-12-31 `[AGENT]` (filed 2026-10-28, `silent-wrong-numbers` close)

The original instructions are in `.project/active/silent-wrong-numbers/follow-ups/`. Agentic-mbse dd080326 updated the guidance. Fusion-tea b33a0c5ec named all 125 inputs. See the separate repositories for verification.
- **agentic-mbse** (`agentic-mbse-guidance.md`): each passage that teaches the old behaviour, quoted, with the text it should say. The count paragraph (`project_templates/MODELING_GUIDE.md.template:109`, `skills/sysml-conventions/SKILL.md:134`, `docs/patterns/adr002-calculations.md:165`, `docs/patterns/mbse-concepts.md:205-215`); value overrides (`MODELING_GUIDE.md.template:235`, `SKILL.md:302`, `docs/patterns/semantic-operators.md:135-159`, `docs/patterns/plant-idiom.md:335`); calc input order (`MODELING_GUIDE.md.template:233`, `SKILL.md:199,300`, `docs/patterns/semantic-hazards.md` "The two execution routes disagree"); a new membership-list bullet in `docs/patterns/adr002-calculations.md`, "Named members of a collection". Apply after the merge.
- **fusion-tea** (`fusion-tea-byname-inputs.md`, `.patch`, `.txt`): `:>>` in front of 125 calc inputs in 9 files, against `f96ad312c`. Without it five design folders stop at `check` on this branch. With it, on main and on the branch, every folder gives main's exit and every package main's bytes. The patch followed the local merge.

### [SYSIDE-SINGLE-SCOPE-NATIVE-VALUES] SysIDE's one-scope evaluation misses outer redefinitions and unit annotations, so a SysIDE-backed native comparison is not general today — finding, unscheduled `[AGENT]` (filed 2026-10-22, agentic-mbse generated-results-guidance Phase 1)

Anyone building a native-versus-generated comparison on `syside.Compiler().evaluate_feature(feature, scope=<one element>)` (SysIDE 0.8.4) gets false differences on correct packages in two shapes, both of which the generator handles as the model means:
- **Redefinitions not written on the scope element itself.** A value redefined in the scope usage's type, reached through a re-typing two levels out (`outer.middle.inner.tripled`: native 3.0 with the effective usage `HotMiddle::inner` as scope, generated 21.0, meaning 21.0; SysIDE gives 21.0 only with the type `HotInner` as scope). And a calc usage inside a part that redefines one of its inputs (`rack_2 :> racks { :>> capacity = 4.0; }` containing `calc d : Double { in x = capacity; }`: native 4.0 with the calc usage as scope, generated 8.0, meaning 8.0; with `rack_2` as scope SysIDE returns a diagnostic). No single scope gives the right value in the second shape.
- **Unit annotations.** SysIDE returns no value for any expression that reaches `2.0 [kg]` (`Operator '[' is not model-level evaluable`). With `experimental_quantities=True` it converts to SI base units (`500.0 [g]` → 0.5) while the generator keeps the number as written (500.0).
- Related, from the same run: every generated output port is typed `float`, so a Boolean output is written `1.0` against SysIDE's `True`.

What held in the same run: the effective usage (`OccurrenceRecord.effective_usage_id`) is the right scope and bound for a redefinition written on that usage (dc3's `part :>> electrical { … }` shape), and every value SysIDE gets wrong because of a part multiplicity can be marked from the instance graph. Not checked: whether the generator's redefinition data could mark the two failing shapes as not comparable. Evidence: agentic-mbse `e582f6bb:.project/active/generated-results-guidance/spike/derisk/RESULTS.md` (models, probe and output beside it). Whether to build a comparison anyway, and how, is open with the owner.

### [SUBSET-SCREEN-SNAPSHOT-CARRIAGE] — retired 2026-10-21, moot

Out, because the subset screen it would have carried in snapshots was removed from `check` by owner decision on 2026-10-21 (agentic-mbse retire-subset-profile), so there is nothing left to carry.

### [DIAGNOSTIC-PROVENANCE-BY-CONSTRUCTION] Internal-defect diagnostic totality — separate follow-up

The parser predecessor closed by owner direction with its historical `Needs Work` audit preserved. Model-caused reference/location fixes shipped; independently complete internal-defect provenance remains separate. Source: parser-close/shipment Git records, product-lens final dispositions, and `.project/adr/0004-derive-occurrences-from-exact-evidence-or-refuse.md`.

## Retained Model and Assurance Work

### [GAP-CLOSE] Historical PR-wave evidence — unscheduled reconciliation

[INHERITED: historical GAP-CLOSE epic and independent audit, Git references below] Local scope is certified and F1 runtime normalization was verified closed in merged TEAx `fa0e06a` on 2026-07-20. The July full-suite PR-wave evidence gap remains unreconciled. The epic (`a082db22a120f5fa420312f96881a59b71166cd5:.project/backlog/epic_gap_close.md`) retains the July evidence record: the normalized-runtime behavior is closed, while pre-fix regression evidence and the full-suite wave gate remain unreconciled. The July audit also refuted the pushed companion whitespace claim; the independent audit (`a082db22a120f5fa420312f96881a59b71166cd5:.project/backlog/epic_gap_close_audit_independent.md`) describes its July 18 candidate. Today's passing tests do not retroactively certify that wave.

### [SOURCE-IDENTITY-LIFECYCLE-ASSURANCE] Complete 35-coordinate evidence — unscheduled `[AGENT]`

The [source-identity reconciliation](../reference/source-identity-reconciliation.md) records the surviving requirement grades and per-coordinate bounds. All 29 cell keys have controls, but full 35-coordinate lifecycle evidence and LC-SI-23 remain PARTIAL. Separately scope any further assurance work against those recorded gaps, preserving the owner's descoped joined-study/lineage obligations. ELABORATE-FIRST closed for independently certified bounded delivery on 2026-10-10; this entry does not reopen its implementation.

### [SNAPSHOT-CODEC-AND-DUP-CONSOLIDATION] Digest-sensitive consolidations deferred from REPO-CLEANUP Move C — P3, unowned (filed 2026-08-25)

Move C deleted the dead lanes; three *duplication* findings from the same inventory (`aa35f06fb6b3bacfd42c7763a07a4ee4fdaafa57:.project/research/20260820-201945_line-count-anatomy-and-salvageability.md` §5) are consolidations whose cost is a digest or byte change, so they were filed rather than done:

- The hand-written snapshot codec (`snapshot/instance_graph.py`, ~550 collapsible lines in the August inventory) — the original proposal was dataclass→Pydantic with union discriminators and a graph-version bump. Current snapshots are v6; re-derive migration scope and the tracked fixture set before scheduling.
- The two ExpressionIR→Python numeric compilers (`calc_compat_renderer.py`, `predicate_compiler.py`) differ mainly in spacing — consolidating changes emitted bytes, so it rides with a deliberate baseline re-capture, not a cleanup pass.
- The canonical-JSON encoder copies (three byte-identical of six) sit on sealed-digest paths (contracts, snapshot, catalog); consolidate only with the byte-identity gate run per encoder.

Judged no-change, recorded here so it is not re-proposed: the error-subclass constructors (`extraction/errors.py`, `elaboration/occurrence.py` and friends) and the `_collect_unbound_{constraint,calculation}_formals` pair look like boilerplate but carry different payloads per site; collapsing them means a dispatch shim, and the owner ruling is qualitative simplicity — deletion over shims.

### [CATF-CRYO-HEAT-LEAK-COEFFICIENT] Magnet static heat-leak coefficient ~3–6 orders high; authored CATF design point is gate-infeasible — P1, unowned (filed at owner direction, 2026-08-13)

**The defect (measured, Item 5 finding 6-D; figures corrected 2026-08-13 — see below):** `heat_leak = magnet_volume * 0.05 // MW` (`library/analyses/thermal_loads.sysml:59`) puts **116.72 MW** of static heat leak into a **20 K** system — `magnet_volume = 2334.47 m³ × 0.05`. That is **69.5%** of the **167.92 MW** cryogenic-temperature load, which the refrigeration term then amplifies by **`300/(20 × 0.3)` = 50×** into `cooling_power = 8396.054399837172 MW`, **5.43× the plant's gross electric output of 1546.723690193402 MW**. Net electric power is therefore negative at the authored inputs. Real cryostats see kilowatt-scale static leak, so the coefficient reads as W/m³ or kW/m³ written as MW/m³.

> **Correction, recorded.** This entry was filed carrying "~38 MW into a 4.5 K system, ~×220
> amplification". Those figures came from a hand estimate in Item 5's STOP report that assumed
> a 4.5 K magnet system. The model says `operating_temp = 20 [K]`
> (`designs/catf_mfe/magnets.sysml:66`). The corrected figures above are **re-derived from
> model source and shown to reproduce the executed value bit-exactly** by
> `.project/completed/20260813_catf-constraint-policy-acceptance/cryo_derivation.py`, which is runnable and
> self-checking. The conclusion is unchanged and the headline numbers (8396 MW vs 1547 MW,
> 5.43×) were always right; only the internal breakdown moved.

The identical number reproduces on untouched `catf_mfe_d5` — it was always true and always invisible, because d5 executes zero gates. The first execution of the derivative's asserted gates (CONSTRAINT-SEMANTICS Item 5) caught it: the epic's founding failure mode, demonstrated and closed by the same item.

**Why P1, not P3 — the prioritization insight [AGENT] (ratified by owner, 2026-08-13):** a design search run against the uncorrected cryo model rejects essentially everything near the authored regime. The corrected coefficient is a **prerequisite for design search being useful**, not merely honest — so this should be scheduled soon after the CONSTRAINT-SEMANTICS epic lands, ahead of any real CATF study campaign.

**Scope of the fix (separately authorized per the 6-D ruling; NOT inside Item 5):**
- First decision is the fix's **home**, made in daylight with its own provenance: the derivative's copy of the library (frozen twins untouched; physics diverges deliberately; PROVENANCE records it) vs the upstream shared library (frozen-twin territory; needs its own ruling).
- A physically defensible replacement coefficient is a **modeling decision** — owner or domain-source signed, never agent-invented (same rule as tolerances).
- Re-run Item 5 Phase 6 acceptance under the corrected model; derive feasibility headlines and SC-5 candidate labeling from the resulting model arithmetic.

**Evidence home:** Item 5's verification record, source-derived arithmetic, and the 6-D ruling are retained at `62a07e5c870158672eb100f1cba73adfe4c9df28:.project/completed/20260813_catf-constraint-policy-acceptance/`. The acceptance record states the authored point is gate-infeasible under the model as authored. [AGENT] The same derivation includes about 51.20 MW of nuclear heating at cryogenic temperature; at 50× refrigeration power, removing static heat leak alone still leaves about 2,560 MW of cooling demand. A corrected coefficient therefore requires fresh feasibility assessment rather than assuming the headline becomes feasible.

---

### [CALCDEF-GATE-IMPLEMENTATION] Implement calculation-definition constraint gates — P1, unowned, awaiting owner authorization (filed at owner direction, 2026-08-13)

**What it is:** the production implementation of the capability CONSTRAINT-SEMANTICS Item 6 designed. One asserted constraint owned by a calculation definition expands into one concrete check per calculation occurrence, with usage-level coverage and occurrence-level results joined through exact graph identity. Today the usage is classified `non_reaching / owner_kind_unattachable` with error severity; an asserted gate halts generation with `SI_CONSTRAINT_UNATTACHED`. Evidence: `tests/unit/test_constraint_usage_record_mint.py::test_asserted_gate_owned_by_a_calc_def_halts_naming_the_missing_attachment` and `src/sysml_codegen/elaboration/graph.py`.

**Authorization status `[OWNER 2026-08-13]`:** **not authorized in the CONSTRAINT-SEMANTICS epic.** The owner ruled at Item 6's close that this is a separate, later decision. It is unowned and unscheduled. It competes for the next slot with `[CATF-CRYO-HEAT-LEAK-COEFFICIENT]` (P1). **No agent may start it without a new owner ruling.**

**Historical estimate `[AGENT]`:** 7–9 working days, cross-repository (codegen + TEAx); re-estimate against the delivered architecture before scheduling.

**Historical design:** `be8d3dd:.project/completed/20260813_calcdef-constraint-gate-design/implementation-item.md` — file-level scope, dependency pins, phase order, and customer-shaped acceptance tests, revised against three rounds of independent design review (F1–F8). Its companions are `spec.md`, `design.md`, `design-review.md`, and `probes/findings.md` in the same archived folder. The spec's production-acceptance boxes are deliberately still open: they are this item's, not Item 6's. [AGENT] Reconcile the proposed graph-v4/catalog-4 migration against today's v6 snapshots and catalog 3.0.0 before implementation.

**Historical unit-lane prerequisite — SATISFIED:** constraint-formal and computed-attribute unit metadata landed at **`62a07e5c870158672eb100f1cba73adfe4c9df28`**. Evidence bundle: `62a07e5c870158672eb100f1cba73adfe4c9df28:.project/completed/20260813_unit-lane-port-metadata/verification.md`. Owner authorization remains required; the historical dependency pins need refresh against the current repositories.

**Carried guards and consequences:**

- **SC8 — re-derive, never reuse.** A future snapshot migration must derive its own then-current tracked path set from Git and prove equality against that. Item 8's 23 paths and the older 15-path subset are dated evidence, not durable scope.
- **TEAx re-vendor.** The archived design proposes **catalog 4.0.0** and coordinated TEAx consumer changes. Its `5b70ae9` baseline is historical; the October cleanup execution used TEAx `8d877460ac4f6f264561d916e40c1708adb13397`. Refresh producer/consumer compatibility and immutable dependency pins when shaping this capability.
- **R5 joint delivery is declined.** Folding Item 8's unit-lane work into this implementation was ruled out and executed as ruled — Item 8 shipped standalone. The option text survives in `design.md` as a decision record only; **reviving it requires a new owner ruling**, not an agent reading the recorded option.
- **When this lands, update agentic-mbse guidance (added 2026-10-22).** Limit 1, "An `assert constraint` goes on a part, not inside a calculation", is stated in `project_templates/MODELING_GUIDE.md.template` and `skills/sysml-conventions/SKILL.md` (both under "Three Structures the Code Generator Refuses"), in `docs/patterns/syntax-reference.md` ("No `assert constraint` inside a calc def") and `docs/patterns/semantic-operators.md` (two places), and pointed to from `skills/design-model/SKILL.md` and `project_templates/MODELING_PROCESS.md.template`. Narrow or remove it to match what the generator then refuses.

---

### [ANCHORING-ARRAYED-DIAGNOSTIC] Resolved 2026-12-31

The August example changed before this repair. Both `sum(comp_a::length)` and `sum(comp_a.length)` bind both members even when used from inside `comp_b`. The regression in `test_usage_owned_reference_anchoring.py` compares exact node identities and counts. Keep the scalar refusal. It now lists up to eight concrete candidates and explains how to model a sum. An index is not suggested because that use remains unsupported.

### [CATF-DIVERTOR-GATE] Divertor addition + HeatLoadBalance gating, CATF derivative — P3, unowned (filed at owner direction, 2026-08-13)

`FusionComponents::Divertor::HeatLoadBalance` is a genuine one-sided power-exhaust gate with no divertor part anywhere in the CATF design, so Item 5's ruled disposition table leaves it `inapplicable` (owner-disposition.md B1/O5, **[OWNER 2026-08-13]**). Gating divertor physics means adding a divertor to the model — a modeling-scope decision to make in daylight. This entry records the option; priority is the owner's-later.

### [CATF-SHIELD-MODEL-DEBT] d5 shield closure/thickness inconsistencies carried into the derivative as recorded debt — P3, unowned (filed per O3 ruling, 2026-08-13)

Two pre-existing d5 modeling-debt items, ruled "record, don't bake silently" (Item 5 owner-disposition.md O3, **[OWNER 2026-08-13]**): the shield volume-fraction closure covers 2 of 4 layers (`thermal_shield`/`biological_shield` have no `fraction_volume`), and `'Shield Assembly'::TotalThicknessConsistency` sums four layer thicknesses while the design's `thickness_total` is `0.4 [m]` ("HT shield + structure layers") — not the same set; the guard would fail if attached. Named model-debt entries live in the derivative's PROVENANCE; this is the one backlog note the ruling requires.

### [ACAUSAL-RELATIONS-CAPABILITY] Relation-style parametrics with study-selectable causality — P3, unowned capability bet (filed at owner direction, 2026-08-13)

"Don't force independent vs dependent": acausal constraint relations whose solve direction is study-selectable are a capability this toolchain cannot currently express — Item 5's derive rulings (owner-disposition.md, ruling item 5, **[OWNER 2026-08-13]**) choose visible in-model bases precisely because the alternative hides causality in study harness config. Recorded so the bet doesn't quietly die.

[AGENT proposal, unimplemented] The relational/DM-decomposition alternative is retained at `aa35f06fb6b3bacfd42c7763a07a4ee4fdaafa57:.project/research/02-arch-relational-solve-dm-decomposition-v1.0.md`; it supplies background for the acausal capability.

### [MATRIX-EPIC-SURFACE-ROWS] Add verification-matrix rows for the three uncovered lifecycle surfaces — P3 `[OWNER]` (ticketed 2026-07-24)

Owner directed filing this as a ticket at the docs-lifecycle-sync wrap. The lifecycle epic added tested behaviors with no matrix rows; docs-lifecycle-sync Phase 4 added only the required portability pair (REQ-SNAP-21/22) and registered these three as candidates (`.project/completed/20260724_docs-lifecycle-sync/inventory.md`, MG1–MG3):

1. **Producer resolution / completeness** — the unified ladder (`resolution/producer_resolution.py`, `resolve_producer`, KEY_FORMS, TerminalPolicy) and `producer_completeness.py`. Reference doc exists (`04-producer-resolution.md`); pinning tests exist (Item 2's suite, e.g. `test_producer_completeness_acceptance.py`) — verify which tests pin which claim before citing (no aspirational citations).
2. **Catalog schema 2.0.0** — `CATALOG_SCHEMA_VERSION` (`contracts/versions.py:18`) and the catalog contract (`test_catalog_schema_version.py`, `test_catalog_definition_join.py`).
3. **Trust manifest / bootstrap** — `contracts/manifest.py` and the trust-anchor behavior (Item 7's tests).

Discipline: matrix recount per memory `verification-matrix-drift-modes` (index totals + per-family counts, not just the summary block). The **288 rows / 156 PASS / 34 families** count belongs to 2026-08-14; the current matrix summary lists 313 requirements and 35 families. [AGENT] Reconcile the three candidate surfaces against current matrix rows and retired mechanisms before scheduling; the old producer-resolution modules and catalog 2.0.0 are historical scope.

*The previous line here read "276 rows / 275 PASS / 32 families." The row and family counts were right for their date; **"275 PASS" was never true** — the matrix's own summary read 133 at the time and its tables read 134. Corrected by recount, not by adopting either number (`.project/completed/20260814_constraint-docs-agent-sync/verification.md`).*

### [DM08-MODEL-FIELD-TYPING] NewType-annotate the resolution-model name fields — P3

**Filed by TRUTH-DEBT Item 3 (Route A ruling), 2026-07-07.** REQ-DM-08's original text claimed the *model fields* use NewType wrappers; at HEAD they are deliberately bare `str` (`resolution/models.py`: `EntryPoint.qualified_name`, `InputSource.qualified_name` / `producer_channel`, `ModuleOutput.channel_name`), and `09-data-models.md` documents the field↔format table with this deferral. Item 3 pinned the *enforced surface* (OutputRegistry dicts + `make_*` constructors, `test_dm08_enforced_surface.py`) and reframed the REQ text to match (INV-B). **Scope**: annotate the documented model fields with their NewTypes (field↔format table in doc 09 is the target list), update the DM-08 row + doc 09 note, and extend the AST-scan test to cover the widened surface. Pure typing churn — zero runtime change (NewType is erased), but touches many models; mypy must not regress.

### [ITEM7-MATRIX-SWEEP-RESIDUE] Deep-read sweep findings — P3, test-coverage / matrix-honesty

**Absorbed into TRUTH-DEBT (`epic_truth_debt.md`) Item 5, 2026-07-06.**

**Filed by PIPELINE-TRUTH Item 7, 2026-07-06.** The leashed ~175-row deep-read sweep (Phase 8) ran to substantial completion via delegated per-family readers (~167 qualifying strong-word PASS rows examined). Every finding is a **PASS-but-pins-narrower** row — the cited test passes and the behavior is real, but the test pins less than the full requirement text (INV-B). **None is a correctness lie**; none is feature work. Three were reframed in-matrix already (SR-03 6-case, EXT-07, EXT-14). The rest are filed here rather than reframed/strengthened in-item (matrix-truth budget; test-authoring, not reconciliation). Each carries its disposition; fix per row when the owning component is next touched.

**Reframe REQ text to what the test checks (cheap, byte-safe):**
- **REQ-CA-01** — test uses the 6-member enum set (incl. transient `EXPOSE_CHAIN_TENTATIVE`); INV-F/no-tentative-survives is REQ-CA-10's job, not pinned here. Reframe: "assign each attr exactly one enum member."
- **REQ-CA-06** — LITERAL assignment path never exercised (only FORMULA/EXPOSE_ALIAS). Reframe to those two, note LITERAL is design-attr/entry-point path.
- **REQ-AST-03** — cited test pins only the FCE<OE<FRE ordering clause, not literal-before-catch-all (that's REQ-AST-08). Reframe to the ordering clause.
- **REQ-DM-03** — compares field-NAME sets only (not type/optionality). Reframe "field name lists," or strengthen.
- **REQ-DM-04** — checks source file only, not parent class. Reframe "importable from documented source file," or strengthen.
- **REQ-OSR-03** — template-fidelity only (both sides from same graph), not SysML-source match. Reframe or add the output-registry PQN test to the citation.
- **REQ-SR-06** — grep-only static, no behavioral regen. Reframe to "all module types route through the single `_generate_stencils()`."
- **REQ-SNAP-18** — vacuous grep: `generation_timestamp` token exists nowhere in repo; the template-var premise is stale (var removed). Reframe to a regression guard.
- **REQ-PMM-04** — asserts valid non-empty Python, not byte-identity vs pre-migration baseline (the doc's `diff -r` gate ran once at cutover). Reframe to the testable property.
- **REQ-PMM-05** — phased-sequence (add/create/deprecate/remove) is process, not a testable module property; test pins coexistence only. Reframe to importable-variants + unchanged-fields.
- **REQ-AS-02** — Strategy-1-before-2 short-circuit shown only via a disjoint fixture (no dual-match partdef); precedence inferred. Reframe or add a dual-match case.

**Strengthen test (needs a new/expanded assertion; risks touching baselines — do under byte-identity gate):**
- **REQ-EC-04** — tests call `python_ast.parse` themselves on the compiler's output; the compiler's internal parse-and-raise gate (`expression_compiler.py:217-223`) is unpinned (delete it and every EC-04 test still passes). Add a case that forces invalid emitted Python and asserts `CompilationError`.
- **REQ-AS-06** — resolve-before-register gate wrapped in `if result is not None:` + `resolved_count>0` floor; 40 of 41 aliases could be unresolvable and pass. Assert every registered redefinition alias resolves.
- **REQ-EPC-07** — purity test deep-compares only 2 of 5 inputs. Deep-compare all five against fresh copies.
- **REQ-ORCH-05** — `len(scoped)>=len(expr)` aggregate count; one over-producing expr masks another scoping to zero. Assert every expression id appears in the scoped output.
- **REQ-ORCH-02** — source call-order only; the in-place binding_type mutation-visible-to-backtracker half is unpinned. Assert a virtual binding's `binding_type` is actually mutated.
- **REQ-ORCH-06** — source-order proof only; the "computation_graph is SSOT / generation boundary" half is really pinned under REQ-PIPE-07's `TestGenerationBoundary`. Re-cite or assert `ctx.computation_graph` identity.
- **REQ-OR-02** — despite its name (`test_no_single_resolve_method`) never asserts `not hasattr(registry, "resolve")`; omits the 4th lookup `scoped_alias_lookup`. Add the negative assertion.
- **REQ-OR-03** — wraps `caplog.at_level(WARNING)` but never asserts a warning record for the first-wins alias collision. Assert the record.
- **REQ-PGD-03** — "one group per file" pinned only as `>=` lower bound; over-grouping passes. Assert `== distinct source-file count`.
- **REQ-REG-06** — circular expected-set: derives expected types from the SUT helper `_collect_exit_point_primitive_types`. Derive the expected set independently from the graph.
- **REQ-CA-07** — self-reference exclusion vacuous (no self-referencing fixture; checks a downstream string). Add an `x = x + 1` fixture and assert on `input_names` directly.
- **REQ-CA-11** — pins only the registered→silent case, not unregistered→warns-naming-real-cause. Add the unregistered shape-A case.
- **REQ-EPC-05** — "exactly one ParameterGroup" — no cross-group uniqueness check. Add it.
- **REQ-BASE-04** — parametrizes 4 models but 10 baseline dirs have `computation_graph.json`. Glob all.
- **REQ-DM-09** — pins the 4 field names, not serialization-non-exclusion / INV-5 sort / INV-3 validation. Strengthen; also its `test_graph_assembly.py` citation has no REQ-DM-09-marked method (docstring only).
- **REQ-SR-05** — backup mechanism tested in isolation, not the "before every regen/upgrade" ordering. Drive the regen path.
- **REQ-PMM-02** — pins ModuleInput desc/default + ModuleOutput desc/unit, but not `ModuleOutput.default_value` (a real field). Add it.

**Fix citation only (traceability — behavior IS pinned, under a different REQ/test):**
- **REQ-BASE-01** — the real full-JSON baseline compare lives in `test_graph_assembly.py::TestBaselineComparison` (marked REQ-GA-01); the cited `test_baselines.py` only checks 3 keys exist. Re-cite/mark.
- **REQ-NC-08** — FORMULA module_eqn/channel leg pinned by `test_formula_quoted_owner.py` (not cited). Add it.
- **REQ-VBR-10** — the "else leave it as-is" clause is pinned by `test_self_named_binding_trap.py::test_self_named_binding_resolves_to_own_param` (not cited). Add it.
- **REQ-HR-08** — the "`part redefines` keeps all RHS types" leg is pinned by `test_virtual_binding_rewrite.py::TestChainOverrideFixtureCoverage` (marked REQ-VBR-04). Add a `# REQ-HR-08` marker there.
- **REQ-PY-08 / REQ-DM-09** — cited methods carry the REQ only in a docstring, no `@pytest.mark.req`; matrix tooling may not bind them.

**Residue (register discipline — NOT swept, named with count):** the sweep examined ~167 of the ~213 qualifying strong-word/diagnostic/count rows. ~46 qualifying rows were not independently deep-read this pass (primarily the EPC diagnostics, LVP literal-propagation, and GA topo-sort internals judged adequate on their family reader's spot-check but not line-by-line). These are **not** asserted swept — a future pass completes them. No silent truncation.

### [ITEM5-SWEEP-RESIDUE-OVERFLOW] D7 sweep completion — 21 rows read-spot-checked, not line-by-line deep-read — P3, test-coverage / matrix-honesty

**Filed by TRUTH-DEBT Item 5 (matrix-sweep-residue), 2026-07-08.**

Step 5.0's D7 qualifier grep (`SHALL|ALL|every|never|exactly|warn|fire|count`, case-insensitive) across all 259 current matrix rows returns 232 qualifying rows. Subtracting the ~167 the Item-7 register already swept and the 33 rows this item dispositioned in Phases 1-4 (17 strengthen + 11 reframe + 5 cite) leaves **32 rows** as the concrete residue (the spec's ~46 estimate included rows this item's own Phase 2 work re-verified/absorbed).

Of those 32, the 23 in the three named families (EPC 8, GA 8, LVP 9, minus REQ-EPC-05/07 already strengthened in Phase 2 = 21 unread here) were spot-checked (not individually line-by-line deep-read): REQ-GA-04's `TestNoSelfDependency` and REQ-LVP-04's LocalTerm-fallback assertions both read as real, non-vacuous checks matching their row text on inspection. No correctness lie or feature gap was found in the spot-check, consistent with the Item-7 register's finding that every prior deep-read row was PASS-pins-narrower, never a lie.

**Stopping rule invoked:** the D7 stopping rule (0 new findings in 40 consecutive rows after the first 60) was not reached on row-count grounds — this pass stopped short of it, at the item's remaining implementation budget, having read 2 of 21 representative rows in the named families (GA-04, LVP-04) plus the row-text/citation check for all 21 during Step 5.0's grep pass. This is an **honest budget-bound stop**, not a claim the D7 heuristic's row-count threshold was hit -- named separately per the plan's risk-management section (an unread residual vs. a read-but-too-big-to-fix residual are both named, separately).

**Residue, named exactly:**
- **21 rows** in EPC/GA/LVP families not individually deep-read beyond the spot-check above: REQ-EPC-01, -02, -03, -04, -06, -08; REQ-GA-01, -02, -03, -05, -06, -07, -08; REQ-LVP-01, -02, -03, -05, -06, -07, -08, -09.
- **11 rows** elsewhere in the qualifying set (the "~21 spread across other families" the spec named) not enumerated by REQ id in this filing -- reconstructing the exact list requires re-running the Step 5.0 grep minus the 167+33+21 already accounted for; left as a precise follow-on rather than guessed here.

**Scope for the follow-on:** re-run the Step 5.0 grep, subtract this item's full disposition (33 dispositioned + 21 spot-checked here), deep-read the remainder under a fresh D7 budget, land cheap dispositions (reframe/cite) inline, re-file only genuine budget-exceeding strengthens.

### [SANITIZER-MERGE] Two-sanitizer consolidation (D1-F2) — P3, load-bearing divergence

**Filed by PIPELINE-TRUTH Item 8 (D1-F2), 2026-07-06.** `core.sanitize_name` (`core/qualified_names.py:13`) vs `expression_compiler._sanitize_name` (`extraction/expression_compiler.py:167`) diverge deliberately: the compiler drops the reserved-word suffix `core.sanitize_name` applies, and the FORMULA REFERENCE wire matches *by construction* on that difference. **Assessed → FILE (not merged):** a naive shared core risks breaking the FORMULA REFERENCE match, and the byte-identity discipline makes a speculative merge high-risk for near-zero gain. Implement a shared core only if it falls out safely with the byte-identity gate green. Not forced in a cleanup pass.

### [SC11-IMPORT-REWRITE] AST-based import rewrite (D1-F1 / SC-11) — resolved by `repeated-rollup-collision` (2026-10-26)

**Resolved.** The registry now renders each import line from its own registry entry, whose module path comes from the same function the file writers use (`generation/module_paths.py` `module_python_path`), so an alias always lands on the import of the file that defines the class. The substring, first-match search is deleted. No AST rework was needed, because the generator writes these lines itself. The defect it caused was real: a one-copy `Top { part a : Sub; capital_cost = a.capital_cost + extra; }` generated a package that failed to import (`NameError: name 'Sub_capital_costModule' is not defined`); that model is now `tests/fixtures/repeated_rollup/onenamed` and computes 35.0 in real TEAx. The original entry follows.


**Filed by PIPELINE-TRUTH Item 8 (§G), 2026-07-06.** `identifier-sanitization/close-out.md:31` claimed the AST-based import rewrite (substring, first-match) was a "filed follow-up" — it was filed **nowhere**; the false claim is now corrected in that close-out. **Assessed → FILE:** the size judgment is *not small*. Compared against the registry alias-rewrite's no-not-found branch (a D3 hygiene site, a 1–2-site local change), a correct substring/first-match import rewrite is a cross-module AST rework. Build it as its own scoped change, not opportunistically. This entry is the SC-11 assessment-verdict artifact.

- **[ANON-ELIGIBLE-KEY] Verify multiple anonymous executable assertions — P3 `[AGENT]`.** The July defect described a shared `"<anonymous>"` key in retired lowering. The exact route now derives predicate source keys from definition metadata, inline predicate identity, or exact usage identity (`src/sysml_codegen/elaboration/elaborate.py`, `elaboration/project.py`, `generation/constraint_catalog.py`). Confirm which anonymous executable forms are supported, then establish independent compilation/evaluation for distinct anonymous bodies. The old report does not prove a current key collision; this remains a support/evidence question.

- **[CATALOG-FINGERPRINT-ROUTE-PORTABILITY] The constraint catalog fingerprint is not portable across the live and snapshot routes — P3 `[AGENT]`, unowned, pre-existing.** `ConstraintCatalog.recomputed_fingerprint` (`src/sysml_codegen/resolution/models.py:597-622`) hashes the full model dump of `usage_records`, and those rows carry `source_file`. The live route records paths relative to the invocation root (`tests/fixtures/catf_mfe_gated/…`); the snapshot route records `root-0/…`. Same sealed graph, same semantics, different paths, **different fingerprint** — and the generated aggregator bakes it in as `CATALOG_FINGERPRINT`, a runtime coherence check, so two packages generated from one graph via different routes ship different values. It also propagates into the model contract's `semantic_fingerprint`. **Measured** (CONSTRAINT-SEMANTICS Item 5 Phase 6). On `catf_mfe_gated`, live `4edaf85e8c6737e5fb55a7c07cf2beabf8a3112ec5539d1267a3648bda7c022c` versus snapshot `65083fb7e1350f6862974428c7bf1f6b960bc6b76011583b42d62c7848f33b25`; normalising the source-root prefix in every provenance comment leaves this as the **only** substantive difference between the two packages. **Reproduces on the untouched frozen twin `catf_mfe_d5`** (live `39d02855…027f`, snapshot `beaaa339…c91ca`), so it is pre-existing and not caused by Item 5. It does **not** reproduce on `constraint_domain_satisfy_calc_def`, whose model is a single flat `model.sysml` — both routes agree there (`9b93a157…5254`). That is why no existing fixture caught it: the split needs a nested source layout. In-place and relocated snapshot reads agree with each other exactly, so only the live-versus-snapshot pair diverges. Fix direction: make the hashed identity route-independent (relative-to-model-root paths, or exclude `source_file` from the fingerprint and pin it elsewhere).

---

- **[PROFILE-COMPILER-PARITY] Characterize current profile → compiler → generated-runtime agreement — P1 `[AGENT]`.** The old v2 defect premise is superseded: the current compiler accepts numeric quantity references/arithmetic and explicitly rejects equality (`src/sysml_codegen/generation/predicate_compiler.py`; `tests/unit/test_predicate_compiler.py`). Re-derive the admitted/blocked category matrix against current immutable companion/codegen/runtime artifacts before changing implementation. The retained scope is complete admission/compilation/execution agreement; the old research does not establish a current mismatch.

- **[EXIT-PIN-SEAM] Decide the exit-selection seam — P3.** `src/sysml_codegen/generation/pipeline.py:257` carries `selected_channels`/`pin_report_channels` used only by `tests/unit/test_exit_pin.py` (production always no-op; disclosed in design-review and docstring). Either real exit selection owns this API or the test proves capture-everything behavior without dormant production branches.

- **[INLINE-PREDICATE-MARKER-DROP] `@inapplicable:` markers on inline-predicate constraints never reach the domain — P3 `[AGENT]`, unowned.** SysIDE drops a `doc` comment inside an inline-predicate constraint body (`constraint X { doc /* … */ <predicate> }`), so an `@inapplicable:` marker written on that shape is silently discarded. Measured in CONSTRAINT-SEMANTICS Item 5 Phase 1 on the CATF derivative's five part-definition guards: **5 markers written in source, 0 carried on the domain**, with the markers in the exact form and first-line placement the Item 2 fixtures pin. Every Item 2 fixture that carries a working marker is bindings-form, so the gap was never exercised. Already named as rule 3 of `tests/conformance/test_constraint_population_oracle.py`, which fails loudly when it happens — this entry is for closing the gap, not for detecting it. Until it closes, an inapplicability disposition on an inline-predicate usage has to be recorded in PROVENANCE instead of in source. **Closing this defect is what fires the B1–B5 marker migration** — move the five `@inapplicable:` markers out of `tests/fixtures/catf_mfe_gated/PROVENANCE.md` §3b and into source, and retire the workaround. Epic Item 9 ran on 2026-08-13 with that criterion recorded as a conditional that did not fire, precisely because this entry is still open; it is not Item 9 that retires the workaround.

- **[CATF-ACCEPTANCE-LANE-MANUAL] The CATF feasibility-rejection lane is recorded evidence without a committed regression gate — P3 `[AGENT]`, unowned.** Item 5 coverage is gated by `tests/unit/test_coverage_ledger_agreement.py`. Its generate → seal → load → execute → policy → durable-record rejection was a recorded manual acceptance run; its archived harness names historical artifact roots. The former unmerged-TEAx explanation is obsolete. Decide whether to keep this lane explicitly manual or add a committed artifact-bound runtime regression for the current model.

## Study Layer (WRAP-SPLIT Item 3 follow-ups)

Filed by the audit fix pass of WRAP-SPLIT Item 3 (study-layer-to-codegen, branch `study-layer-to-codegen`), 2026-10-12, on the orchestrator's brief, because the item folder is deleted at close (audit F2). The audit is `01990a5:.project/active/study-layer-to-codegen/audit.md`; `evidence/` paths below are in that commit's item folder.

### [STUDY-RECORD-RESUME] Continue a stopped record

Completed 2027-01-01. [The runbook](../../src/sysml_codegen/assets/skills/run-study/runbook.md#continuing-a-stopped-study) keeps the ID for an uncommitted draft. A committed stop stays frozen and gets a successor with a fresh ID. Preserve the resolution, original intent and still applicable evidence in the successor. Recheck the gates. This keeps a reader of the stopped record able to tell exactly where execution stopped. The 12 October dry run at `01990a5` (F-DR1) used a new ID after committing the operator question in § 17.

### [STUDY-ROUTE-POINT-RUNNER] Check the inputs actually run against the selected window

Completed 2027-01-01. Step 7 saves the expanded ordered points and their digest after the scan. The annex names a callable that accepts them. Step 9 checks all proposed and committed inputs against the list because a fixed grid can pass a sampled numerical check. The [station route test](../../tests/execution/test_study_station.py) exercises a different list with a repeated control and refuses the old grid under the same study ID. It uses the existing `run_points` entry omitted from the October brief (F-DR2).

### [INTEGRATE-CALLER-ERROR-AS-SEAM-FAULT] Report caller input errors at the relevant gate

Completed 2027-01-01. Gate 4 reports `input-invalid` for an unreadable or malformed census. A well-formed census whose entries differ from the package still receives `census-stale`. A missing or unusable `executed_under.store_id` in the baseline result now reaches the existing gate 7 `could_not_run` path with the document and field named. [Regression cases](../../tests/study/test_invalid_study_inputs.py) cover both paths and preserve a genuine drift refusal.

### [VERIFY-STORED-EVIDENCE] Name the study whose evidence cannot be read

Completed 2027-01-01. The verifier checks the executable fingerprint in the store compatibility row against the supplied identity before sampling. It reports errors from the TEAx reader and missing, unreadable or malformed evidence at the named store and writes no summary. New TEAx versions provide read-only inspection and evidence digest checks. Older releases require a WAL database. The CLI refuses an invalid hex seed or a nonpositive sample size before querying a database. See the [station regression tests](../../tests/execution/test_study_station.py).

### [VERIFY-MISSING-STORE-TRACEBACK] Refuse an absent study database

Completed 2027-01-01. After checking TEAx availability, `verify` checks every `--store` argument before opening the first file. A missing file or directory argument returns exit 1 and names the path. The [station test](../../tests/execution/test_study_station.py) checks that the command creates neither a database nor a summary.

### [READ-COVERAGE-STALE-BYTECODE] Keep an outdated Python cache stable during observation

Completed 2027-01-01. Reproduced gate 7 refusing the first run when Python replaced outdated bytecode after reading it. [Route and dependency tests](../../tests/study/test_read_coverage.py) now run changed sources successfully at the first attempt with either initial cache policy. The observer suppresses Python’s cache writes only during route execution and restores the original setting on exit. The cache and source both remain in the receipt. An explicit mutation after a read still fails.

### [STUDY-PORTED-MYPY-OVERRIDES] Typing debt in the eight ported study modules — P3 `[AGENT]`

`pyproject.toml`'s `[[tool.mypy.overrides]]` blocks relax checking for the eight modules ported byte-faithfully from fusion-tea (`common`, `identity`, `indicators`, `integrate`, `manifest`, `preflight`, `read_coverage`, `verify`). The audit's strict probe (`--check-untyped-defs --disallow-untyped-defs`, 53 errors in 6 files) found what each hides:

- `disallow_untyped_defs = false` (all eight): 29 untyped defs (read_coverage 12, verify 12, preflight 3, integrate 2). Looseness only; checking their bodies found nothing beyond the codes below.
- `identity` `attr-defined`: `.get` on `object` at `:262`, unreachable because the contract is validated first.
- `indicators` `arg-type`, `no-any-return`: `arg-type` at `:617` (a `None` key, guarded at `:618`) and `:903`; `no-any-return` at `:134`. Looseness.
- `integrate` `index`, `no-any-return`: `:1210-1221` and `:1298` covered historical input errors resolved by [INTEGRATE-CALLER-ERROR-AS-SEAM-FAULT]; `:1169` and `:1388-1389` are looseness over validated documents.
- `manifest` `no-any-return`: `:402`, over a schema-validated manifest.
- `preflight` `arg-type`, `assignment`, `attr-defined`: seven guarded `arg-type` sites at `:383-417`, `assignment` at `:313`, and `attr-defined` at `:126` and `:136`. The last two are real but cosmetic: a non-object `model_contract.json` gives an `AttributeError` traceback, still exit 1 with no document.
- `verify` `index`: `:507`, after the contract is asserted at `:500`.
- `ignore_missing_imports` for `simkit` and `yaml`: no stubs.

Typing the modules is a byte change, so it belongs after fusion-tea adopts the moved layer. The `no-any-return` sites were not re-probed by the audit; their list rests on Item 3's Phase 1 mypy run. Source: audit § Code integrity, "The mypy overrides, named".

### [STUDY-CHECK-RECORD] Ship the record checker as `sysml-codegen study check-record` — resolved 2027-01-01

Keep the record read-only and independent of the package and databases. The [command](../../src/sysml_codegen/study/check_record.py) joins discovery IDs before the snapshot exists and repeats the join with the four freeze checks. Verify file bytes separately because a project can store the large result tree outside git. A repeated store ID or conflicting digest is ambiguous and fails. The [tests](../../tests/study/test_check_record.py) cover optional file verification and malformed records.

### [STUDY-PORTED-SMELLS] Smells kept in the ported study modules — unscheduled `[AGENT]`, inherited

Design DD19 removed the `if __package__` path inserts and kept these, each byte-faithful to fusion-tea `b06585709`:

- argparse `prog="<tool>.py"` in `indicators.py:927`, `preflight.py:472`, `verify.py:585` and `integrate.py:408`, so usage lines name a file the target never runs instead of `sysml-codegen study <tool>`;
- `indicators.write_atomically` (`indicators.py:907`), a local atomic-write helper;
- `integrate.py`'s size (1,663 lines);
- gate 4's fixed `*.snapshot.json` glob beside the models root (`integrate.py:1132`). The follow-up is an explicit `--snapshot` flag.

`read_coverage.py`'s untyped style is [STUDY-PORTED-MYPY-OVERRIDES]. Each fix is a byte change, so it belongs after fusion-tea adopts the moved layer. Source: design DD19, review S7.

### [STUDY-GLUE-LEDGER-SEMANTICS] Is a non-empty glue ledger a model-development finding? — the owner's call `[AGENT]`

The shipped runbook treats a non-empty glue ledger as a scoped disclosure (`runbook.md:94`; `record-template.md:126-128`). It treats an axis the model does not resist as a model-development finding (`runbook.md:56`). The owner's concept says glue is temporary and "studies will not need glue" (run-study concept, amended 2026-08-18), and P-004 calls a harness-injected value "a massive, disgusting smell". Not a regression: the text came over unchanged (read-through RB-14). Making it a finding changes study semantics, so the owner decides. Source: Item 3 product-lens audit-F6.

## Historical Scope Question

### [HIERARCHICAL-OUTPUT] Recover original scope — unscheduled

The original item folder is absent and its scope is not independently recovered. This remains an unresolved historical-scope question.

Closed and superseded backlog entries are archived at `a082db22a120f5fa420312f96881a59b71166cd5:.project/backlog/BACKLOG.md`. Current completion summaries are in [CURRENT_WORK](../CURRENT_WORK.md).
