# Phase 0 baseline

What main `cc6ac4d0` does before any edit. Every later phase compares against these files. Recorded 2026-10-28.

## Trees and commits

- **Base source:** detached worktree of `cc6ac4d0` at `/tmp/claude-1000/swn-base-cc6ac4d0` (left in place for later phases). `git diff --stat cc6ac4d0 fe71f17d -- src tests` is empty, so the branch's default lane at `fe71f17d` is main's.
- **dc3:** `8bfdc28` (HEAD, "cost-optimal-sizing: archives kept outside git; goal close").
- **fusion-tea:** `f96ad312c` (HEAD).
- Interpreter: this checkout's `.venv/bin/python` (Python 3.12.3); `sysml_codegen.__file__` printed on each run to confirm which tree ran.

## Default lane (licensed)

`uv run --extra dev pytest tests/ -q -p no:cacheprovider -rfEs` with the agentic-mbse license: 9 failed, 8880 passed, 11 skipped, 152 deselected, 1 xfailed (`lane-summary.txt`).

- `failing.txt`: the 9 failing IDs. All are environmental, not model behaviour: eight `tests/unit/test_check_ledger_4a.py` tests run `git diff` against commit `1672c57`, which this clone does not have (exit 128); one `tests/study/test_study_cli.py` case expects an argparse message wording that differs on this Python.
- `skipped.txt`: the 11 skips (historical parity goldens absent; two refused-by-design snapshots).

## Lint and types

- `mypy src/`: no issues in 90 files (`mypy.txt`).
- `ruff check src/ tests/`: **not clean on main**, 95 findings (`ruff.txt`), all in `tests/` (study tests, a vendored station fixture package, conformance goldens). The phase exit check therefore reads "no new ruff finding", not "ruff clean".

## Whole corpus

`PYTHONPATH=/tmp/claude-1000/swn-base-cc6ac4d0/src:. .venv/bin/python .project/active/named-subset-members/evidence/scripts/corpus_all.py <out>`, run twice into `evidence/corpus/base-a` and `evidence/corpus/base-b` (per-root status lists `base-a.status.txt`, `base-b.status.txt`; trees not committed).

- 478 roots: 197 generated, 281 refused, 0 crashed.
- `diff -rq base-a base-b`: empty. `base-a` is the base.

## Refusal records

`uv run --all-extras python scripts/refusal_records.py compare`: 0 of 181 entries differ (`refusal-records.txt`).

## dc3

`git -C /home/reid/src/dc3 archive 8bfdc28 models exploration/ac_dc_baseline/dc3_baseline` into `/tmp/claude-1000/swn-dc3-8bfdc28/src`, generated with the base source, `--package-name dc3_baseline` and the license from `/home/reid/src/dc3/.env` into `/tmp/claude-1000/swn-dc3-8bfdc28/base`.

- Generate exit 0 (`../dc3/base-generate.txt`).
- `diff -rq` against the archived committed `exploration/ac_dc_baseline/dc3_baseline`: empty. At `8bfdc28`, dc3's committed baseline matches its models again (named-subset-members had found it drifted at `8b9fcaf`).

## fusion-tea per folder

`evidence/fusion/run.sh <src root> <out dir> <folder>...` (adapted from `design-review-probes/scripts/fusion_per_design.sh`; runs `check`, and `generate` when `check` exits 0). Base run into `evidence/fusion/base/` (`summary.txt` committed; links and generated packages not).

| Folder | check | generate |
|---|---|---|
| combinations, component_alternatives, costed_loop_brayton, generic_mfe, whole_plant_conversion, generic_ife, magnet_materials, stellarator_09+generic_mfe, hif_ife+generic_ife | 0 | 0 |
| aries_cs_transfer | 1, `SI_RENDERING_COLLISION` (`fuel_system`/`exhaust_atoms_s`) | not run |
| aries_cs_integrated+aries_cs_transfer | 1, `SI_RENDERING_COLLISION` (`compressor_2`/`temperature_out`) | not run |

These equal `design-review-probes/fusion_per_design/summary.txt` for the same folders (that file's first `+` runs failed on a link-path encoding of `+`; its later runs, which this script's `_and_` naming matches, are the ones compared).

## Repos read only

`git status --porcelain` in dc3 and agentic-mbse is not empty, but only with untracked research notes that this work did not create (`dc3: knowledge/research/20261028-time-driven-simulation-sysml.html`; agentic-mbse: two `.project/research/20261028-*` notes). fusion-tea is clean.
