"""H1 source atlas (bench210b/atlas210b.py) from goal-free play of training tools on training objects: Phase 2.8 round a, Phase 2.9 rounds f1, c1,
f2, u1, g (round g: only its training tools), Phase 2.10 arms A1-D1 (wrench). Excluded: the adaptation effectors B (no data exist), every held-out
tool, and tools retired from training (potted meat can, peach, orange). At most 150 contact events per (round, object, tool), drawn at random.
  python scripts/v210b/build_atlas210b.py [--exclude ycb:011_banana ...] -> results/oplay210b/atlas/atlas.npz (+ atlas_stats.json)"""
import argparse, glob, json, sys
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R
sys.path.insert(0, "src")
from opportunistic_play.bench210b.atlas210b import features, mode_of
from opportunistic_play.objects import ObjectModel
from opportunistic_play.planning.eval28 import object_spec

SP = json.load(open("docs/cross_effector_wm_2_11/SPLITS_210B.json")); TB = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json"))
ROOTS = ["results/oplay28c/play/a"] + [f"results/oplay29/play/{r}" for r in ("f1", "c1", "f2", "u1", "g")] + [f"results/oplay210/play/{a}" for a in ("A1", "B1", "C1", "D1")]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="results/oplay210b/atlas/atlas.npz"); ap.add_argument("--per", type=int, default=150); ap.add_argument("--exclude", nargs="*", default=[])
    a = ap.parse_args(); rng = np.random.default_rng(0)
    tools = {t.split(":")[1] for t in SP["tools"]["train"]} - {t.split(":")[1] for t in SP["tools"]["b_effectors"] + a.exclude}
    X, M, TL, OB, RT = [], [], [], [], []; geo = {}
    for root in ROOTS:
        for asset in SP["targets"]["train"]:
            for tdir in sorted(glob.glob(f"{root}/{asset}/*/ds")):
                tool = tdir.split("/")[-2]
                if tool not in tools:
                    continue
                if asset not in geo:
                    o = ObjectModel.from_spec(object_spec(TB, asset)); geo[asset] = (np.asarray(o.hull.vertices, float), np.asarray(o.hull.center_mass, float), float(o.size))
                V, com_b, size = geo[asset]; I = json.load(open(f"{tdir}/index.json")); recs = []
                for f in sorted(glob.glob(f"{tdir}/rec_*.json")):
                    recs += [r for r in json.load(open(f)) if r.get("reason") in (None, "None") and r["effect"]["contact"] > 0 and r.get("theta") and r["theta"].get("s") is not None]
                if len(recs) > a.per:
                    recs = [recs[i] for i in rng.choice(len(recs), a.per, replace=False)]
                for r in recs:
                    g = r["graph"]; Rc = R.from_quat(np.asarray(g["q0"], float)[[1, 2, 3, 0]]); sc = I["scenes"][r["scene"]] if r.get("scene") is not None and r["scene"] < len(I["scenes"]) else {}
                    try:
                        X.append(features(r["theta"], Rc, g["p0"], V, com_b, size, sc.get("fixtures") or ())); M.append(mode_of(g, r["effect"])); TL.append(tool); OB.append(asset); RT.append(root)
                    except Exception:
                        continue
        print(root, len(X), flush=True)
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True); tmp = str(out).replace(".npz", ".tmp.npz")
    np.savez_compressed(tmp, X=np.array(X, np.float32), mode=np.array(M), tool=np.array(TL), asset=np.array(OB), root=np.array(RT)); Path(tmp).replace(out)
    stats = dict(n=len(X), modes=Counter(M), tools=Counter(TL), objects=len(set(OB)), roots=Counter(RT), excluded_tools=sorted({t.split(":")[1] for t in SP["tools"]["b_effectors"] + a.exclude}))
    Path(str(out).replace(".npz", "_stats.json")).write_text(json.dumps(stats, indent=1)); print(json.dumps(stats))


if __name__ == "__main__":
    main()
