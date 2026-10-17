#!/usr/bin/env bash
# Run one experiment job as a memory-capped systemd user unit inside bdex.slice.
#   scripts/guard/launch.sh <name> <mem_max e.g. 3G> [--env opman] [--wait] -- <command ...>
# - the job is OOM-killed inside its own cgroup if it exceeds <mem_max> (never the desktop / VS Code / Claude);
# - OOMScoreAdjust=1000: if the whole machine runs short, this job is the first victim;
# - the unit is independent of the calling shell, so it survives a Claude session restart;
# - output goes to results/logs/<name>.log; status: systemctl --user status bdex-<name>
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
name="$1"; mem="$2"; shift 2
env_name="opman"; wait_flag=()
while [[ $# -gt 0 && "$1" != "--" ]]; do
  case "$1" in
    --env) env_name="$2"; shift 2 ;;
    --wait) wait_flag=(--wait); shift ;;
    *) echo "unknown option $1" >&2; exit 2 ;;
  esac
done
[[ "${1:-}" == "--" ]] && shift
mkdir -p "$REPO/results/logs"
log="$REPO/results/logs/$name.log"
cmd=$(printf '%q ' "$@")
exec systemd-run --user --quiet --collect "${wait_flag[@]}" --slice=bdex.slice --unit="bdex-$name" \
  -p MemoryMax="$mem" -p MemorySwapMax=0 -p OOMScoreAdjust=1000 -p CPUWeight=50 \
  --working-directory="$REPO" \
  -E PYTHONPATH=src -E OMP_NUM_THREADS=1 -E MKL_NUM_THREADS=1 -E MAX_JOBS=2 \
  bash -c "source \$HOME/miniconda3/etc/profile.d/conda.sh && conda activate $env_name && export PYTHONPATH=src && exec $cmd >> '$log' 2>&1"
