#!/bin/bash
set -euo pipefail
# usage: run.sh <src root> <out dir> <folder>[+<folder>...]...
# For each fusion-tea design folder (a+b means two designs together), builds a folder of file
# symlinks (the design's .sysml files plus models/library) under <out dir>/<name>/links, runs
# `sysml-codegen check` with the given src root, and, when check exits 0, `generate` into
# <out dir>/<name>/generated. Adapted from design-review-probes/scripts/fusion_per_design.sh.
# fusion-tea is only read. Deletes nothing; refuses if <out dir>/<name> already exists.
SRC=$1; OUT=$2; shift 2
R=/home/reid/src/sysml-codegen
F=/home/reid/src/fusion-tea/models
set -a; . /home/reid/src/agentic-mbse/.env; set +a
CLI=(env "PYTHONPATH=$SRC" "$R/.venv/bin/python" -c 'import sys; from sysml_codegen.cli import main; sys.argv[0]="sysml-codegen"; main()')
mkdir -p "$OUT"
env "PYTHONPATH=$SRC" "$R/.venv/bin/python" -c 'import sysml_codegen; print("sysml_codegen from", sysml_codegen.__file__)' | tee -a "$OUT/summary.txt"
cd "$R"
for n in "$@"; do
  name=${n//+/_and_}
  D="$OUT/$name"
  if [ -e "$D" ]; then echo "refusing: $D exists"; exit 1; fi
  L="$D/links"
  mkdir -p "$L/design" "$L/library"
  IFS='+' read -r -a parts <<< "$n"
  for part in "${parts[@]}"; do
    (cd "$F/designs/$part" && find . -name '*.sysml') | while read -r p; do mkdir -p "$L/design/$part/$(dirname "$p")"; ln -s "$F/designs/$part/$p" "$L/design/$part/$p"; done
  done
  (cd "$F/library" && find . -name '*.sysml') | while read -r p; do mkdir -p "$L/library/$(dirname "$p")"; ln -s "$F/library/$p" "$L/library/$p"; done
  "${CLI[@]}" check --models "$L" > "$D/check.txt" 2>&1 && ce=0 || ce=$?
  ge=skipped
  if [ "$ce" = 0 ]; then
    "${CLI[@]}" generate --models "$L" --output "$D/generated" > "$D/generate.txt" 2>&1 && ge=0 || ge=$?
  fi
  echo "== $n check_exit=$ce generate_exit=$ge $(grep -m1 -o 'ERROR: .\{0,220\}' "$D/check.txt" || true)" | tee -a "$OUT/summary.txt"
done
