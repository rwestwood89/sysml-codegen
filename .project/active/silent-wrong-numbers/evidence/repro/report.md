# Reproduction on main `cc6ac4d0`: silent-wrong-numbers

Run 2026-10-27 on branch `silent-wrong-numbers` at `3469c3b3`, whose `src/` and `tests/` are identical to main `cc6ac4d0` (`git diff --stat cc6ac4d0 HEAD -- src tests` is empty).

**Result in one line:** four of the five rows still build a different number from the model with exit 0 and no warning: the dotted override with an expression, the count from a redefined default, the plain membership list, and calc inputs written out of order. The fifth, the calc usage's own result expression, fails at run on a null input, and gives the definition's number (2.0, not 3.0) once that input is filled in by hand. The membership list written beside subsetting parts no longer gives a wrong number. U2 gives the right numbers.

## How each value was obtained

- **check / generate exit codes:** the CLI, `uv run --env-file /home/reid/src/agentic-mbse/.env sysml-codegen check --models <case>` and `generate --models <case> --output <case>/generated_code`. Driver: `scripts/drive.sh`. Each case folder holds `check.txt`, `generate.txt`, `exits.txt`.
- **Package value:** the generated package run once through real TEAx with its own inputs, by `.project/active/repeated-rollup-collision/evidence/double-count/scripts/run_pkg.py` (which calls `tests/execution/real_teax.py:124`) under `/home/reid/src/dc3/.venv/bin/python` with `PYTHONPATH=src:.:/home/reid/src/teax/packages/teax-simkit`. Each case's `values.txt` lists the package's inputs file and every output channel; `run.txt` is the raw run log. `scripts/values.py` reads the outputs.
- **Native SysIDE:** `syside.Compiler().evaluate_feature(feature, scope)` by `.project/active/repeated-rollup-collision/evidence/double-count/scripts/native.py`; `scripts/redefs.py` evaluates each redefining feature in its owner's scope and prints what it redefines; `scripts/native_result_expr.py` evaluates a calc usage's own result expression (method from agentic-mbse `b27427da:.project/active/generated-results-guidance/evidence/probes/run_phase_r.py:62-69`). Output in each case's `native.txt`. Native SysIDE does not expand multiplicities into copies, so for sums over a collection it is not a reference number (noted per row).
- **By hand:** from the model text and KerML/SysML, stated per row.

The generated packages and run trees (`generated_code/`, `run/`, `filled_v/scratch/`) are not committed; `scripts/drive.sh <case dir>` rebuilds them.

## Table

