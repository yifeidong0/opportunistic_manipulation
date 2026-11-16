"""Phase 3.10 table-edge scene checks (no controller): for one trial's object, tool and randomized physics, place the object at its start
orientation with its COM at several signed distances from the edge (COM y - EDGE_Y), let it settle for 30 ticks with the arm parked, and
report overhang, COM margin, final height and whether it fell (object loss rule z < -0.03 m). Expected: supported for COM margin > 0,
falls for clearly negative margin.  OPLAY_OBJ_COLLISION=decomp ... python scripts/v310/edgetest310.py --id <trial> [--out json]"""
import argparse, json, sys
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v310")
from opportunistic_play.phase310 import edge310
edge310.install_edge_scene()
import eval310 as E
from opportunistic_play.common import R_to_wxyz, wxyz_to_R


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--id", required=True); ap.add_argument("--out", default=None); a = ap.parse_args()
    t = E.trial_for(a.id, dict(E.C310["anchor310"], name="anchor310")); tool = t["tool"] if t["tool"].startswith("ycb:") else f"ycb:{t['tool']}"; G = E.CAT["grasps"][t["grasp_id"]]; TL = E.CAT["tools"][tool]
    split = json.loads(E.E38.TB.read_text()); rows = []
    for d in (0.06, 0.02, -0.02, -0.05):
        env = E.make_rigid_env(tool, np.asarray(G["T_GT"], float), grasp_width=G["width"], tool_collision=TL["collision"], object_spec=E.DR.sim_spec(E.object_spec(split, t["asset"]), t.get("phys")), fixtures=None, **E.DR.env_kw(t.get("phys"))); u = env.unwrapped
        try:
            q0 = R.from_quat(t["q_start_xyzw"]); u.set_start(np.array([t["origin_xy"][0], 0.0, 0.03]), R_to_wxyz(q0), 0.0); env.reset(seed=1)
            m = u.measure(); com_b = np.asarray(u.obj.hull.center_mass, float); Rc = wxyz_to_R(m["q"]); com = np.asarray(m["p"], float) + Rc.apply(com_b)
            shift = (edge310.EDGE_Y + d) - com[1]; u.set_start(np.array([t["origin_xy"][0], shift, 0.03]), R_to_wxyz(q0), 0.0); env.reset(seed=1)
            for _ in range(30):
                u.step(torch.zeros(1, 7))
            m = u.measure(); Rc = wxyz_to_R(m["q"]); oh, cm, ext = edge310.overhang(u.obj, Rc, m["p"]); zmin = float(u.obj.world_vertices(Rc, m["p"])[:, 2].min())
            rows.append(dict(com_margin_target=d, overhang_m=round(oh, 4), com_margin_m=round(cm, 4), extent_y=round(ext, 3), z_min=round(zmin, 4), fell=bool(zmin < -0.03), table_edge_y=getattr(u, "table_edge_y", None)))
            print(rows[-1], flush=True)
        finally:
            env.close()
    if a.out:
        Path(a.out).write_text(json.dumps(dict(id=a.id, asset=t["asset"], rows=rows), indent=1))


if __name__ == "__main__":
    main()
