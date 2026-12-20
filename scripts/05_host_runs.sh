#!/bin/bash
# Stage 5: the host homes of each city under the load-shifting and robustness schedules (18,861 simulations).
# usage: 05_host_runs.sh [<spec> ...]     spec = <case>  or  <case>:<city>,<city>,...
#   vf_fb50      valley filling of the city's net residential load          (ten cities)
#   pv_fb50      PV following                                               (ten cities)
#   pv_fb25, pv_fb75   PV following with batch shares of 25% and 75%        (five main cities)
#   rej_infl, rej_pv   server heat rejected outdoors above 18 degC          (five main cities and Phoenix)
#   vftot_fb50   valley filling of the residential + commercial load        (five main cities)
#   vfpers_fb50, pvpers_fb50   previous-day (persistence) forecast          (five main cities)
# Without arguments all cases are run one after the other. To run several chains in parallel, give each chain its
# own copy of the ResStock folder (buildstockbatch rewrites files inside it): BSD=/path/to/copy 05_host_runs.sh ...
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
$PY src/measure_yml.py > /dev/null
for spec in ${@:-vf_fb50 pv_fb50 rej_infl rej_pv pv_fb25 pv_fb75 vftot_fb50 vfpers_fb50 pvpers_fb50}; do
  k=${spec%%:*}
  if [ "$spec" != "$k" ]; then CS=$(echo ${spec#*:} | tr ',' ' ')
  else case $k in vf_fb50|pv_fb50) CS="$CITIES";; rej_*) CS="$MAIN phoenix";; *) CS="$MAIN";; esac; fi
  for c in $CS; do run_homes homes_${c}__$k $S/host_$c.csv $M/${c}__$k.yml; done
done
