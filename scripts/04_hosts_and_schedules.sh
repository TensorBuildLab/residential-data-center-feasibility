#!/bin/bash
# Stage 4 (optional; the results are shipped in data/samples and data/schedules): select the host homes and design
# the load-shifting schedules. Needs the extracted stock runs of stage 2.
#   --commercial   also rebuild the cities' commercial load from ComStock (downloads from the OEDI data lake;
#                  needs the national sample of stage 1). Without it the shipped results/commercial_*.csv are used.
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
set -e
$PY src/make_host_samples.py
if [ "$1" = "--commercial" ]; then $PY src/puma_share.py; $PY src/commercial_load.py; fi
$PY src/make_noshift_schedules.py
$PY src/make_schedules.py
