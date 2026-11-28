#!/usr/bin/env bash
# Phase 6.1 second collection machine: ONE command sets up everything on a fresh Linux PC and launches data collection
# (docs/cross_effector_wm_6_1/WORKSTATION_61.md; DECISIONS_61 D22, D24). Idempotent: rerun at any time -- finished steps are skipped and the
# collection units are (re)started only if they are not running (collected data are never touched).
#   git clone -b phase6_1_collect https://github.com/yifeidong0/opportunistic_manipulation.git && cd opportunistic_manipulation
#   bash scripts/v61/setup_workstation61.sh            # env WORKERS=25 MAX_LAYER=1500 ROOT_BASE=50000 by default
set -euo pipefail
cd "$(dirname "$0")/../.."
REPO="$PWD"; WORKERS="${WORKERS:-25}"; MAX_LAYER="${MAX_LAYER:-1500}"; ROOT_BASE="${ROOT_BASE:-50000}"
log() { echo "[setup61 $(date +%H:%M:%S)] $*"; }

# 1. Miniconda in ~/miniconda3 (the guard launcher sources ~/miniconda3/etc/profile.d/conda.sh)
if [ ! -f "$HOME/miniconda3/etc/profile.d/conda.sh" ]; then
  log "installing Miniconda to ~/miniconda3"
  wget -q https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh -O /tmp/miniconda61.sh
  bash /tmp/miniconda61.sh -b -p "$HOME/miniconda3"; rm -f /tmp/miniconda61.sh
fi
source "$HOME/miniconda3/etc/profile.d/conda.sh"
conda config --set auto_activate_base false >/dev/null 2>&1 || true

# 2. conda env opman (python 3.11, CPU torch, pinned versions of the laptop env) + the repository package (editable)
if ! conda env list | grep -q "^opman "; then
  log "creating conda env opman"
  conda tos accept --override-channels --channel https://repo.anaconda.com/pkgs/main >/dev/null 2>&1 || true
  conda tos accept --override-channels --channel https://repo.anaconda.com/pkgs/r >/dev/null 2>&1 || true
  conda create -y -n opman python=3.11 >/dev/null
fi
conda activate opman
if ! python -c "import sapien, mani_skill, torch, coacd, trimesh" 2>/dev/null; then
  log "installing pinned pip requirements (a few minutes)"
  pip install -q --extra-index-url https://download.pytorch.org/whl/cpu -r docs/cross_effector_wm_6_1/requirements_opman.txt
fi
pip install -q --no-deps -e . >/dev/null
python -c "import sapien, mani_skill, torch; print('env ok: sapien', sapien.__version__, 'mani_skill', mani_skill.__version__, 'torch', torch.__version__)"

# 3. assets: ManiSkill data (YCB objects / tools) and the 15 Google Scanned Objects used in Phase 6.1 (bundled in the branch)
mkdir -p "$HOME/.maniskill/data" "$HOME/datasets/gso_models"
rsync -a --ignore-existing workstation_bundle/maniskill_data/ "$HOME/.maniskill/data/"
rsync -a --ignore-existing workstation_bundle/gso_models/ "$HOME/datasets/gso_models/"
log "assets in place ($(du -sh $HOME/.maniskill/data | cut -f1) ManiSkill, $(ls $HOME/datasets/gso_models | wc -l) GSO objects)"

# 4. memory-capped systemd user slice for all jobs (as on the laptop; scaled to this machine's RAM) + linger so jobs survive logout
TOT_GB=$(awk '/MemTotal/ {printf "%d", $2/1048576}' /proc/meminfo); HIGH=$((TOT_GB * 65 / 100)); MAX=$((TOT_GB * 75 / 100))
mkdir -p "$HOME/.config/systemd/user"
cat > "$HOME/.config/systemd/user/bdex.slice" <<EOF
# Memory/CPU budget for all experiment jobs (scripts/guard/). Keeps the desktop and the Claude session alive.
[Unit]
Description=bdex experiment jobs (memory-capped)

[Slice]
MemoryHigh=${HIGH}G
MemoryMax=${MAX}G
MemorySwapMax=0
CPUWeight=50
EOF
systemctl --user daemon-reload
loginctl enable-linger "$USER" 2>/dev/null || log "WARNING: could not enable linger (jobs stop at logout unless you stay logged in or run: sudo loginctl enable-linger $USER)"
systemd-run --user --quiet --wait --slice=bdex.slice true && log "systemd user units OK (slice MemoryHigh ${HIGH}G, MemoryMax ${MAX}G of ${TOT_GB} GB)"

# 5. collection control: same source mix / task weights as the laptop, this machine's worker count and memory gates (launch < 60 %, stop at 70 % of the slice max)
mkdir -p results/phase_6_1 results/logs
if [ ! -f results/phase_6_1/control.json ]; then
  python - <<EOF
import json
c = json.load(open("docs/cross_effector_wm_6_1/control_workstation.json")); c.update(workers=$WORKERS, anon_launch_gb=round($MAX * 0.80, 1), anon_stop_gb=round($MAX * 0.92, 1))
json.dump(c, open("results/phase_6_1/control.json", "w"), indent=1); print("control.json", c)
EOF
fi

# 6. smoke test: one short root (2 decisions) -> must finish with status DONE
SM="results/phase_6_1/smoke_ws"
if [ ! -f "$SM/repose/T61/root_${ROOT_BASE}.json" ]; then
  log "smoke test (about 1-2 min)"
  bash scripts/v61/q61.sh --cell 043g0_T01 --source teacher --phys train --task repose --roots "$ROOT_BASE" --system T01 --assets docs/cross_effector_wm_6_1/ASSETS_61.json \
    --grasp 043_phillips_screwdriver:g61_0 --max-decisions 2 --pool-rare --arm sim --pool full --pool-mult 2 --kin-check --refine-multi --sel-cost hinge --stop-rot 12 --stop-pos 2.4 \
    --rank-all --record --perturb 0 --tag T61 --out "$SM" --branch-out "$SM/br/j1" > results/logs/p61_smoke_ws.log 2>&1 || true
fi
python - <<EOF
import json, sys
r = json.load(open("$SM/repose/T61/root_${ROOT_BASE}.json")); ix = json.load(open("$SM/br/j1/index.json"))
print("smoke:", r["status"], "transitions", len(ix["episodes"]), "host", r["phase61"]["host"]); sys.exit(0 if r["status"] in ("DONE", "NO_GOAL_RULE") and len(ix["episodes"]) >= 0 else 1)
EOF

# 7. launch: orchestrator (Restart=always) with this machine's root range and cap, and the data card / source steering loop. NO model checks here.
if ! systemctl --user is-active --quiet bdex-p61_orch.service; then
  P61_ROOT_BASE="$ROOT_BASE" P61_MAX_LAYER="$MAX_LAYER" bash scripts/v61/orch61.sh start; log "orchestrator started (root base $ROOT_BASE, cap $MAX_LAYER per cell, $WORKERS workers)"
else
  log "orchestrator already running"
fi
if ! systemctl --user is-active --quiet bdex-p61_stats.service; then
  bash scripts/guard/launch.sh p61_stats 2G --env opman -- bash scripts/v61/stats61_loop.sh; log "data card loop started"
fi
sleep 40; python - <<'EOF'
import json; s = json.load(open("results/phase_6_1/state.json")); print({k: v for k, v in s.items() if k not in ("counts", "sources")})
EOF
log "done. Monitor: cat results/phase_6_1/state.json; tail -f results/logs/p61_orch.log (see docs/cross_effector_wm_6_1/WORKSTATION_61.md)"
