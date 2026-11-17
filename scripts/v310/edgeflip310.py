"""Phase 3.10 edge-flip feasibility (RESULTS §17): scripted runs of the edge-flip primitive (src/opportunistic_play/phase310/edge310.py) in
the finite-table scene, on given trials' objects, tools, grasps and randomized physics. The object is placed in its start orientation with
its COM --margin m inside the edge (x as in the trial) and settles; then one edge flip runs under the evaluation's safety monitor and
median reflex (no MPC, no planner). Per run: endpoints and events, measured rotation about the edge-parallel axis, whether the support face
changed (the body axis pointing down turned by > 60 deg), whether the object fell (loss rule), rotation error to the trial's goal before and
after. Records use the eval log format (results/phase_3_10/edge/<tag>/<id>.json; atomic) so the renderers can replay them.
  OPLAY_OBJ_COLLISION=decomp ... python scripts/v310/edgeflip310.py --ids ... --tag ef_a [--margin 0.06] [--phi 100] [--frac 0.35]"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v310")
from opportunistic_play.phase310 import edge310
edge310.install_edge_scene()
import eval310 as E
from opportunistic_play.common import R_to_wxyz, wxyz_to_R


def run(tid, a, out):
    t = E.trial_for(tid, dict(E.C310["anchor310"], name="anchor310")); tool = t["tool"] if t["tool"].startswith("ycb:") else f"ycb:{t['tool']}"; G = E.CAT["grasps"][t["grasp_id"]]; TL = E.CAT["tools"][tool]
    split = json.loads(E.E38.TB.read_text()); t_wall = time.time()
    env = E.make_rigid_env(tool, np.asarray(G["T_GT"], float), grasp_width=G["width"], tool_collision=TL["collision"], object_spec=E.DR.sim_spec(E.object_spec(split, t["asset"]), t.get("phys")), fixtures=None, **E.DR.env_kw(t.get("phys"))); u = env.unwrapped
    try:
        q0 = R.from_quat(t["q_start_xyzw"]); u.set_start(np.array([t["origin_xy"][0], 0.0, 0.03]), R_to_wxyz(q0), 0.0); env.reset(seed=1)
        m = u.measure(); com_b = np.asarray(u.obj.hull.center_mass, float); c0 = np.asarray(m["p"], float) + wxyz_to_R(m["q"]).apply(com_b)
        y0 = (edge310.EDGE_Y + a.margin) - c0[1]; u.set_start(np.array([t["origin_xy"][0], y0, 0.03]), R_to_wxyz(q0), 0.0); env.reset(seed=1000 + int(t["entry_k"]))
        for _ in range(3):
            u.step(torch.zeros(1, 7))
        settled, _ = E.settle(env, u); m = u.measure(); Rs = wxyz_to_R(m["q"]); R_goal = R.from_quat(t["q_goal_xyzw"]) if t.get("q_goal_xyzw") is not None else None
        g = E.PhysicalToolGeometry(tool, u.tool_info, m["T_GT"], working=(0.0, 0.3)); obj = u.obj
        if a.version == "v2":
            from opportunistic_play.phase310.edge310b import EdgeFlip310b as _EF
        else:
            _EF = edge310.EdgeFlip310
        prim = _EF(dict(Phi=float(np.radians(a.phi)), overhang_frac=a.frac, y_frac=a.yfrac), g, obj, [], u); ok, why = prim.prepare(m)
        safety = E.SafetyMonitor(); safety.reset(); reflex = E.MedianReflex(); agg = E.aggregate_pairs(m); reason = None; n = 0
        log = dict(q=[m["q"].round(5).tolist()], p=[m["p"].round(5).tolist()], qpos=[m["qpos"].round(5).tolist()], tool_p=[m["tool_p"].round(5).tolist()], tool_q=[m["tool_q"].round(5).tolist()], tcp=[m["tcp_p"].round(5).tolist()], F=[E.forces(m)], eR=[], ep=[], phase=[])
        down0 = Rs.inv().apply([0, 0, -1.0]); eR0 = float(E.geodesic_deg(Rs, R_goal)) if R_goal is not None else None; zmin_min = 1.0
        while ok and not prim.done and reason is None and n < 600:
            act, info = prim.step(m, agg); a2 = reflex(np.asarray(act, np.float32), m); env.step(torch.as_tensor(np.asarray(a2, np.float32))[None]); n += 1; m = u.measure(); agg = E.aggregate_pairs(m); reason = safety.check(m)
            Rc = wxyz_to_R(m["q"]); zmin_min = min(zmin_min, float(obj.world_vertices(Rc, m["p"])[:, 2].min()))
            for k in ("q", "p", "qpos", "tool_p", "tool_q"):
                log[k].append(np.asarray(m[k]).round(5).tolist())
            log["tcp"].append(np.asarray(m["tcp_p"]).round(5).tolist()); log["F"].append(E.forces(m)); log["eR"].append(round(float(E.geodesic_deg(Rc, R_goal)), 2) if R_goal is not None else 0.0); log["ep"].append(0.0); log["phase"].append(info["phase"])
        for _ in range(20):
            if reason is not None:
                break
            env.step(torch.as_tensor(np.array([0, 0, 0, 0, 0, 0, prim.jaw], np.float32))[None]); m = u.measure()
        Rf = wxyz_to_R(m["q"]); down_f = Rf.inv().apply([0, 0, -1.0]); turn = float(np.degrees(np.arccos(np.clip(down0 @ down_f, -1, 1)))); V = obj.world_vertices(Rf, m["p"]); zf = float(V[:, 2].min()); oh, cm, ext = edge310.overhang(obj, Rf, m["p"])
        rec = dict(id=tid, asset=t["asset"], tool=tool, grasp_id=t["grasp_id"], family=t["family"], stratum=t.get("stratum"), phys=t.get("phys"), table_edge_y=edge310.EDGE_Y, object_collision=E.object_collision_mode(), ctrl="eflip_scripted",
                   params=dict(margin=a.margin, phi_deg=a.phi, overhang_frac=a.frac, y_frac=a.yfrac, version=a.version), prepared=bool(ok), prepare_why=why, endpoint=prim.endpoint, end_reason=prim.reason, safety=reason, events=[list(e) for e in prim.events], pushes=prim.pushes,
                   theta_max_deg=float(np.degrees(prim.theta_max)), support_turn_deg=turn, face_changed=bool(turn > 60.0), fell=bool(zf < -0.03 or zmin_min < -0.03), final_overhang=oh, final_com_margin=cm, settled_start=bool(settled),
                   eR_start=eR0, eR_end=(float(E.geodesic_deg(Rf, R_goal)) if R_goal is not None else None), n_ticks=n, wall_s=time.time() - t_wall, finished=time.strftime("%Y-%m-%d %H:%M:%S"), log=log)
        out.parent.mkdir(parents=True, exist_ok=True); E.atomic_json(E.jsonable(rec), out)
        print(f"[eflip] {tid} prep={ok}:{why} end={prim.endpoint}:{prim.reason} safety={reason} pushes={prim.pushes} theta_max={rec['theta_max_deg']:.0f} turn={turn:.0f} fell={rec['fell']} eR {eR0 and round(eR0)}->{rec['eR_end'] and round(rec['eR_end'])} n={n}", flush=True)
    finally:
        env.close()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ids", nargs="+", required=True); ap.add_argument("--tag", required=True); ap.add_argument("--margin", type=float, default=0.06); ap.add_argument("--phi", type=float, default=100.0)
    ap.add_argument("--frac", type=float, default=0.35); ap.add_argument("--yfrac", type=float, default=0.75); ap.add_argument("--version", default="v1"); a = ap.parse_args()
    for tid in a.ids:
        f = Path("results/phase_3_10/edge") / a.tag / f"{tid}.json"
        if not f.exists():
            run(tid, a, f)


if __name__ == "__main__":
    main()
