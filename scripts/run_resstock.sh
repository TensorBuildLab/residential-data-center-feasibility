#!/bin/bash
# Usage: run_resstock.sh <project.yml> [n_jobs] [extra buildstock_local args...]
# Runs ResStock locally (no Docker) with buildstockbatch and the OpenStudio CLI at $OPENSTUDIO_EXE.
set -e
YML=$(readlink -f "$1"); J=${2:-$(nproc)}; shift; [ $# -gt 0 ] && shift
source "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/env.sh"
LOG=${YML%.yml}.$(date +%Y%m%d_%H%M%S).log
echo "yml=$YML jobs=$J log=$LOG"
start=$(date +%s)
set +e
buildstock_local -j "$J" "$@" "$YML" 2>&1 | grep --line-buffered -v "Cannot find current Workflow Step" | tee "$LOG"
rc=${PIPESTATUS[0]}
echo "WALL_SECONDS=$(( $(date +%s) - start )) EXIT=$rc" | tee -a "$LOG"
exit $rc
