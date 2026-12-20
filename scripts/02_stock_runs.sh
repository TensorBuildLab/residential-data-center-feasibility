#!/bin/bash
# Stage 2: the housing stock of the ten cities without servers.
#   stock_base       every sampled dwelling, rooftop PV removed (29,604 simulations)
#   stock_pv         every eligible home with a PV system (9,674): hourly PV generation
#   stock_ac40_base  every eligible home with cooling capacity oversized by 40% (9,674)
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
run_homes stock_base      $S/all_city.csv
run_homes stock_pv        $S/all_pv.csv
run_homes stock_ac40_base $S/all_elig_ac40.csv
