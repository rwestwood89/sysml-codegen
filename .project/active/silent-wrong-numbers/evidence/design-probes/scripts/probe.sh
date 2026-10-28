#!/bin/bash
set -euo pipefail
# usage: probe.sh <case dir>...  Runs check and generate into <case>/check.txt, <case>/generate.txt, <case>/generated_code.
# Refuses any case outside design-probes and any case whose generated_code already exists. Deletes nothing.
R=/home/reid/src/sysml-codegen
CASES=()
for arg in "$@"; do CASES+=("$(realpath -e "$arg")"); done
for c in "${CASES[@]}"; do
  case "$c" in */silent-wrong-numbers/evidence/design-probes/*) ;; *) echo "refusing: $c"; exit 1;; esac
  if [ -e "$c/generated_code" ]; then echo "refusing: $c/generated_code exists"; exit 1; fi
  cd "$R"
  uv run --env-file /home/reid/src/agentic-mbse/.env sysml-codegen check --models "$c" > "$c/check.txt" 2>&1 && ce=0 || ce=$?
  uv run --env-file /home/reid/src/agentic-mbse/.env sysml-codegen generate --models "$c" --output "$c/generated_code" > "$c/generate.txt" 2>&1 && ge=0 || ge=$?
  echo "check_exit=$ce generate_exit=$ge" > "$c/exits.txt"
  echo "== $(basename "$c") check=$ce gen=$ge"
done
