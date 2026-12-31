#!/bin/bash
set -euo pipefail
# usage: teax_sample.sh <new out dir> <model dir>...
R=/home/reid/src/sysml-codegen
cd "$R"
set -a; . /home/reid/src/agentic-mbse/.env; set +a
PYTHONPATH=$R/src:$R:/home/reid/src/teax/packages/teax-simkit /home/reid/src/dc3/.venv/bin/python -c 'import sysml_codegen; print("sysml_codegen from", sysml_codegen.__file__)'
PYTHONPATH=$R/src:$R:/home/reid/src/teax/packages/teax-simkit /home/reid/src/dc3/.venv/bin/python /tmp/claude-1000/-home-reid-src-agentic-mbse/9366fe1c-453c-484d-b30e-782bbdd1390c/scratchpad/audit/teax_sample.py "$@"
