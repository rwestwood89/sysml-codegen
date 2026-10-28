#!/bin/bash
set -euo pipefail
# usage: fusion_per_design.sh <design name>[+<design name>...]...   (a+b checks two designs together)
# For each fusion-tea design, builds a folder of file symlinks (the design's .sysml files plus models/library)
# under design-review-probes/fusion_per_design/links/<name>, then runs `sysml-codegen check` on it.
# fusion-tea is only read. Deletes nothing; refuses if the link folder already exists.
R=/home/reid/src/sysml-codegen
F=/home/reid/src/fusion-tea/models
OUT=$R/.project/active/silent-wrong-numbers/evidence/design-review-probes/fusion_per_design
mkdir -p "$OUT/links"
cd "$R"
for n in "$@"; do
  L="$OUT/links/${n//+/_and_}"
  if [ -e "$L" ]; then echo "refusing: $L exists"; exit 1; fi
  mkdir -p "$L/design" "$L/library"
  IFS='+' read -r -a parts <<< "$n"
  for part in "${parts[@]}"; do
    (cd "$F/designs/$part" && find . -name '*.sysml') | while read -r p; do mkdir -p "$L/design/$part/$(dirname "$p")"; ln -s "$F/designs/$part/$p" "$L/design/$part/$p"; done
  done
  (cd "$F/library" && find . -name '*.sysml') | while read -r p; do mkdir -p "$L/library/$(dirname "$p")"; ln -s "$F/library/$p" "$L/library/$p"; done
  uv run --env-file /home/reid/src/agentic-mbse/.env sysml-codegen check --models "$L" > "$OUT/${n//+/_and_}.check.txt" 2>&1 && ce=0 || ce=$?
  echo "== $n check_exit=$ce $(grep -m1 -o 'ERROR: .\{0,220\}' "$OUT/${n//+/_and_}.check.txt" || true)" | tee -a "$OUT/summary.txt"
done
