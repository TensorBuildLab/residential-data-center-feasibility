#!/bin/bash
# Unpack the samples shipped with the repository (data/samples/*.csv.gz) and derive the per-city samples of the
# eligible homes. After this step the simulations can start without drawing the national sample again.
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
for f in $S/*.csv.gz; do [ -f "${f%.gz}" ] || gunzip -k "$f"; done
$PY src/split_samples.py
$PY src/measure_yml.py
