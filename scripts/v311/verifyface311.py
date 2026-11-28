"""Fresh-scene verification of SAFE FACE TRANSITIONS (GATES_311 G1 item 2) for cells where the search reached the goal support face but no
route met the full goal (so coverage311 never verified a face-reaching route): the search's face-reaching child with the lowest rotation
error (ties: shortest route) is re-executed closed-loop from a freshly built scene without snapshot restore (exec311.run_prim_full; the same
executors as the search), and the transition counts only if the object again ends on the goal face, flat, at rest, not lost. Implementation
completion of the registered criterion (item 2 had been computed only from verified full-goal routes); written 2026-11-17 16:24 before any
SMOKE311B item-2 value was computed. Output results/phase_3_11/coverage/<set>/<pool>_face/<cell>.json.
  PYTHONPATH=src OMP_NUM_THREADS=1 OPLAY_OBJ_COLLISION=decomp python scripts/v311/verifyface311.py --set SMOKE311B --pool new2_s2 [--kinds single_tip]"""
import argparse, json, os, sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v311")
import coverage311 as C
from opportunistic_play.bench210.eval210 import GoalSpec
from opportunistic_play.phase311 import scene311 as S
from opportunistic_play.phase311.exec311 import run_prim_full


def chain_of(rec, nid):
    rows = {x["nid"]: x for x in rec["rows"] if "nid" in x}; ch = []
    while nid in rows:
        ch.append(dict(rows[nid]["u"], family=rows[nid]["family"], tag=rows[nid]["tag"])); nid = rows[nid]["parent"]
    return ch[::-1]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--set", default="SMOKE311B"); ap.add_argument("--pool", required=True); ap.add_argument("--kinds", nargs="+", default=["single_tip"]); ap.add_argument("--manifest", default=None); a = ap.parse_args()
    man = json.loads(Path(a.manifest or f"docs/cross_effector_wm_3_11/{a.set}_manifest.json").read_text()); cells = {c["id"]: c for p in man["pairs"] for c in p["cells"]}; base = Path("results/phase_3_11/coverage") / a.set
    for cid, c in sorted(cells.items()):
        if c["kind"] not in a.kinds:
            continue
        f = base / a.pool / f"{cid}.json"; out = base / f"{a.pool}_face" / f"{cid}.json"
        if not f.exists() or out.exists():
            continue
        rec = json.loads(f.read_text())
        if rec["status"] != "done":
            continue
        if any(v["j"]["face_ok"] and v["j"]["rest"] and not v["j"]["lost"] for v in rec.get("verify", [])):
            res = dict(cell=cid, pool=a.pool, face_verified=True, source="coverage verification (full-goal route)")
        else:
            cand = [x for x in rec["rows"] if "j" in x and x["j"]["face_ok"] and x["j"]["rest"] and not x["j"]["lost"] and x.get("dur", 0) <= rec["cap_ticks"]]
            if not cand:
                res = dict(cell=cid, pool=a.pool, face_verified=False, source="no face-reaching child in the search")
            else:
                best = min(cand, key=lambda x: (x["j"]["eR"], x["depth"])); ch = chain_of(rec, best["nid"]); sc = C.cell_scene(c, man); env, u, info = S.make(sc)
                try:
                    m, g, obj, bx = S.bodies(sc, u); goal = GoalSpec(p=None, R=R.from_quat(c["q_goal_xyzw"]), tol_deg=30.0, tol_m=0.03); J = C.Judge(obj, goal, c["q_goal_xyzw"]); segs = []; ok = True
                    for uu in ch:
                        r, _, st = run_prim_full(env, u, g, obj, bx, uu, saved=None, log=False, max_ticks=800); segs.append(dict(family=uu["family"], tag=uu.get("tag"), endpoint=r["endpoint"], charged=int(r.get("charged", 0))))
                        if r["endpoint"] == "entry_fail" or st is None:
                            ok = False; break
                    mf = u.measure(); jv = J(mf["q"], mf["p"], mf["v"], mf["w"])
                    res = dict(cell=cid, pool=a.pool, face_verified=bool(ok and jv["face_ok"] and jv["rest"] and not jv["lost"]), source="re-executed best face-reaching search route", search_j=best["j"], verify_j=jv, segs=segs, route=[x["family"] + ":" + str(x.get("tag")) for x in ch])
                finally:
                    env.close()
        out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(res)); os.replace(tmp, out); print(cid, res["face_verified"], res["source"], flush=True)


if __name__ == "__main__":
    main()