| Row / case | check | generate | Package (TEAx) | Native SysIDE | By hand | Verdict |
|---|---|---|---|---|---|---|
| Dotted override, expression: `dotted/nest_expr` (`:>> inner.x = q * 2.0`, q 8) | 0 | 0 | input `h__inner__x` 1.0, `h.t.r` 2.0 | redefining feature 16.0; `t.v` in scope `h` 1.0 | `inner.x` 16, `t.r` 32 | **reproduces** |
| … `dotted/nest_neg` (`= -5.0`) | 0 | 0 | input 1.0, `t.r` 2.0 | redefining feature -5.0 | -5, -10 | **reproduces** |
| … `dotted/xnest_const` (`= 2.0 * 4.0`) | 0 | 0 | input 1.0, `d.r` 2.0 | redefining feature 8.0 | 8, 16 | **reproduces** |
| … `dotted/xnest_neg` (`= -5.0`) | 0 | 0 | input 1.0, `d.r` 2.0 | -5.0 | -5, -10 | **reproduces** |
| … `dotted/xnest_other` (`= src.k`, k 7) | 0 | 0 | input 1.0, `d.r` 2.0 | 7.0 | 7, 14 | **reproduces** |
| control `dotted/nest_lit` (`= 5.0`) | 0 | 0 | input 5.0, `t.r` 10.0 | 5.0; `t.v` in `h` 1.0 | 5, 10 | agrees |
| control `dotted/xnest_deep2` (`:>> mid.inner.x = 5.0`) | 0 | 0 | input 5.0, `d.r` 10.0 | 5.0 | 5, 10 | agrees |
| control `dotted/xnest_indef` (dotted literal in a specializing def) | 0 | 0 | input 5.0, `d.r` 10.0 | 5.0 | 5, 10 | agrees |
| control `dotted/nest_block` (`part :>> inner { :>> x = q * 2.0; }`) | 0 | 0 | `inner.x` 16.0, `t.r` 32.0 | `t.v` in `h` 16.0 | 16, 32 | agrees |
| control `dotted/xnest_long` (block, `x = 2.0 * 4.0`) | 0 | 0 | `inner.x` 8.0, `d.r` 16.0 | `d.a` in `o::inner` 8.0 | 8, 16 | agrees |
| Default count, usage: `default_count/default_count_usage` (`:>> cell_count = 3` over `default := 2`) | 0 | 0 | 2 cells; `pack.total` 6.4 | `cell_count` in `pack` 3; `total` 3.2 (not expanded) | 3 cells, `total` 9.6 | **reproduces** |
| Default count, specializing def: `default_count/default_count_spec` | 0 | 0 | 2 cells | `cell_count` in `pack` 3, in `BigPack` 3 | 3 cells | **reproduces** |
| control `default_count/control_attribute_keyword` (usage writes `attribute :>> cell_count = 3`) | 0 | 0 | 2 cells; `total` 6.4 | 3 | 3 cells, 9.6 | also wrong |
| control `default_count/control_spec_attribute_keyword` (specializing def writes `attribute :>> cell_count = 3`) | 0 | 0 | 3 cells | 3 | 3 cells | agrees |
| Membership list only: `membership/list_only` (`part :>> servers = (a, b)`, a 15, b 20) | 0 | 0 | `servers[0]`, `servers[1]` at default 10; `rack.total` 20.0 | `servers` = [a, b]; `total` 35.0 | 35 | **reproduces** |
| Membership list with subsetting parts: `membership/list_with_subsets` (s7) | 0 | 0 | `server_1` 15, `server_2` 20; `total` 35.0 | 35.0 | 35 | **no longer reproduces** |
| Calc inputs out of order: `positional/positional_reversed` (`in b = small; in a = big;`, `r = a - b`) | 0 | 0 | `plant.result` 7.0 | -7.0 | -7 | **reproduces** |
| control `positional/positional_byname` (`in :>> b`, `in :>> a`) | 0 | 0 | 7.0 | 7.0 | 7 | agrees |
| Calc usage result expression: `result_expression/result_expression` (`calc m : Twice { in v = x; v * 3.0 }`, x 1) | 0 | 0 | run fails: input `fx__site__m__v` is `null` | usage expression 3.0; definition body 2.0 | see row notes | **reproduces** (loud at run) |
| … with `v` filled in by hand as 1.0: `result_expression/filled_v` | n/a | n/a | `site.m.r` 2.0 | 3.0 | see row notes | **silent wrong number** |
| U2 (finding only): `u2` (nested named subsets) | 0 | 0 | `rack_1.total` 25.0, `racks[0].total` 20.0, `site.total` 45.0 | 10.0 (not expanded) | 25, 20, 45 | agrees |

`check` printed `Generator: builds` with no warning for every case, and no `generate.txt` contains a warning.

## Row notes

### Dotted override with an expression

Still dropped. Every non-literal right-hand side (an expression, a negative number, a constant product, a reference to another part) leaves the package input at the base default 1.0. Literals, two-level dotted literals and dotted literals in a specializing definition are kept, and the block form keeps expressions. The cause recorded in the backlog row still holds at the same lines: the value builder skips features with no qualified name (`src/sysml_codegen/elaboration/elaborate.py:908`), and the deep-literal pass that reads dotted redefinitions skips non-literal expressions (`elaborate.py:1211-1214`). `scripts/redefs.py` shows the dotted feature has no qualified name and redefines the chain `['inner', 'x']`.

By hand: `:>> inner.x = q * 2.0` in `h` is a feature of `h` that redefines the chain `inner.x`, so within `h` the value of `inner.x` is `q * 2.0` = 16 (the redefining feature replaces the redefined one in the context of its owner). Native SysIDE gives 16.0 when it evaluates the redefining feature itself, but 1.0 when it evaluates `t.v` (`= inner.x`) in scope `h`. It gives 1.0 for the literal form too, which the generator already builds as 5.0, so SysIDE's evaluator does not follow a chain redefinition on read. Native SysIDE supports the right-hand side's value (16.0) but is not a reference for the downstream calc; the block form, which native evaluates to 16.0, is.

### Count read from a redefined Integer default

