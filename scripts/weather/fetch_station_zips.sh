#!/bin/bash
# TMY3 station archives from climate.onebuilding.org for the 13 counties of the study (12 stations), saved in
# tools/weather/tmy3_stations/zips. Their .ddy files give the design days of the data-center model, and their
# .epw files are the weather files used for the paper (see scripts/weather/build_paper_weather.py).
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
OUT=$ROOT/tools/weather/tmy3_stations/zips; mkdir -p "$OUT"; cd "$OUT"
BASE=https://climate.onebuilding.org/WMO_Region_4_North_and_Central_America/USA_United_States_of_America
tail -n +2 "$ROOT/data/weather/county_stations.csv" | awk -F, '{print $NF}' | sort -u | while read f; do
  [ -f "$(basename $f)" ] || curl -s --fail --max-time 120 -O "$BASE/$f"
  unzip -tq "$(basename $f)" > /dev/null
done
echo "$(ls | wc -l) station archives in $OUT"
