#!/bin/bash
# Stage 6: the EnergyPlus data-center model under every IT-load schedule (67 annual runs, a few minutes each).
# usage: 06_datacenter_runs.sh [schedule.csv ...]        JDC = number of parallel runs (default 8)
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
mkdir -p runs/dc
for s in ${@:-$(ls data/schedules/*.csv | grep -v "file.csv")}; do b=$(basename $s .csv); c=${b%%__*}
  [ -f runs/dc/$b/dc_hourly.csv ] && continue
  echo "$PY src/run_dc.py $c $s runs/dc/$b --ups 0.96"
done | xargs -P ${JDC:-8} -I{} sh -c '{}'
echo "data-center runs with results: $(ls runs/dc/*/dc_hourly.csv 2>/dev/null | wc -l)"