Still 2 cells in both forms. Cause found (not in the backlog row): the count is resolved by `_modeled_integer_bound` (`src/sysml_codegen/elaboration/occurrence.py:753`), which reads only the writers in `attributes_by_slot`. Two things keep the redefinitions out (output of `scripts/count_writers.py` in each case's `count_writers.txt`):

1. `attributes_by_slot` is built from `AttributeUsage` elements only (`occurrence.py:1213-1216`). A keyword-less `:>> cell_count = 3` is a `ReferenceUsage` in SysIDE, so it is never a writer. In both reproducers the only writer found is `Pack`'s default.
2. When the bound is written in a part def, only part-def writers are kept (`occurrence.py:785-822`). So even `attribute :>> cell_count = 3` in the usage `pack` is found and then dropped (control `control_attribute_keyword`: writers `Pack` and `pack`, result 2). In a specializing def the `attribute` form is chosen as most specific and builds 3 (control `control_spec_attribute_keyword`).

By hand: `cell_count` is 3 in `pack` (the redefinition's value), so `cells : Cell[cell_count]` holds 3 cells and `total` is 3 × 3.2 = 9.6. Native agrees on the count (3). Native's `total` 3.2 is not comparable because it does not expand the 3 cells.

### Written-out membership list

The list-only form still gives 20.0 (two default copies) where the model means 35. Native SysIDE evaluates `servers` in `rack` to `[s::rack::a, s::rack::b]` and `total` to 35.0. By hand: `part :>> servers = (a, b)` binds the values of `servers` in `rack` to `a` and `b` (a feature value is a binding), within multiplicity `[2]`, so `sum(servers.power)` = 15 + 20 = 35.

The form where `server_1` and `server_2` also subset `servers` (s7) now gives 35.0, because the named-subset-members fix (merged in `cc6ac4d0`) counts them as members. The list itself is still not read there: the number is right only because the subsetting says the same thing.

### Calc inputs written out of order without `:>>`

Still 7.0 where the model means -7.0. SysIDE parses `in b = small` as redefining `Sub::a`, the parameter at the same position, and `in a = big` as redefining `Sub::b` (`scripts/redefs.py` on the case; its value column shows `Sub::a` ← 3.0 and `Sub::b` ← 10.0). That is KerML's rule that an owned parameter with no explicit redefinition redefines the parameter at the same position. So `a` = 3 and `b` = 10, and `r = a - b` = -7. The generated pipeline wires by name instead: `a ← big`, `b ← small` (`positional/positional_reversed/pipeline.yaml`, copied from the generated package). In the source, a calc consumer's port takes the member's own declaration and name (`src/sysml_codegen/elaboration/elaborate.py:1978-1984`), while a constraint consumer's port takes the parser's effective formal. So constraints already bind by position (`tests/fixtures/modeled_default_fidelity/PROVENANCE.md:27-32`) and calcs do not.

The backlog row `[POSITIONAL-FORMAL-REDEFINITION]` says "current elaboration follows parser redefinition identity". For calc inputs that is not what the package does: the run shows by-name wiring and a different number from SysIDE's.

### Calc usage with its own result expression

At the model's own values the package fails before any module runs: `ValidationError … fx__site__m__v Input should be a valid number [input_value=None]` (`result_expression/result_expression/run.txt`). The input `v` is not bound to `x`, and `x` gets no entry point, as the backlog row says.

Filled in by hand (`result_expression/filled_v/`): the package was run unchanged, with a replacement inputs file `fx_params.json` holding `fx__site__m__v: 1.0` (the value of `site.x`), by `scripts/run_with_inputs.py`. That script makes the same calls as `tests/execution/real_teax.py:124-142` but points the pipeline's entry point at the replacement file. Editing the package's own inputs file fails the seal check (`SealVerificationError … TAMPER(inputs/fx_params.json)`), so that route was not used. Result: `site.m.r` = 2.0, the definition's `2.0 * v`. Native SysIDE gives 3.0 for the usage's own expression `v * 3.0`. So once a modeller fills in the null input, the package returns a number with no warning, and it is not the usage's.

By hand: my reading is that the usage carries two bindings on the same result: its own result expression (`v * 3.0`, 3.0) and the definition's `return r : Real = 2.0 * v` (2.0), which it inherits. With `v` = 1 they disagree, so the model has no consistent value. I did not check this reading against the KerML text. Either way, the package's 2.0 silently takes one of the two, and SysIDE takes the other.

### U2: nested named subsets (finding only)

`/tmp/claude-1000/-home-reid-src-agentic-mbse/9366fe1c-453c-484d-b30e-782bbdd1390c/scratchpad/u2/m.sysml`, copied to `u2/m.sysml`. `check` and `generate` exit 0. The package builds `rack_1` (with `server_1` at 15 and one unnamed server copy at 10) and one unnamed rack `racks[0]` (two servers at 10): `rack_1.total` 25.0, `racks[0].total` 20.0, `site.total` 45.0. That matches the expected 25, 20 and 45. Native SysIDE gives 10.0 for both totals because it does not expand copies, so it is not a reference here. Not in the spec.

## Not checked

- Whether any other model in the fixture corpus, in dc3 or in fusion-tea uses these shapes. No corpus scan was run.
- The KerML text behind the result-expression row's "two bindings" reading.
- A membership list that disagrees with its subsetting parts (for example `servers = (server_1)` beside two subsets).
- Calc inputs out of order where the usage writes fewer inputs than the definition, or a name the definition does not have.
- The membership list inside a part def rather than a usage; a usage that redefines both the count and the collection.
