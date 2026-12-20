# Shared by the stage scripts: environment, city lists, and the function that runs one set of home simulations.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$ROOT/env.sh"; cd "$ROOT"
LOG=runs/campaign.log; S=data/samples; M=runs/configs/measures
MAIN="denver chicago minneapolis seattle baltimore"
CITIES="$MAIN phoenix miami houston atlanta losangeles"

# run_homes <run name> <sample csv> [<measure yml>]
# Simulates every dwelling of the sample with ResStock (with the server measure if a yml is given), checks the
# simulations, and extracts the hourly results to data/processed/<run name>. A run that is already extracted is skipped.
run_homes(){ local name=$1 smp=$2 yml=$3
  if [ -f data/processed/$name/.extracted ]; then echo "skip $name (already extracted)"; return 0; fi
  [ -f "$smp" ] || { echo "missing sample $smp" | tee -a $LOG; return 1; }
  local n=$(( $(wc -l < $smp) - 1 ))
  echo "START $name n=$n $(date)" | tee -a $LOG
  $PY src/build_config.py --name $name --n $n --sample $smp ${yml:+--measures-yml $yml} > /dev/null || return 1
  scripts/run_resstock.sh runs/configs/$name.yml $J --low-disk > runs/configs/$name.console.log 2>&1
  local rc=$?
  # buildstockbatch can return 0 with every simulation failed: count the successes
  local ok=$($PY -c "import pandas as pd,sys; s=pd.read_csv('runs/$name/results_csvs/results_up00.csv.gz',usecols=['completed_status']).completed_status; print((s=='Success').sum(), len(s))" 2>/dev/null)
  echo "$( [ $rc -eq 0 ] && echo DONE || echo FAIL) $name rc=$rc success/total=${ok:-0 0} $(date)" | tee -a $LOG
  [ $rc -eq 0 ] && [ "${ok%% *}" -gt 0 ] 2>/dev/null || return 1
  $PY src/extract.py $name >> runs/extract.log 2>&1 && touch data/processed/$name/.extracted
}
