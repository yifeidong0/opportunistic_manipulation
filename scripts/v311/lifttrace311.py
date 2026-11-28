"""Tick-level trace of edge-flip lifts (diagnostic): execute eflip5 proposals at a smoke cell's start with the tick log, and print per
phase the ticks, robot-contact share, object rotation about the edge axis, TCP height and simulated tool-object force, plus the lift
start geometry (overhang, contact point, pivot). Output results/phase_3_11/edge/lifttrace311_<cell>.json.
  PYTHONPATH=src OMP_NUM_THREADS=1 OPLAY_OBJ_COLLISION=decomp python scripts/v311/lifttrace311.py --cell s311_1_00_1 [--k 1]"""
import argparse, json, os, sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v311")
import coverage311 as C
from opportunistic_play.phase311 import scene311 as S
from opportunistic_play.phase311.edge311 import propose_eflip5
from opportunistic_play.phase311.exec311 import run_prim_full


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cell", required=True); ap.add_argument("--k", type=int, default=2); ap.add_argument("--manifest", default="docs/cross_effector_wm_3_11/SMOKE311_manifest.json"); a = ap.parse_args()
    man = json.loads(Path(a.manifest).read_text()); c = {x["id"]: x for p in man["pairs"] for x in p["cells"]}[a.cell]; sc = C.cell_scene(c, man); env, u, info = S.make(sc); out = []
    try:
        m, g, obj, bx = S.bodies(sc, u); saved = u.get_state_dict(); props = propose_eflip5(m, g, obj, bx, np.random.default_rng(0))[: a.k]
        print("tool faces", [f["name"] for f in g.faces], "tool", sc["tool"], "grasp", sc["grasp"]["id"])
        for uu in props:
            r, tr, st = run_prim_full(env, u, g, obj, bx, uu, saved, log=True, max_ticks=800)
            if tr is None:
                print("entry", r["endpoint"], r["reason"]); continue
            ph = np.asarray(tr["phase"]); q = tr["cube_q"]; tcp = tr["tcp_p"]; J = tr["agg_J"]; R0 = R.from_quat(np.roll(q[0], -1)); rows = []
            for name in ["ALIGN", "PUSH", "LIFT_NAV", "LIFT_ACQ", "LIFT", "RELEASE", "SETTLE"]:
                ii = np.where(ph == name)[0]
                if not len(ii):
                    continue
                rot = [float((R.from_quat(np.roll(q[i], -1)) * R0.inv()).magnitude() * 180 / np.pi) for i in ii]
                rows.append(dict(phase=name, ticks=int(len(ii)), contact_share=round(float((J[ii, 0] > 0).mean()), 2), rot_start=round(rot[0], 1), rot_max=round(max(rot), 1), rot_end=round(rot[-1], 1), tcp_z=[round(float(tcp[ii[0], 2]), 3), round(float(tcp[ii, 2].min()), 3), round(float(tcp[ii[-1], 2]), 3)], tcp_y=[round(float(tcp[ii[0], 1]), 3), round(float(tcp[ii[-1], 1]), 3)], J_max=round(float(J[ii, 0].max()), 4)))
            ev = [e for e in r["events"]]; out.append(dict(u=uu, endpoint=r["endpoint"], reason=r["reason"], events=ev, phases=rows))
            print("==", r["endpoint"], r["reason"], "| events:", " ".join(e.split(":", 1)[1] for e in ev[-8:]))
            for x in rows:
                print("   ", x)
    finally:
        env.close()
    o = Path("results/phase_3_11/edge") / f"lifttrace311_{a.cell}.json"; tmp = o.with_suffix(".tmp"); tmp.write_text(json.dumps(out, indent=1, default=float)); os.replace(tmp, o)


if __name__ == "__main__":
    main()
