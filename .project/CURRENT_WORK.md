# Current Work

Updated 2 January 2027.

## Integration work

- [Parser diagnostics](research/20270102-parser-diagnostics.md) reach check and generate as structured records. Incomplete generator scans report all affected models together and still fail every dependent check.

- [Calculation results](research/20270102-reader-outputs.md) keep their existing names and all 170 output files across both readers. Keep 0.8.4 pinned while five negative cases stop earlier in 0.11.0.

- [Numeric conditionals](research/20270102-conditional-values.md) select a local expression in a computed attribute or named calculation output. A zero power rating can bypass division. Both branches still supply graph dependencies. The paired evidence reader is agentic-mbse 5e045ab0 or its successor.

- [A local constraint binding](research/20261231-calculation-coverage.md#a-constraint-checks-the-calculation-input-it-names) now shares its calculation input’s source. Separate part instances keep separate checks on live and snapshot paths.

- [Named return values](research/20261231-calculation-coverage.md#arithmetic-on-a-named-return) now keep their local scalar type in downstream arithmetic. The ES-011 return and output-attribute cases both generate. The execution checks cover two uses of a shared definition from source and snapshot.

- [Input occurrences](research/20261231-calculation-coverage.md#check-each-calculation-and-constraint-input) now compare each calculation copy with its declared inputs. Missing local bindings, omitted defaults and inconsistent active constraint ports stop live generation.

- [Attribute occurrences](research/20261231-calculation-coverage.md#check-each-effective-attribute-occurrence) now have a reverse check from each valued target to its effective writer. A single missing cell capacity record fails the comparison even if other cells keep the shared declaration visible.

- [Live source checks](research/20261231-calculation-coverage.md#apply-the-comparison-before-accepting-a-graph) now stop generation and new snapshots when an assignment or predicate has no explanation. One formerly accepted fixture silently lost an unnamed attribute. It now reports line 5. Existing snapshots need a fresh capture to get this check.

- [Result expressions](research/20261231-calculation-coverage.md#reconcile-result-expressions) now have their own section in `source-values`. It joins authored predicates to live constraint occurrences. In dc3, 14 definitions supply 216 checks. A trailing calculation result with no extracted output now gets a specific repair instruction.

- [Numeric constraint inputs](../tests/execution/test_constraint_verdicts_exact_route.py) now preserve the declared integer or real type in both the input class and the wrapper signature. TEAx previously refused a year compared with an integer term before evaluating the constraint. [Entry schemas](../tests/conformance/test_entry_point_generation.py) validate integer and Boolean defaults at construction, including indexed aliases. The public numeric JSON representation and exactness guard are unchanged. Rebuild affected packages from source.

- [Feature value comparison](research/20261231-calculation-coverage.md#reconcile-feature-values) joins live feature assignments to elaboration records, including overridden and inactive values. Run `source-values --models PATH`. Live generation now rejects active assignments inside structured attributes.

- [Calculation inheritance](research/20261231-calculation-coverage.md#explicit-calculation-specialization) now stops live generation for explicit calculation specialization. The previous projection lost inherited outputs. Part inheritance remains supported.

- [Authored calculation bodies](research/20261231-calculation-coverage.md#check-the-authored-calculation-before-compilation) are checked against the loaded feature index. Named reference locals enter the member report. A two-way port or second assignment on a valued result now stops live generation with a source location.

- [Calculation members](research/20261231-calculation-coverage.md#calculation-members) now show dependencies, unread inputs and intermediate values, assignment and return positions and which checks use the same sources. Use `attribute-writes --models PATH --calculation-members`.

- [Calculation local names](research/20261231-calculation-coverage.md#calculation-local-names) now stop live generation if an assignment would shadow an input or another local. Rebuild old snapshots from source. A calculation member reading itself follows the existing cycle check.

- [Constraint inputs](research/20261231-calculation-coverage.md#constraint-inputs) lists each authored usage, its assessed occurrences and the source of each operand. Live projection now rejects changed formal identities.

- [Calculation defaults](research/20261231-calculation-coverage.md#defaults-on-calculation-definitions) now include unused definitions and per-occurrence overrides. Use `attribute-writes --models PATH --definition-defaults`. Integer input defaults that lose precision during conversion stop generation. Rebuild affected snapshots from source.

- [Membership lists](research/20261231-calculation-coverage.md#membership-lists) now require one bare reference per member. A reference count alone let extra literals through. Use `membership-lists --models PATH` to see matched, inactive and superseded lists.

- [Calculation inputs](research/20261231-calculation-coverage.md#calculation-input-sources) now identify the winning usage before checking each port. Use `attribute-writes --models PATH --calculation-inputs` to trace defaults, bindings and inputs on replaced or inactive usages.

- [Projection tracing](research/20261231-calculation-coverage.md#trace-a-selection) shows which attribute values, aliases and port defaults reach a package. Use `attribute-writes --models PATH --project` to list outputs and `--target OUTPUT` for a selection.

- The [attribute report](research/20261231-calculation-coverage.md) shows which default or override wins per occurrence. Live elaboration checks that dotted writes reach every intended slot, including arrays. Use `sysml-codegen attribute-writes --models PATH` for the JSON report.

- [Generated equations](research/20261231-calculation-coverage.md) are checked before sealing. This covers wrapper argument order, result unpacking, emitted assignments and returns. Preserved owner implementations remain outside the body check.

- [Selected outputs](research/20261231-calculation-coverage.md) now keep a constraint report even when no assessment can run. Both full and selected projections check parameter values and wiring against the instance graph before generation.

- [Constraint evidence](research/20261231-calculation-coverage.md) is checked before sealing. A changed assertion, operand, coverage total or report headline now fails generation even when the written files match the template render.

- [Study verification](../src/sysml_codegen/study/verify.py) checks the store's executable identity before sampling. With TEAx `4f020401` or newer it reads the study through `StudyReader` and checks evidence digests during the query. Earlier TEAx readers can detect absent or malformed evidence but can accept a changed, well-formed artifact.

- [Study execution](../src/sysml_codegen/assets/skills/run-study/runbook.md) now records how to resume a stopped draft or make a successor after commit. For a prepared sweep, use `sysml-codegen study check-points --plan FILE --store FILE` to check every selected point against the closed TEAx store before sampling outputs.

- Run `sysml-codegen study check-record DIRECTORY` to reconcile findings and snapshot references. Add `--check-files` for the result bytes. The [runbook](../src/sysml_codegen/assets/skills/run-study/runbook.md) also covers checking the findings before a snapshot exists.

- [Gate 7](../tests/study/test_read_coverage.py) runs a changed route or dependency on the first attempt even with an obsolete Python cache. Python can recompile in memory while the observer verifies the source and original cache bytes.

- [Study input checks](../tests/study/test_invalid_study_inputs.py) name a missing store before opening any database. Gate 4 distinguishes malformed census input from a valid census that differs from the live package. Gate 7 reports a missing baseline store identifier at the route that produced it.

- [Parts in items](research/20261231-calculation-coverage.md) remain unsupported. The message now names the part, owner and line. Use the companion agentic-mbse adapter with ItemDefinition and ItemUsage.

- Typing errors now identify the SysML usage, for example `fx::Site::c2`. Two licensed examples check that the refusal still points at the original source line.

- [Registry verification](research/20261231-calculation-coverage.md) checks the class behind each pipeline type and each registered schema before writing the manifest. A swapped import now stops generation even if the full set of classes and type names survives.

- [Parameter schema names](../docs/architecture/reference/20-module-registry-generation.md) must remain distinct in the registry. A pair of input files such as `case1.sysml` and `case_1.sysml` is refused before writing when both require `Case1Params`. Both `check` and `generate` also name the selected file when multiple aliases expose one output.

- [Python schema checks](research/20261231-calculation-coverage.md) catch a changed field, alias, type or default before sealing. Quoted descriptions and Windows paths round-trip through generated Python.

- [SysIDE comparison](research/20270101-parser-trial.md) retains 0.8.4. Before the five fixture changes, version 0.11.0 reproduced all seven dc3 packages but refused five existing fixtures that use the output name result.

- [Package value checks](research/20261231-calculation-coverage.md) compare JSON defaults and pipeline wiring against the prepared graph before sealing. Regenerate packages with Boolean-like port names such as on and yes because their unquoted YAML keys could collapse to a single input.

- [Whole-port bindings](research/20261231-calculation-coverage.md) with only empty items now report omitted flow and allow generation. Scalar port contents still stop generation. Use the companion agentic-mbse adapter with PortUsage and ItemUsage.

- [Constraint operand checks](research/20261231-calculation-coverage.md) compare admitted assertions to the resolved graph. A second binding of a constraint formal now identifies both conflicting names. Inline checks validate every referenced producer, including repeated references.

- The [cardinality check](research/20261231-calculation-coverage.md) blocks non-singleton scalar fields before generation and snapshot capture. Literal singleton inputs still work and part expansion is unchanged. Use a manual time loop with a sealed data source for hourly studies until a series interface exists.

- [Connector coverage](research/20261231-calculation-coverage.md) blocks an active scalar or unresolved binding before generation or capture can silently keep a different default. Source checks report omitted actions, states and their nested calculations. The companion agentic-mbse adapter exposes the corresponding SysIDE element types.

- Effective calculation inputs are reconciled with the completed graph, including renamed formals, typed literals, producer occurrence and unbound defaults. The source and package boundaries still share readers. See [coverage limits](research/20261231-calculation-coverage.md).

- Attached attribute writes are reconciled with their selected graph nodes. Six mutation tests cover overrides and lost payloads. The [coverage decision](research/20261231-calculation-coverage.md) documents the checks.

- Dotted literal overrides of an alias now remove the pending alias. Tests cover a zero override, an unchanged sibling occurrence, a graph with both writers and the two equivalent forms in teax. The broader [writer inventory](research/20261231-calculation-coverage.md) remains open.

- Both arrayed sum spellings bind the exact two owners. A scalar ambiguity now names its candidates. A deep qualified calculation output lacking usage evidence still fails. The diagnostic recommends a dotted path, covered with two distinct producers in the execution suite.

- [Calculation coverage](research/20261231-calculation-coverage.md) landed locally in 7c56a251. Different libraries can use the same calculation name. Missing String values fail generation and omitted descriptive Strings produce named warnings.

- The paired scalar-functions change uses agentic-mbse 258fa41f for live declaration and arity checks. Both generated scalar renderers support RealFunctions sqrt, floor, min and max. The 9 changed refusal records list the new accepted calls. The constraint profile is unchanged. [Modeling guidance](../docs/architecture/modeling-assumptions.md#supported-operators) explains the native compiler limitation.

- PR #23 (`6190f996`) shipped the read-only `sysml-codegen check`. It returns the generator’s answer without writing. Two commits remain on `subset-profile-screen`. Review `d7366431` (source map, corpus script and P-0008) with `53d3cb1b` (closure). Taking the latter alone would omit the supporting moves.
- The [local audit](active/subset-profile-screen/audit.md) certified phases 0–9. The [plan](active/subset-profile-screen/plan.md) requests a Phase 10 audit. The later close cites agentic-mbse’s `20261022_retire-subset-profile` review. Its verdict was Needs Work. Phase 6 records subsequent fixes and zero differences across 123 package and 173 refusal comparisons. There is no separate Phase 10 certification here.
- Adopted the [certified fixes](active/silent-wrong-numbers/audit.md) from aaab825d after the fusion-tea named bindings landed locally at 3c90c5f53. Kept the calc-input refusal. See [design decisions](active/silent-wrong-numbers/design.md#integration-decisions).
- Integration through fc38065b also repairs study comparison arithmetic, exact repeated producer references in the hourly package and literal plus signs in resource paths. The default suite passed 9,631 tests with 11 skips. All 178 separate execution tests passed with teax 92568c0 and agentic-mbse 69b31552. [Git fixture setup](ledger/ledger-4a.md#reproducing-the-git-checks-in-a-fresh-clone) restores the historical ledger candidate.

## Merged rollup fixes

- The [shared registry fix](completed/20261230_repeated-rollup-collision/audit.md) landed through #27 and #29. The sibling override repair is tracked separately. Qualified import aliases now distinguish repeated rollup shapes with matching parent names. See [registry rules](../docs/architecture/reference/20-module-registry-generation.md).
- The [named-member fix](completed/20261230_named-subset-members/audit.md) passed recheck at `7fd206f8` and merged in #28. Named members fill the collection count and redefinitions inherit omitted counts. NAMED-MEMBER-FOREIGN-COLLECTION and NAMED-MEMBER-COLLECTION-VALUES remain open. Companion guidance shipped in agentic-mbse #38.

## Coordinated merge and decisions (RG-3)

The merge landed. PR #21 included `8396cb23`. [ADR 0018](adr/0018-occurrence-summary-shared-with-agentic.md) added a second reader, then [ADR 0019](adr/0019-no-second-occurrence-reader.md) retired it. The staged amendment to ADR 0012 and the companion ADR 0001 and P-0001 edits are obsolete. The shared profile’s ADR 0016 pin and case-placement draft remain historical. The installer’s own version pin still applies. See the [December review](reports/2026-12-30-lane6.md) for evidence.

## Shipped State and Historical Authority

EXEC-SUBSET-CONTRACT Item 2a (`subset-profile-conformance`) closed 2026-10-20, certified (final-audit re-check 2026-10-19), then integrated with the merged epic Item 3 (agentic-mbse PR #32). It merged in sysml-codegen #22 (`0c4b0281`) and agentic-mbse #33 (`e268357f`). Commit `a3429411` is the later documentation merge #25. It checked the shared subset contract (`subset-profile/v2`) against what the generator actually does. Since 2026-10-21 (`retire-subset-profile`) the contract is gone and what remains here is the generator half: 246 cases with stored generator answers (all 154 formerly packaged in agentic-mbse now in `tests/fixtures/refusal_cases/`), a per-site account of every refusal, and detector-disable mutations. A change to the generator's accept/refuse behaviour fails a test here. Spec, design, plan, audit, evidence and the owner-gate drafts are retained at `c381fb00eb8e51248f68701e00ac997ebf2cd413:.project/active/subset-profile-conformance/`. The agentic-mbse gate receipt names codegen `ceb6796e`; the close touches only `.project/` and `docs/`.

[Coverage decisions](research/20261231-calculation-coverage.md) record RG-1, RG-2 and the scope of the unread-values check. Keyword members now compile. Calculations with identical short names register independently. String defaults cannot silently become null. Concrete descriptive Strings and their aliases produce notices. The general consumption check is still open.

The integration's L6 changes (verdict line naming `subset-profile/v2, subset-coverage/v2`, 70 follow-up sites) were superseded on 2026-10-21, when `retire-subset-profile` removed the subset profile from L6.

WRAP-SPLIT Item 3 (`study-layer-to-codegen`) closed 2026-10-12, certified with follow-ups, in [PR #20](https://github.com/1cFE/sysml-codegen/pull/20). The study layer ships from this repo: `install-commands` installs `run-study`, and `sysml-codegen study` runs the tools in `sysml_codegen.study` (P-007; ADRs 0015–0017). Its spec, design, plan, audit and evidence are retained at `4dfe275f9d90aa2f07824f48349f373df151ef03:.project/active/study-layer-to-codegen/`. fusion-tea's adoption runbook and its kit moved to agentic-mbse `.project/completed/20261012_study-layer-to-codegen/`. Follow-ups are in the backlog's "Study Layer" section.

ELABORATE-FIRST closed 2026-10-10 by owner direction after final independent certification of the bounded delivered architecture and downstream scope. The final epic, audit, and aggregate product-lens are retained at `0e43cc76179e21473c36f2b30d473a3cf9626c4a:.project/backlog/epic_elaborate_first_architecture.md` and `0e43cc76179e21473c36f2b30d473a3cf9626c4a:.project/backlog/epic_elaborate_first_architecture_audit.md`. Fresh audit checks: 195 licensed passes and 53 stock-runtime passes; 21 acceptance artifact hashes matched. Four broader evidence/process criteria and Item 1's historical-clean-base conjunct remain unchecked in the Git record. Full 35-coordinate lifecycle assurance and LC-SI-23 remain PARTIAL in the [source-identity map](reference/source-identity-reconciliation.md); diagnostic, deep-override, and array bounds retain their existing dispositions.

ELABORATE-FIRST Item 8 (`elaborator-downstream`) closed 2026-10-09 after independent bounded certification. Its spec, original owner review, product-lens resolutions, and audit are retained at `33405e81b1695cd90b302dc575742458ccad5310:.project/active/elaborator-downstream/`. Fixture/customer/guidance/documentation/reconciliation outcomes are complete at the recorded bounds; full 35-coordinate lifecycle assurance and LC-SI-23 remain PARTIAL. The final epic close is recorded above.

PR-readiness cleanup closed 2026-10-09 after independent certification. C1–C10 and scoped customer compatibility are complete; audit, owner rulings, and receipts are retained at `540826abd4cb55759fd80a731a65376e25ee8afa:.project/active/pr-readiness-cleanup/`. Archived default: 2,207 passed, nine historical parity gaps; stock TEAx: 96 passed. The local `pr-readiness-cleanup` branch carries implementation; companion/customer repair branches remain separately preserved. The post-close pre-PR gate (`a082db22a120f5fa420312f96881a59b71166cd5:.project/reports/20261009-pr-readiness-pre-pr.md`) passes; merged [codegen PR #16](https://github.com/1cFE/sysml-codegen/pull/16), and [companion guidance PR #17](https://github.com/1cFE/agentic-mbse/pull/17).

REPO-CLEANUP merged through PR #15 at `6872977541eae935d4be2789f48f723ffea7101b`. Its deletion rulings and replacement evidence remain in the decision/product registers and ledger; Git retains the removed working-state artifacts.

**stop-reinventing-the-parser CLOSED by owner direction** on 2026-08-19; PR #13 shipped it. The historical rev-3 audit remains `Needs Work`, rather than being rewritten as a passing verdict. Production identity is `8a758e9240707b58fe32a509c3b509941ca4fa01`; direct evidence child is `924eadfd12f39401a6ea8e578b405d4ba8833b51`. The later owner close ruling and final product-lens dispositions are historical authority, recorded in Git's parser-close/shipment records. Internal-defect diagnostic totality remains separately filed as `[DIAGNOSTIC-PROVENANCE-BY-CONSTRUCTION]`. The predecessor dependency is satisfied.

Numeric study evidence acceptance shipped in PR #14: real multi-output numbers, dependent single-output arithmetic, and reopened-study evidence use TEAx schema v3. That runtime repair changes no codegen production representation; current candidate execution must still name its immutable artifacts.

## Context and Follow-ons

[Backlog](backlog/BACKLOG.md) lists current capabilities, model debt, and diagnostic/assurance bounds. [Product promises](product/INDEX.md) and [builder decisions](adr/INDEX.md) retain their own authority grades. Historical logs and counts are recoverable from Git and linked research, not current acceptance claims.

The mental-alignment drafts remain uncommitted owner review material.

## Project Artifact Cleanup — 2026-10-11

[OWNER] Archive closed/deprecated work and delete completed artifacts no longer needed. [AGENT] Removed historical refactor plans, completed decision-harvest intermediates, obsolete January/February investigations and probes, copied reference sources, empty memory captures, closed epic files, and completed reports. Current contracts, decisions, product promises, live ledgers, later research, and outstanding backlog scopes remain. GAP-CLOSE's historical evidence gap remains recorded in the backlog.

The permanent pre-cleanup archive is Git `a082db22a120f5fa420312f96881a59b71166cd5`; retrieve a removed tracked file with `git show a082db22a120f5fa420312f96881a59b71166cd5:.project/<path>`. An exact temporary archive, including uncommitted updates to removed records, is `/tmp/sysml-codegen-project-cleanup-20261011/removed-artifacts.tar.gz`; its manifest and checksum are in the adjacent `receipt.json`. Original mental-alignment contents and the Git index are preserved.

Verification: 73 relevant tests passed; ledger path/surface checks passed; removed-file Git citations resolve and Markdown diff checks pass.

## Research Register Harvest — 2026-10-12

[OWNER] Review the remaining research reports deeply and move consequential information into ADR/product. All 39 reports were read and individually classified. New builder ADRs 0011–0014 capture exact graph identity/projection, exclusive semantic-evidence ownership, the owner-directed removal of unit guessing, and constraint-evaluation semantics. Existing product entries already capture the relevant implemented promises; no duplicate promises were filed. Original authority grades and current assurance limits remain intact.

The reports are archived at Git `aa35f06fb6b3bacfd42c7763a07a4ee4fdaafa57:.project/research/<filename>`; the exact backup, per-file review notes, and validation receipt are under `/tmp/sysml-codegen-research-review-20261012/`. Surviving citations name their immutable archive. Backlog anonymous-key/profile-parity claims now describe current verification questions rather than retired defects; CATF manual-acceptance tracking and the named C19 authoring guidance were corrected.

Verification: 321 focused tests passed with the license loaded; ledger path/surface and Markdown checks passed. Three independent source reviews found no material fidelity issues in the captures. Original mental-alignment drafts and Git index remain unchanged.
