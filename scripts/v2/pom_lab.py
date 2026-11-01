"""Outcome-model architecture ablation on one cached data set: same records, same split, same steps. Three training objects are held out of fitting, so `val` scores new states of seen objects and `held_objects` scores objects the model never saw.
  python scripts/v2/pom_lab.py <name> [--film] [--attn] [--steps N] [--width W] [--no-rank]"""
import argparse, os, pickle
from pathlib import Path
from opportunistic_play.models.pom28 import load_records, train
ap = argparse.ArgumentParser(); ap.add_argument("name"); ap.add_argument("--film", action="store_true"); ap.add_argument("--attn", action="store_true"); ap.add_argument("--steps", type=int, default=12000); ap.add_argument("--width", type=int, default=512); ap.add_argument("--rank", type=float, default=0.5); ap.add_argument("--M", type=int, default=3); a = ap.parse_args()
R = [f"results/oplay28/practice/p{i}" for i in range(1, 6)]; c = Path("results/oplay28/pom/cache_p15.pkl")
if not c.exists():
    x = load_records(R, use_qs=False); pickle.dump(x, open(c, "wb"), protocol=4)
data, meta = pickle.load(open(c, "rb")); print(len(meta), "records", flush=True)
train(data, meta, f"results/oplay28/pom/lab_{a.name}", ("006_mustard_bottle", "065-j_cups", "073-e_lego_duplo"), a.steps, a.M, a.width, device=os.environ.get("OPLAY_DEVICE", "cpu"), n_prim=52, n_y=10, film=a.film, attn=a.attn, w_rank=a.rank)
