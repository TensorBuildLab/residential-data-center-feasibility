#!/bin/bash
# Stage 1 (optional; the result is shipped in data/samples): draw the national ResStock sample of 2,000,000
# dwellings and build the samples of the ten cities. About one hour and 3 GB.
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
set -e
if [ ! -f runs/samp_cities/buildstock.csv ]; then
  $PY src/make_config.py --name samp_cities --n 2000000
  buildstock_local --samplingonly runs/configs/samp_cities.yml
  mkdir -p runs/samp_cities
  cp "${RESSTOCK_DIR:-tools/resstock}/project_national/housing_characteristics/buildstock.csv" runs/samp_cities/buildstock.csv
fi
$PY src/make_city_samples.py            # city_<city>.csv, pv_<city>.csv, meta.csv
$PY src/make_city_samples.py combine    # all_city.csv, all_pv.csv, all_elig.csv, all_elig_ac40.csv
$PY src/split_samples.py                # elig_<city>.csv, elig_ac40_<city>.csv
