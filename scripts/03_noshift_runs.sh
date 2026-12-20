#!/bin/bash
# Stage 3: one 1 kW server in every eligible home, no load shifting (9,674 simulations), and the same with cooling
# capacity oversized by 40% (9,674). All eligible homes are simulated so that the host selection can be varied
# afterwards (top third by PV surplus, other shares, random hosts).   usage: 03_noshift_runs.sh [city ...]
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
$PY src/make_noshift_schedules.py || exit 1
for c in ${@:-$CITIES}; do
  run_homes homes_${c}__infl_fb50     $S/elig_$c.csv      $M/${c}__infl_fb50.yml
  run_homes homesac40_${c}__infl_fb50 $S/elig_ac40_$c.csv $M/${c}__infl_fb50.yml
done
