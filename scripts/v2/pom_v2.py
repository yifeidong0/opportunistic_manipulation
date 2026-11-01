"""Outcome model on benchmark v2: practice labels only, exposed and test objects refused by the loader, FiLM encoder (best in the architecture test).  python scripts/v2/pom_v2.py <name> <roots...>"""
import os, sys
from opportunistic_play.models.pom28 import load_records, train
n = sys.argv[1]; R = sys.argv[2:]; data, meta = load_records(R, use_qs=False); print(len(meta), "records", flush=True); train(data, meta, f"results/oplay28b/pom/{n}", (), 10000, 5, 512, device=os.environ.get("OPLAY_DEVICE", "cpu"), n_prim=52, n_y=10, film=True, w_rank=0.5)
