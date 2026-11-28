#!/usr/bin/env bash
# Phase 5.2 world-model chain (Gate 5.2.4), one GPU job at a time inside ONE guarded unit; resumable (train52 resumes from ckpt.pt, finished
# models are skipped by their metrics.json). Steps: capacity screen on Ours52 (w128 / w256 / w512) -> registered capacity rule -> four matched
# collector models + matched-count control -> curves -> offline gates on the sealed evaluation collection -> table.
#   systemd-run ... bash scripts/v52/wm52.sh   (env opman_gpu, OPLAY_DEVICE=cuda)
set -u; cd "$(dirname "$0")/../.."
export PYTHONPATH=src OMP_NUM_THREADS=2 OPLAY_DEVICE=${OPLAY_DEVICE:-cuda} P39_CTX=p52
W=results/phase_5_2/wm; D=$W/data; MD=$W/models; mkdir -p $D $MD
for arm in U52 G3R52 Cov51R52 Ours52; do mkdir -p $D/$arm; for s in 0 1 2; do [ -e $D/$arm/${arm}_s$s ] || ln -s ../../../runs/confirm/${arm}_s$s $D/$arm/${arm}_s$s; done; done
train() { local out=$1; shift; [ -f $out/metrics.json ] && { echo "[wm52] skip $out"; return; }; echo "[wm52] $(date '+%H:%M:%S') train $out"; python scripts/v52/train52.py --out $out "$@"; }
# 1. capacity screen on the Ours52 data
train $MD/screen_w128 --roots $D/Ours52 --h 128 --depth 3
train $MD/screen_w256 --roots $D/Ours52 --h 256 --depth 3
train $MD/screen_w512 --roots $D/Ours52 --h 512 --depth 3
python - <<'PY'
import json; from pathlib import Path
MD = Path("results/phase_5_2/wm/models"); rows = {}
for w in (128, 256, 512):
    m = json.loads((MD / f"screen_w{w}" / "metrics.json").read_text()); L = m["log"]; b = min(L, key=lambda l: l["composite"]); rows[w] = dict(best=b["composite"], gap=b["val_loss"] - b["train_loss"], step=b["step"], diagnosis=m["diagnosis"], params=m["n_params"])
best = min(rows.values(), key=lambda r: r["best"])["best"]; gmin = min(r["gap"] for r in rows.values()); pick = None
for w in (128, 256, 512):
    r = rows[w]
    if r["best"] <= 1.05 * best and r["gap"] <= 1.5 * max(gmin, 1e-6) + 1e-6:
        pick = w; break
pick = pick or min(rows, key=lambda w: rows[w]["best"]); (MD / "capacity.json").write_text(json.dumps(dict(rows=rows, picked=pick, rule="smallest width with composite <= 1.05 x best and train-val gap <= 1.5 x smallest gap; else best composite"), indent=1)); print("[wm52] capacity picked", pick, rows)
PY
H=$(python -c "import json; print(json.load(open('results/phase_5_2/wm/models/capacity.json'))['picked'])")
# 2. matched models at the picked capacity (the Ours52 screen model at that width is reused as WM-Ours52)
[ -e $MD/Ours52 ] || ln -s screen_w$H $MD/Ours52
for arm in U52 G3R52 Cov51R52; do train $MD/$arm --roots $D/$arm --h $H --depth 3; done
# 3. matched-count control: Ours52 subsampled to the smallest admitted train-episode count among the four collectors
N=$(python -c "
import json; from pathlib import Path
print(min(json.loads((Path('results/phase_5_2/wm/models')/a/'coverage.json').read_text())['train_episodes'] for a in ('U52','G3R52','Cov51R52','Ours52')))")
train $MD/Ours52_matchedN --roots $D/Ours52 --h $H --depth 3 --max-episodes $N
# 4. curves and offline gates on the sealed evaluation collection
( source $HOME/miniconda3/etc/profile.d/conda.sh && conda activate opman && python scripts/v52/curves52.py --models $MD/screen_w128 $MD/screen_w256 $MD/screen_w512 --out $W/curves_capacity.png --title "capacity screen on the Ours52 data" && python scripts/v52/curves52.py --models $MD/U52 $MD/G3R52 $MD/Cov51R52 $MD/Ours52 $MD/Ours52_matchedN --out $W/curves_collectors.png --title "matched collector models (width $H)" )   # matplotlib lives in env opman
python scripts/v52/gate52.py --eval-roots results/phase_5_2/runs/eval --set eval --baselines --models ens52:$MD/U52:best ens52:$MD/G3R52:best ens52:$MD/Cov51R52:best ens52:$MD/Ours52:best ens52:$MD/Ours52_matchedN:best ens52:$MD/Ours52:last ens52:$MD/screen_w128:best ens52:$MD/screen_w512:best
python scripts/v52/gate52.py --set eval --table
echo "[wm52] $(date '+%H:%M:%S') done"
