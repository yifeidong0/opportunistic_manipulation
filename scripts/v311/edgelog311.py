"""Logged edge-flip executions for videos (development starts; real physical executions in a fresh common scene, no restore): for each
(cell, proposal index) the v5.1 edge flip with that support-polygon alignment is executed closed-loop with the tick log; the record uses
the vid311 format (cell, pool label, route, start / end judgement against the cell's goal, log). Nothing is selected by outcome inside the
script; the caller lists which executions to log, and the outcome is printed and stored.
  PYTHONPATH=src OMP_NUM_THREADS=1 OPLAY_OBJ_COLLISION=decomp python scripts/v311/edgelog311.py --set SMOKE311 --items s311_0_00_0:1:0.55 s311_1_00_1:1:0.55"""
import argparse, json, os, sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v311")
import coverage311 as C
from opportunistic_play.bench210.eval210 import GoalSpec
from opportunistic_play.phase311 import scene311 as S
from opportunistic_play.phase311.edge311 import propose_eflip5
from opportunistic_play.phase311.exec311 import run_prim_full


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--set", default="SMOKE311"); ap.add_argument("--items", nargs="+", required=True); a = ap.parse_args()
    man = json.loads(Path(f"docs/cross_effector_wm_3_11/{a.set}_manifest.json").read_text()); cells = {c["id"]: c for p in man["pairs"] for c in p["cells"]}
    for it in a.items:
        cid, k, yf = it.split(":"); k = int(k); yf = float(yf); c = cells[cid]; sc = C.cell_scene(c, man); env, u, info = S.make(sc)
        try:
            m, g, obj, bx = S.bodies(sc, u); goal = GoalSpec(p=None, R=R.from_quat(c["q_goal_xyzw"]), tol_deg=30.0, tol_m=0.03); J = C.Judge(obj, goal, c["q_goal_xyzw"]); j0 = J(m["q"], m["p"], m["v"], m["w"])
            props = propose_eflip5(m, g, obj, bx, np.random.default_rng(0))
            if k >= len(props):
                print(it, "no such proposal", len(props)); continue
            uu = dict(props[k], y_frac=yf); r, tr, st = run_prim_full(env, u, g, obj, bx, uu, saved=None, log=True, max_ticks=800)
            if tr is None:
                print(it, "entry", r["endpoint"], r["reason"]); continue
            L = dict(q=[], p=[], qpos=[], tool_p=[], tool_q=[], tcp=[], J=[], phase=[], seg=[], family=[])
            for t in range(len(tr["cube_q"])):
                for key, src in (("q", "cube_q"), ("p", "cube_p"), ("qpos", "qpos"), ("tool_p", "tool_p"), ("tool_q", "tool_q"), ("tcp", "tcp_p"), ("J", "agg_J")):
                    L[key].append(np.asarray(tr[src][t], float).round(5).tolist())
                L["phase"].append(str(tr["phase"][t])); L["seg"].append(0); L["family"].append("eflip5:edge flip v5.1")
            mf = u.measure(); jf = J(mf["q"], mf["p"], mf["v"], mf["w"]); f2 = obj.pose_bin(R.from_quat(np.roll(np.asarray(mf["q"], float), -1)))[0]
            res = dict(cell=c, pool="edge flip v5.1 (direct execution)", set=a.set, route=["eflip5"], start=j0, end=dict(jf, ok=bool(f2 != j0["face"] and not jf["lost"] and jf["rest"])), endpoint=r["endpoint"], reason=r["reason"], events=r["events"], verified=None, match=True, scene=info, tool=sc["tool"], asset=c["asset"], grasp_id=c["grasp_id"], q_goal_xyzw=c["q_goal_xyzw"], boxes=c.get("boxes"), u=r["u"], log=L)
            out = Path("results/phase_3_11/videos/edge") / f"{cid}_{k}_{yf}.json"; out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(res)); os.replace(tmp, out)
            print(it, r["endpoint"], r["reason"], "face", j0["face"], "->", f2, "lost", jf["lost"], "ticks", len(L["q"]), flush=True)
        finally:
            env.close()


if __name__ == "__main__":
    main()
