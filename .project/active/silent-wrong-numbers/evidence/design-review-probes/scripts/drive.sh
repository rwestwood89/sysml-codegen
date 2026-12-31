#!/bin/bash
set -euo pipefail
# usage: drive.sh <case dir>...   (each holds model.sysml). Copy of evidence/repro/scripts/drive.sh restricted to design-review-probes.
# Writes check.txt, generate.txt, exits.txt, generated_code/, run/, run.txt. Deletes nothing; refuses if outputs exist.
R=/home/reid/src/sysml-codegen
D=$R/.project/active/repeated-rollup-collision/evidence/double-count
CASES=()
for c in "$@"; do CASES+=("$(realpath -e "$c")"); done
cd "$R"
for c in "${CASES[@]}"; do
  case "$c" in */silent-wrong-numbers/evidence/design-review-probes/*) ;; *) echo "refusing: $c"; exit 1;; esac
  for old in "$c/generated_code" "$c/run"; do
    if [ -e "$old" ]; then echo "refusing: $old exists"; exit 1; fi
  done
  uv run --env-file /home/reid/src/agentic-mbse/.env sysml-codegen check --models "$c" > "$c/check.txt" 2>&1 && ce=0 || ce=$?
  uv run --env-file /home/reid/src/agentic-mbse/.env sysml-codegen generate --models "$c" --output "$c/generated_code" > "$c/generate.txt" 2>&1 && ge=0 || ge=$?
  echo "check_exit=$ce generate_exit=$ge" > "$c/exits.txt"
  if [ "$ge" -eq 0 ]; then
    (set -a; . /home/reid/src/agentic-mbse/.env; set +a
     PYTHONPATH=$R/src:$R:/home/reid/src/teax/packages/teax-simkit /home/reid/src/dc3/.venv/bin/python "$D/scripts/run_pkg.py" "$c/generated_code" generated_code "$c/run") > "$c/run.txt" 2>&1 || true
  else
    echo "not generated" > "$c/run.txt"
  fi
  echo "== $(basename "$c") check=$ce gen=$ge"; grep -v -e params -e manifest "$c/run.txt" | tail -8 || true
done
