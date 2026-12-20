#!/bin/bash
# Smoke test of the installation (about five minutes): four host homes of Denver with a server under the
# PV-following schedule, and the data-center model under the same schedule. The results are compared with the same
# simulations of the paper.
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
[ -f $S/host_denver.csv ] || scripts/unpack_inputs.sh
$PY src/measure_yml.py > /dev/null
mkdir -p runs/smoke && head -5 $S/host_denver.csv > runs/smoke/host4.csv
rm -rf data/processed/smoke_denver_pv runs/smoke_denver_pv runs/smoke_dc
J=4 run_homes smoke_denver_pv runs/smoke/host4.csv $M/denver__pv_fb50.yml || { echo "home simulations failed: see runs/configs/smoke_denver_pv.console.log"; exit 1; }
$PY src/run_dc.py denver data/schedules/denver__pv_fb50.csv runs/smoke_dc --ups 0.96 || { echo "data-center run failed: see runs/smoke_dc/ep.log"; exit 1; }
$PY src/smoke_check.py
