# Follow-up for fusion-tea: bind 125 calc inputs by name

**What this is.** With sysml-codegen's `silent-wrong-numbers` Phase 7, 125 calc inputs in fusion-tea are refused: each is written without `:>>`, under a name that differs from the parameter SysIDE binds it to by position. Five design folders that generate on main stop at `check` (`evidence/fusion/receipt.md`). The fix is to write `:>>` in front of each of those inputs, which binds it by name. That is what fusion-tea's migration ledger already assumed ("Binding is by name, so no number moves", `models/stellarator_migration_ledger.md:36-39`), and what main's generator did.

**Files.**

- `fusion-tea-byname-inputs.patch`: the change, against fusion-tea `f96ad312c`, paths from the repo root. 9 files, 125 lines, each `in <name> = …;` becoming `in :>> <name> = …;`. Nothing else changes. Apply with `git -C /home/reid/src/fusion-tea apply <this folder>/fusion-tea-byname-inputs.patch`; `git apply --check` accepts it at `f96ad312c`.
- `fusion-tea-byname-inputs.txt`: the 125 inputs, one per line, as `<file>:<line> <input>`, taken from the Phase 7 refusal messages (`evidence/fusion/phase7/*/check.txt`, local outputs, not committed). `root-0/design/` is `models/designs/` and `root-0/library/` is `models/library/`.

**The inputs, by usage.**

| File | Usage | Inputs |
|---|---|---|
| `models/designs/aries_cs_integrated/plant.sysml` | `aries_integrated_plant::heat_exchangers::evaluate` | 2 |
| `models/designs/aries_cs_integrated/plant.sysml` | `aries_integrated_plant::plant_ledger::evaluate` | 57 |
| `models/designs/aries_cs_transfer/constituent_inventory.sysml` | `aries_constituent_inventory::full::recipe`, `::behind_divertor::recipe`, `::tapered::recipe` | 8 each |
| `models/designs/aries_cs_transfer/constituent_inventory.sysml` | `aries_constituent_inventory::reference_blanket_subset::totals` | 14 |
| `models/designs/combinations/combinations_plasma_chain.sysml` | `combinations_plasma_chain::plasma_chain::heat_exchangers::evaluate` | 2 |
| `models/designs/combinations/combinations_loop_brayton.sysml` | `combinations_loop_brayton::loop_brayton::heat_exchangers::evaluate` | 2 |
| `models/designs/component_alternatives/plant.sysml` | `component_alternatives::plant::heat_exchangers::evaluate` | 2 |
| `models/designs/costed_loop_brayton/costed_loop_brayton.sysml` | `costed_loop_brayton::plant::heat_exchangers::evaluate` | 2 |
| `models/designs/whole_plant_conversion/plant.sysml` | `whole_plant_conversion::plant::heat_exchangers::evaluate` | 2 |
| `models/designs/generic_mfe/mfe_plant.sysml` | `mfe_plant::'MFE Power Plant'::supplementary` | 6 |
| `models/library/cost_structure/mfe_power_core.sysml` | `mfe_power_core::Divertor::divheat` | 12 |

Every one of the 125 names is a parameter of its definition (`evidence/design-review-probes/fusion_readings/readings.txt`, `rename=0` on every usage), so `:>>` binds each to the parameter of the same name.

**What the patch does, checked.** Applied to an archived copy of fusion-tea `f96ad312c` and run per design folder with the branch's `src/` (`72042ecf`):

- the nine folders that generate on main check 0 and generate 0, and every generated package is byte-identical to main's;
- `aries_cs_transfer` and `aries_cs_integrated+aries_cs_transfer` refuse at `check` with main's first error, the unrelated `SI_RENDERING_COLLISION`.

So on generated output the patch changes nothing compared with main. It changes what native SysIDE reads for the 20 inputs where the by-position and by-name sources differ (`plasma_chain` heat exchangers 2, `divheat` 12, `supplementary` 6) and the 97 in the `aries_*` folders, which do not generate: SysIDE's evaluation of the model now agrees with the generated package. That is a correction, not a change of intent.

**Sequencing.** The patch works on main too. Run with main's `src/` (`cc6ac4d0`) on the patched copy, the nine folders generate packages byte-identical to main's unpatched ones, and the `aries_*` folders stop at the same `SI_RENDERING_COLLISION`. So fusion-tea can apply it before, with, or after the sysml-codegen merge without any change in its generated output. Which order is the owner's call (design Q1b, `design.md:194`, not answered in this item's record). The design recommends landing it together with the merge; since it is safe on main, landing it first also works and means fusion-tea's folders never stop generating.

**Also worth changing in fusion-tea.** The ledger's rationale "Binding is by name, so no number moves" (rows 1-4, `models/stellarator_migration_ledger.md:36-39`) holds for those usages only once their inputs are written with `:>>`. Row 4's usage, `supplementary`, is in the patch. Rows 1-3's usages (`geom`, `rb`, `wall_load_calc`) are not refused by Phase 7, so their names already match their positions.

**Not checked.** The patched models were not run through native SysIDE evaluation, and the generated packages were not run end to end in TEAx (the changed modules call handwritten stubs).
