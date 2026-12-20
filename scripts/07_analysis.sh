#!/bin/bash
# Stage 7: from the extracted simulations to the tables and figures of the paper (results/, figures/).
# Needs data/processed (stages 2, 3, 5) and runs/dc (stage 6), and about 100 GB of memory.
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
set -e
$PY src/analyze.py | grep -v "^  skip"      # results/summary.csv, hosts.csv, group.csv, monthly.csv, hourly_<city>.npz, ...
$PY src/robust.py                           # results/robust.csv (robustness cases)
scripts/tables_and_figures.sh
