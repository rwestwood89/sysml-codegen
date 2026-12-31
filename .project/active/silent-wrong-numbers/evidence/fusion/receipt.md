# fusion-tea receipt (silent-wrong-numbers, Phase 8)

**The answer.** With Phase 7 in place, five fusion-tea folders that generate on main now refuse at `check`, because 125 calc inputs (the same set across all folders) are written without `:>>` under a name that is not the parameter SysIDE binds them to. The two `aries_*` folders were refused on main and still are; only the first reason changes. The other four folders are byte-identical to main. Adding `:>>` to those 125 inputs (`follow-ups/fusion-tea-byname-inputs.patch`) brings every folder back to main's exit, and every generated package back to main's bytes.

## How it was run

- fusion-tea `f96ad312c`, read only. `evidence/fusion/run.sh <src root> <out> <folder>...` builds a folder of links per design folder (plus `models/library`), runs `check`, and `generate` when `check` exits 0.
- Base: main `cc6ac4d0` src, `evidence/fusion/base/`. Branch: `72042ecf` src, `evidence/fusion/final/` (identical to `phase7/`). Comparison: `evidence/fusion/final-vs-base.txt`.
- Phase 6 alone (Phase 7 not yet applied): `evidence/fusion/phase6/`, wiring comparison in `phase6-wiring.txt`.

## Per folder

| Folder | Main check / generate | Branch check / generate | Branch vs main |
|---|---|---|---|
| `combinations` | 0 / 0 | 1 / skipped | newly refused (Phase 7) |
| `component_alternatives` | 0 / 0 | 1 / skipped | newly refused (Phase 7) |
| `costed_loop_brayton` | 0 / 0 | 1 / skipped | newly refused (Phase 7) |
| `whole_plant_conversion` | 0 / 0 | 1 / skipped | newly refused (Phase 7) |
| `stellarator_09+generic_mfe` | 0 / 0 | 1 / skipped | newly refused (Phase 7) |
| `generic_mfe` | 0 / 0 | 0 / 0 | byte-identical |
| `generic_ife` | 0 / 0 | 0 / 0 | byte-identical |
| `hif_ife+generic_ife` | 0 / 0 | 0 / 0 | byte-identical |
| `magnet_materials` | 0 / 0 | 0 / 0 | byte-identical |
| `aries_cs_transfer` | 1 / skipped | 1 / skipped | still refused; first reason changes |
| `aries_cs_integrated+aries_cs_transfer` | 1 / skipped | 1 / skipped | still refused; first reason changes |

No folder's output names any of the other new reasons (dotted writers, count writers, membership list, result expression): `final-vs-base.txt`, last line.

## Usages that newly refuse (Phase 7, `elaboration_calc_input_name_not_formal`)

Every renamed input is reported in one run. The count is the number of inputs refused in that usage.

| Folder | Usage | Inputs |
|---|---|---|
| `combinations` | `combinations_plasma_chain::plasma_chain::heat_exchangers::evaluate` | 2 (`pbli_available_in`, `divertor_available_in`) |
| `combinations` | `combinations_loop_brayton::loop_brayton::heat_exchangers::evaluate` | 2 (same two) |
| `component_alternatives` | `component_alternatives::plant::heat_exchangers::evaluate` | 2 (same two) |
| `costed_loop_brayton` | `costed_loop_brayton::plant::heat_exchangers::evaluate` | 2 (same two) |
| `whole_plant_conversion` | `whole_plant_conversion::plant::heat_exchangers::evaluate` | 2 (same two) |
| `stellarator_09+generic_mfe` | `mfe_power_core::Divertor::divheat`, built as `stellarator_09::stellaris::divertor::divheat` | 12 |
| `stellarator_09+generic_mfe` | `mfe_plant::'MFE Power Plant'::supplementary`, built as `stellarator_09::stellaris::supplementary` | 6 |

The full list of inputs, with file and line, is `follow-ups/fusion-tea-byname-inputs.txt`.

## What main built for those usages

Main wired each input by its own name; SysIDE binds an unprefixed input by position. Where the two readings take different sources, main built a number SysIDE does not give for the model. No number was run in TEAx for these: the changed modules call handwritten stubs, so "different number" here means the input is fed from a different source.

