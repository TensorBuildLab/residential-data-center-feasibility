# Source this file from the repository root:   source env.sh
# It sets the paths used by the scripts. Machine-specific settings (for example activating your Python
# environment, or a different number of parallel jobs) go into env.local.sh, which is not tracked by git.
export RDC_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[ -f "$RDC_ROOT/env.local.sh" ] && source "$RDC_ROOT/env.local.sh"
export PY=${PY:-python}                                   # Python 3.11 with requirements.txt installed
export OPENSTUDIO_EXE=${OPENSTUDIO_EXE:-$RDC_ROOT/tools/openstudio-3.9.0/bin/openstudio}
export PATH="$(dirname "$OPENSTUDIO_EXE"):$PATH"
export PYTHONPATH="$RDC_ROOT/src${PYTHONPATH:+:$PYTHONPATH}"
export J=${J:-$(nproc 2>/dev/null || echo 4)}                                 # parallel simulations
# buildstockbatch writes large temporary files; keep them on the data disk, not in /tmp
export TMPDIR=${RDC_TMPDIR:-$RDC_ROOT/tmp}
export LOCAL_SCRATCH=$TMPDIR
mkdir -p "$TMPDIR" "$RDC_ROOT/runs/configs"
