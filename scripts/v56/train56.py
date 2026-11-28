"""Phase 5.6 model training (PLAN_56 §10): the unchanged Phase 5.5b trainer scripts/v55b/ctl55b.py (same pooled cache, candidate categories,
network, ensemble of 3, 6 000 steps, batch 256, lr 3e-4, held-out evaluation) with outputs under results/phase_5_6/models/<tag>.
D1 = C_all recipe, seed 1; D2 = C_all data with batch face-change share natural (-1) / 0.10 / 0.40 (C_all itself uses 0.25).
  OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v56/train56.py --tag D1_s1 --face-src old,T1flip,edge,refine --rest-src old,T1flip,edge,refine --n 0 --face-frac 0.25 --seed 1"""
import argparse, sys
from pathlib import Path

sys.path.insert(0, "scripts/v55b")
import ctl55b as CTL

CTL.MC = Path("results/phase_5_6/models")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--tag", required=True); ap.add_argument("--face-src", required=True); ap.add_argument("--rest-src", required=True)
    ap.add_argument("--n", type=int, default=0); ap.add_argument("--f", type=float, default=-1.0); ap.add_argument("--face-frac", type=float, default=-1.0)
    ap.add_argument("--members", type=int, default=3); ap.add_argument("--steps", type=int, default=6000); ap.add_argument("--bs", type=int, default=256); ap.add_argument("--lr", type=float, default=3e-4); ap.add_argument("--seed", type=int, default=0)
    CTL.main(ap.parse_args())
