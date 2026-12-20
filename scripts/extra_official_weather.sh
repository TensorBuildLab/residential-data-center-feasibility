#!/bin/bash
# Extra (not part of the paper's results): the host homes of the five main cities, with and without a server and
# without load shifting, simulated with the official county weather archive instead of the weather files of the
# paper (3,286 simulations). See docs/DATA.md, section "Weather".
export WEATHER_ZIP="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/tools/weather/Buildstock_TMY3_FIPS.zip"
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
for c in $MAIN; do
  run_homes wxoff_${c}__base $S/host_$c.csv
  run_homes wxoff_${c}__infl $S/host_$c.csv $M/${c}__infl_fb50.yml
done
$PY src/weather_sensitivity.py
