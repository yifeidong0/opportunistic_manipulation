"""Second untouched test set for benchmark v2, declared before any change after the locked evaluation of the first method. Ten eligible objects never used in any split, seeded draw per geometry stratum of the training objects, no near-duplicates of training objects or of each other. Writes docs/cross_object_2_8b/SPLIT_V2B.json: same training objects and rules, `test` holds the new objects, `first_test` the used ones.  python scripts/v2/make_split_t2.py"""
import hashlib, json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, "scripts"); sys.path.insert(0, "src")
import p28_freeze as FZ
import importlib.util
A = json.load(open("docs/cross_object_2_8b/ASSET_AUDIT.json")); S = json.load(open("docs/cross_object_2_8b/SPLIT_V2.json")); Old = json.load(open("docs/cross_object_2_8/SPLIT.json")); used = set(S["train"]) | set(S["test"]) | set(S["dev_exposed"]) | set(Old["train"]) | set(Old["test"]); dup = set(S["near_duplicates"]); P = [r for r in A.values() if r["eligible"] and r["asset"] not in used and r["asset"] not in dup]; print(len(P), "candidates")
src = open("scripts/v2/make_split.py").read(); ns = {}; exec(src[src.index("def build(asset, r, seed):"):src.index("objs = {}\n")], dict(np=np, FZ=FZ, R=__import__("scipy.spatial.transform", fromlist=["Rotation"]).Rotation, trimesh=__import__("trimesh"), YCB_MODELS=__import__("opportunistic_play.objects", fromlist=["YCB_MODELS"]).YCB_MODELS, GSO_MODELS=__import__("opportunistic_play.objects", fromlist=["GSO_MODELS"]).GSO_MODELS), ns); build = ns["build"]
rng = np.random.default_rng(2829); order = rng.permutation(len(P)); T = [S["objects"][n] for n in S["train"]]; chosen = []
for i in order:
    r = P[i]
    if len(chosen) < 10 and not any(FZ.near_dup(r, t, tol=0.12) for t in T) and not any(FZ.near_dup(r, c, tol=0.12) for c in chosen):
        chosen.append(r)
objs = {n: S["objects"][n] for n in S["train"] + S["dev_exposed"]}
for j, r in enumerate(chosen):
    objs[r["asset"]] = dict({k: r[k] for k in ("source", "license", "family", "extents", "mass", "sphericity", "fill", "flat_frac", "axis_index", "roll_share", "poses", "valid_yaw", "valid_pairs", "settle")}, stratum=None, trials=build(r["asset"], r, 4000 + j))
out = dict(S, frozen="2026-11-02", test=[r["asset"] for r in chosen], first_test=S["test"], objects=objs, seed=2829); Path("docs/cross_object_2_8b/SPLIT_V2B.json").write_text(json.dumps(out, indent=0)); print(out["test"], [r["family"] for r in chosen], [round(1000 * r["mass"]) for r in chosen], hashlib.sha256(Path("docs/cross_object_2_8b/SPLIT_V2B.json").read_bytes()).hexdigest()[:12])
