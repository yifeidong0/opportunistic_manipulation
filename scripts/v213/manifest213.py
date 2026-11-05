"""Phase 2.13 MPC trial manifest: the 27 training contexts of DESIGN_213.json, per context 2 reorientation (one turn about the vertical, one support-face
change), 1 reposition and 2 repose trials, each with the context's fixture recipe realised around the start (bench210b/goals210b.sample_trial rules,
30 deg / 3 cm, 600-tick cap at run time). Deterministic from the context id; frozen before any MPC outcome. -> docs/cross_effector_wm_2_13/MANIFEST_213.json
  python scripts/v213/manifest213.py"""
import hashlib, json, sys, time
from pathlib import Path

import numpy as np
sys.path.insert(0, "src")
from opportunistic_play.bench210b.goals210b import CLEAR, STABLE, TOL, sample_trial, stable_table
from opportunistic_play.objects import ObjectModel
from opportunistic_play.planning.eval28 import object_spec

D = json.load(open("results/phase_2_13/DESIGN_213.json")); SP = json.load(open("docs/cross_effector_wm_2_11/SPLITS_210B.json")); TB = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); SHORT = dict(reorientation="rot", reposition="pos", repose="pose")


def main():
    cells = {}; rej = {}; objs = {}
    for cid in D["curriculum"]:
        c = D["contexts"][cid]; rec = next(r for r in SP["fixtures"]["train"] if r["hash"] == c["recipe"])
        if c["object"] not in objs:
            o = ObjectModel.from_spec(object_spec(TB, c["object"])); objs[c["object"]] = (np.asarray(o.hull.vertices, float), np.asarray(o.hull.center_mass, float), float(o.size), stable_table(TB["objects"][c["object"]]))
        V, com_b, size, table = objs[c["object"]]; rng = np.random.default_rng(int(hashlib.sha256((cid + ":213mpc").encode()).hexdigest(), 16) % 2 ** 32); trials = []
        for fam, idxs in (("reorientation", (0, 1)), ("reposition", (0,)), ("repose", (0, 1))):
            for i in idxs:
                t = sample_trial(f"m_{cid}_{SHORT[fam]}_{i}", i, c["object"], c["tool"], fam, V, com_b, size, table, [rec], rng); t["ctx"] = cid; trials.append(t)
                for k, v in t["rejected"].items():
                    rej[k] = rej.get(k, 0) + v
        cells[cid] = dict(ctx=cid, tool=c["tool"], object=c["object"], fixture=c["fixture"], recipe=c["recipe"], trials=trials)
    body = dict(kind="213mpc", version="2.13", frozen=time.strftime("%Y-%m-%d %H:%M CET"), design_sha=D["sha256"], rules=dict(stable=STABLE, clear=CLEAR, tol=TOL, min_rot_deg=60, min_disp_m=0.06, cap_ticks=600, per_context="2 reorientation (yaw, face), 1 reposition, 2 repose"), cells=cells, n=sum(len(c["trials"]) for c in cells.values()), rejected=rej)
    body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True, default=float).encode()).hexdigest(); out = Path("docs/cross_effector_wm_2_13/MANIFEST_213.json"); tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(body, default=float)); tmp.replace(out)
    print(out, len(cells), "cells", body["n"], "trials; rejected", rej, body["sha256"][:12]); print("face-change trials:", sum(1 for c in cells.values() for t in c["trials"] if t.get("rot") and t["rot"]["support_change"]))


if __name__ == "__main__":
    main()