| Usage | By-position and by-name sources | Main |
|---|---|---|
| `combinations_plasma_chain::…::heat_exchangers::evaluate` | differ (2 of 2): pbli and divertor delivered heat swap | built SysIDE's opposite reading |
| `mfe_power_core::Divertor::divheat` | differ (12 of 12) | built SysIDE's opposite reading |
| `mfe_plant::'MFE Power Plant'::supplementary` | differ (6 of 6) | built SysIDE's opposite reading |
| `heat_exchangers::evaluate` in `combinations_loop_brayton`, `component_alternatives`, `costed_loop_brayton`, `whole_plant_conversion` | **same** (2 of 2): both inputs are fed from one source, so the swap changes names only | built the same number SysIDE gives; refused now only because the names do not say which reading is meant |

So the spec's two outcomes ("SysIDE's opposite number or crashing at run") cover three of the seven newly refused usages. The four same-source `heat_exchangers::evaluate` usages are a third kind: main's number was right, and they are refused for the written names alone. Not checked: whether main's packages for these folders run end to end, so a crash at run is not ruled out.

## Phase 6 alone (the "build by position" reading)

If Phase 7 is reverted, the five folders generate again (exit 0) and these usages change their inputs' sources from main, with no warning, which is the cost of the owner's "build by position" alternative: `combinations_plasma_chain::…::heat_exchangers::evaluate` (2 inputs), `stellarator_09::stellaris::divertor::divheat` (12) and `stellarator_09::stellaris::supplementary` (6). The four same-source `heat_exchangers::evaluate` usages change input names only, not numbers. Detail: `plan.md`, Phase 6 notes, and `phase6-wiring.txt`.

## The two `aries_*` folders

| Folder | Main first error | Branch first error |
|---|---|---|
| `aries_cs_transfer` | `SI_RENDERING_COLLISION`: distinct aliases render as `fuel_system`/`exhaust_atoms_s` (projection) | `SI_BINDING_AMBIGUOUS`: the four `aries_constituent_inventory` usages (`full::recipe` 8, `behind_divertor::recipe` 8, `tapered::recipe` 8, `reference_blanket_subset::totals` 14) |
| `aries_cs_integrated+aries_cs_transfer` | `SI_RENDERING_COLLISION`: distinct aliases render as `compressor_2`/`temperature_out` (projection) | `SI_BINDING_AMBIGUOUS`: the same four usages, plus `aries_integrated_plant::heat_exchangers::evaluate` (2) and `aries_integrated_plant::plant_ledger::evaluate` (57) |

Both refused before and still refuse. The first reason moves because elaboration diagnostics are reported before projection runs; design D5 expected the projection error to stay first. Accepted by the coordinator on 2026-10-28 (aries already refused; only the first reason changed). With the `:>>` patch applied, both folders stop at main's `SI_RENDERING_COLLISION` again, with the same first message.

## `generic_mfe` alone

`generic_mfe` alone still generates, byte-identical to main. The plan listed it among the folders to refuse, but on its own it instantiates no MFE plant: its package holds constraints only, so no calc usage is built and no input is checked. The usages it defines (`mfe_plant::'MFE Power Plant'::supplementary`) refuse where `stellarator_09` instantiates them. Accepted by the coordinator on 2026-10-28.

## Is `mfe_power_core::Divertor` (`divheat`) instantiated?

Yes. Design Appendix A left this open. `stellarator_09+generic_mfe` builds it as `stellarator_09::stellaris::divertor::divheat`; on main it generated with its 12 inputs fed by name, which SysIDE reads by position (12 of 12 differ). No other folder instantiates it.

## With the `:>>` fix applied

The patch `follow-ups/fusion-tea-byname-inputs.patch` prefixes the 125 inputs with `:>>` and changes nothing else. Applied to an archived copy of fusion-tea `f96ad312c` (`/tmp/claude-1000/swn-fusion-fix/b/models`) and run with the branch `src/`:

- the nine folders that generate on main check 0 and generate 0, and every generated package is byte-identical to main's (`diff -rq` against `evidence/fusion/base/<folder>/generated`, all empty);
- the two `aries_*` folders check 1 with main's first error (`SI_RENDERING_COLLISION`, same message).

The same patched copy run with main's `src/` (`cc6ac4d0`) gives the same result: nine packages byte-identical to main's unpatched ones, and the two `aries_*` folders at `SI_RENDERING_COLLISION`. So the patch is safe to apply before or after the merge.

`git -C /home/reid/src/fusion-tea apply --check` accepts the patch; fusion-tea was not changed.
