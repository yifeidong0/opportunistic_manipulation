"""Phase 2.15 copy of scripts/v210b/build_vdata210b.py with --roots / --heldout arguments (play roots in the <root>/<object>/<tool>__<ctx>/ds layout).
H2 hindsight-relabelled reachability data (bench210b/value210b.py) from goal-free play chains of training tools on training objects (Phase 2.9
rounds f1, c1, f2, u1, g; Phase 2.10 arms A1-D1). A chain: the decisions of one play scene; at decision d every labelled branch starts from the same
state s_d, and the chosen branch's end is s_{d+1}. From s_d, every settled branch end at decisions d .. d+h-1 is reached within h primitives.
Per start state: up to 4 achieved goals (positives at their depth) and 4 distractors (a random stable pose of the object with random yaw and/or a
planar displacement of 6-18 cm), each with a random mask (orientation / position / both). Label y_h = 1 if any branch end within h primitives lies
within 30 deg / 3 cm of the goal in its masked parts. Objects listed in --heldout go to a separate file (calibration; never trained on).
  python scripts/v210b/build_vdata210b.py -> results/oplay210b/value/data_{train,heldout}.npz"""
import argparse, glob, json, sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R
sys.path.insert(0, "src")
from opportunistic_play.bench210b.goals210b import stable_table
from opportunistic_play.bench210b.value210b import HS, tool_extents, vfeat
from opportunistic_play.objects import ObjectModel
from opportunistic_play.planning.eval28 import object_spec

SP = json.load(open("docs/cross_effector_wm_2_11/SPLITS_210B.json")); TB = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json"))
ROOTS = []; HELD = []                                                          # filled from the command line (Phase 2.15)


def q2R(q):
    return R.from_quat(np.asarray(q, float)[[1, 2, 3, 0]])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--per-ds", type=int, default=120); ap.add_argument("--out", default="results/phase_2_15/value"); ap.add_argument("--roots", nargs="+", required=True); ap.add_argument("--heldout", nargs="*", default=["008_pudding_box", "036_wood_block"]); a = ap.parse_args(); rng = np.random.default_rng(0); ROOTS[:] = a.roots; HELD[:] = a.heldout
    tools = {t.split(":")[1] for t in SP["tools"]["train"]}; geo = {}; out = {"train": ([], [], []), "heldout": ([], [], [])}
    for root in ROOTS:
        n0 = sum(len(v[0]) for v in out.values())
        for asset in SP["targets"]["train"]:
            for tdir in sorted(glob.glob(f"{root}/{asset}/*/ds")):
                tool = tdir.split("/")[-2].split("__")[0]
                if tool not in tools:
                    continue
                if asset not in geo:
                    o = ObjectModel.from_spec(object_spec(TB, asset)); geo[asset] = (np.asarray(o.hull.vertices, float), np.asarray(o.hull.center_mass, float), float(o.size), stable_table(TB["objects"][asset])[0])
                V, com_b, size, table = geo[asset]; te = tool_extents(tool); I = json.load(open(f"{tdir}/index.json")); chains = {}
                for f in sorted(glob.glob(f"{tdir}/rec_*.json")):
                    for r in json.load(open(f)):
                        if r.get("reason") not in (None, "None") or r.get("scene") is None or r.get("decision") is None:
                            continue
                        chains.setdefault(r["scene"], {}).setdefault(r["decision"], []).append(r)
                starts = [(sc, d) for sc, D in chains.items() for d in D]; rng.shuffle(starts); starts = starts[:a.per_ds]; split = "heldout" if asset in HELD else "train"
                for sc, d in starts:
                    D = chains[sc]; r0 = D[d][0]; Rs = q2R(r0["graph"]["q0"]); cs = np.asarray(r0["graph"]["p0"], float) + Rs.apply(com_b); fx = (I["scenes"][sc].get("fixtures") if sc < len(I["scenes"]) else None) or ()
                    ends = [(dd - d + 1, q2R(r["graph"]["q2"]), np.asarray(r["graph"]["p2"], float) + q2R(r["graph"]["q2"]).apply(com_b)) for dd in range(d, d + 4) for r in D.get(dd, []) if r["effect"].get("rest", True)]
                    if not ends:
                        continue
                    goals = [(e[1], e[2][:2]) for e in [ends[int(i)] for i in rng.choice(len(ends), min(4, len(ends)), replace=False)]]
                    for _ in range(4):
                        j = table[int(rng.integers(len(table)))]; Rg = R.from_rotvec([0, 0, rng.uniform(-np.pi, np.pi)]) * j[1]; ang = rng.uniform(-np.pi, np.pi)
                        goals.append((Rg, cs[:2] + rng.uniform(0.06, 0.18) * np.array([np.cos(ang), np.sin(ang)])))
                    for gi, (Rg, pg) in enumerate(goals):
                        mk = int(rng.integers(3)); gR = Rg if mk != 1 else None; gp = pg if mk != 0 else None
                        y = np.zeros(len(HS), np.float32)
                        for depth, Re, ce in ends:
                            ok = (gR is None or np.degrees((gR * Re.inv()).magnitude()) <= 30.0) and (gp is None or np.linalg.norm(ce[:2] - gp) <= 0.03)
                            if ok:
                                y = np.maximum(y, np.array([depth <= h for h in HS], np.float32))
                        X, Y, G = out[split]; X.append(vfeat(V, com_b, size, te, Rs, cs, gR, gp, fx)); Y.append(y); G.append([gi < 4, mk, len(fx) > 0])
        print(root, sum(len(v[0]) for v in out.values()) - n0, flush=True)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    for k, (X, Y, G) in out.items():
        tmp = f"{a.out}/data_{k}.tmp.npz"; np.savez_compressed(tmp, X=np.array(X, np.float32), Y=np.array(Y, np.float32), G=np.array(G, np.int8)); Path(tmp).replace(f"{a.out}/data_{k}.npz")
        Yk = np.array(Y); print(k, len(X), "positives per horizon", Yk.mean(0).round(3).tolist())


if __name__ == "__main__":
    main()
