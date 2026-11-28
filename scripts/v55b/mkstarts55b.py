"""Phase 5.5b data-composition experiments (user request 2026-11-26 13:15): sampled start configurations for teacher-recorded candidate groups.
Families (block on one of its 6 registered rest poses, uniform; yaw uniform unless stated; every state is placed, settled and validated with
the Phase 3.8 root validator: no penetration > 5 mm, no explosive velocity, settled):
  tedge  table edge: footprint edge 2 cm inside to 2.5 cm beyond the table edge (y = -0.22), COM >= 2 cm inside the edge
  redge  rail edge: block aligned with the rail (+-10 deg), footprint overlapping the 10 mm rail by 3-12 mm from either side, dropped from
         above the rail top so that it settles with one edge on the rail; accepted only with measured rail contact
  junc   table-rail junction: block flat, aligned with the rail (+-8 deg), one bottom edge 0.5-2 mm from the rail side (the table-rail corner
         line); accepted only if the settled footprint edge is within 3 mm of the rail side
  refine refinement: anywhere in the workspace >= 3 cm from rail and edge; goal = same face, yaw +-(5-45) deg, COM displacement 2-12 cm
Goals of the face-change families (tedge / redge / junc): even cont_id = 90-degree tilt to a neighbouring face (task reorient), odd cont_id =
face change + yaw + position (task repose), drawn by mpc52.draw_goal from the settled pose exactly as draw_goal54 does.
Writes start files {state, goal, com0, q0, ticks=0, cont_id, scene_root, task, kind, sample} for scripts/v55/mpc55x.py --start.
  P39_CTX=p55 ... PYTHONPATH=src python scripts/v55b/mkstarts55b.py --family tedge --ids 1700-1999 --out results/phase_5_5b/data/starts"""
import argparse, hashlib, json, os, sys
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v54"); sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "scripts/v5")
import mpc55x as X
from play36gr import to_np
from opportunistic_play.common import R_to_wxyz, wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX as PI, aggregate_pairs

EDGE_Y = X.P311.EDGE_Y


def ids_of(s):
    lo, hi = s.split("-"); return list(range(int(lo), int(hi) + 1))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--family", required=True, choices=["tedge", "redge", "junc", "refine"]); ap.add_argument("--ids", required=True); ap.add_argument("--out", required=True); ap.add_argument("--tries", type=int, default=25); a = ap.parse_args()
    P5 = X.P5; P38 = X.P38; split = json.loads(P38.P31.split_file().read_text()); sysd = P5.ASSETS["systems"]["B"]; grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]
    ns = argparse.Namespace(asset=sysd["asset"], tool=P5.ASSETS["tool"], seed=5590, pool=30, k=8, decisions=10, settle=14, scene_limit=900, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = P5.Collector5(ns, split, grasp, "B"); com_b = np.asarray(json.loads(Path("results/phase_5_5/data/t1/reposition/T1rec/manifest.json").read_text())["com_b"], float)
    out = Path(a.out) / a.family; out.mkdir(parents=True, exist_ok=True); log = []; env = None; fx0 = None
    for cid in ids_of(a.ids):
        task = "repose" if a.family == "refine" else ("reorient" if cid % 2 == 0 else "repose"); fo = out / f"start_{task}_{cid}.pt"
        if fo.exists():
            continue
        sc = C.scene5(cid); X.P39._cur["phys"] = C.phys5; fx = [dict(name=f"fx{k}", center=f_["center"], half=f_["half"], yaw=f_.get("yaw", 0.0), mu=f_.get("mu", 0.6)) for k, f_ in enumerate(sc["fixtures"])]; bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]
        rc = np.asarray(bx[0]["center"], float); rh = np.asarray(bx[0]["half"], float); assert abs(bx[0]["yaw"] - np.pi / 2) < 1e-6, "rail assumed along world y"
        rail_x0, rail_x1 = rc[0] - rh[1], rc[0] + rh[1]; rail_y0, rail_y1 = rc[1] - rh[0], rc[1] + rh[0]
        if env is None:                                                                             # one environment per process: the rail and table are identical for every scene
            env = P38.make_rigid_env(C.a.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx); fx0 = fx
        assert fx == fx0, "scene fixtures differ between start ids"
        u = env.unwrapped; env.reset(seed=int(sc["seed"]))
        rng = np.random.default_rng(int(hashlib.sha256(f"mkstarts55b|{a.family}|{cid}".encode()).hexdigest()[:12], 16)); RG = P5.RootGen5(env, u, u.obj, C.entry, bx, C.T_GT, rng, pose_i=C.sysd["start_pose_index"]); V = np.asarray(u.obj.hull.vertices, float); poses = C.entry["poses"]
        rec = None; state = None
        try:
            for t in range(a.tries):
                i = int(rng.integers(len(poses))); yaw = float(rng.uniform(-180, 180)); lift = 0.0; why = None
                if a.family in ("redge", "junc"):
                    yaw = float(rng.choice([0.0, 90.0, 180.0, -90.0]) + rng.uniform(-10 if a.family == "redge" else -8, 10 if a.family == "redge" else 8))
                Rs = R.from_euler("z", yaw, degrees=True) * R.from_quat(poses[i]["q_xyzw"]); Vw = Rs.apply(V); cm = Rs.apply(com_b)
                if a.family == "tedge":
                    x = float(rng.uniform(-0.15, 0.02)); y = EDGE_Y + float(rng.uniform(-0.025, 0.02)) - Vw[:, 1].min()
                    if (y + cm[1]) - EDGE_Y < 0.02:
                        continue
                elif a.family == "redge":
                    side = rng.choice([-1, 1]); ov = float(rng.uniform(0.003, 0.012)); y = float(rng.uniform(rail_y0 + 0.06, rail_y1 - 0.06))
                    x = (rail_x0 + ov - Vw[:, 0].max()) if side < 0 else (rail_x1 - ov - Vw[:, 0].min()); lift = 0.0105
                elif a.family == "junc":
                    side = rng.choice([-1, 1]); g = float(rng.uniform(0.0005, 0.002)); y = float(rng.uniform(rail_y0 + 0.06, rail_y1 - 0.06))
                    x = (rail_x0 - g - Vw[:, 0].max()) if side < 0 else (rail_x1 + g - Vw[:, 0].min())
                else:
                    x = float(rng.uniform(-0.17, 0.17)); y = float(rng.uniform(-0.12, 0.12))
                    if not X.ok_xy(np.array([x, y]) + cm[:2], EDGE_Y, bx):
                        continue
                RG._apply_object(np.array([x, y]), Rs)
                if lift > 0:
                    from mani_skill.utils.structs.pose import Pose
                    z = -Vw[:, 2].min() + lift + 0.0005; u.cube.set_pose(Pose.create_from_pq(torch.tensor([[x, y, z]], dtype=torch.float32), torch.tensor([R_to_wxyz(Rs)], dtype=torch.float32))); u.cube.set_linear_velocity(torch.zeros(1, 3)); u.cube.set_angular_velocity(torch.zeros(1, 3))
                ok, why, n, val = RG._validate(need_settle=True)
                if not ok:
                    continue
                m = u.measure(); agg = aggregate_pairs(m); Rm = wxyz_to_R(m["q"]); Vm = Rm.apply(V) + np.asarray(m["p"], float); com0 = np.asarray(m["p"], float) + Rm.apply(com_b); rail_c = bool(agg["active"][PI["step"]])
                if a.family == "redge" and not rail_c:
                    continue
                if a.family == "junc" and min(abs(Vm[:, 0].max() - rail_x0), abs(Vm[:, 0].min() - rail_x1)) > 0.003:
                    continue
                if a.family == "tedge" and com0[1] - EDGE_Y < 0.015:
                    continue
                g_rng = np.random.default_rng(int(hashlib.sha256(f"goal55b|{a.family}|{cid}".encode()).hexdigest()[:12], 16))
                if a.family == "refine":
                    yg = float(g_rng.choice([-1.0, 1.0]) * g_rng.uniform(5, 45)); Rg = R.from_euler("z", yg, degrees=True) * Rm; goal = None
                    for _ in range(200):
                        ang = float(g_rng.uniform(0, 2 * np.pi)); dist = float(g_rng.uniform(0.02, 0.12)); xy = com0[:2] + dist * np.array([np.cos(ang), np.sin(ang)])
                        if X.ok_xy(xy, EDGE_Y, bx):
                            goal = dict(kind="full", Rg=Rg, xy=xy, yaw_deg=yg, dist_m=dist, dir_deg=float(np.degrees(ang)), scored_pos=True, needs_face=False); break
                else:
                    g = X.M52.draw_goal(g_rng, com0, Rm, u.obj, bx, EDGE_Y, task == "repose"); goal = None if g is None else dict(g, kind="full" if task == "repose" else "tilt", scored_pos=task == "repose", needs_face=True)
                if goal is None:
                    continue
                goal["face"] = goal.get("face") or X.face_of(goal["Rg"].as_matrix())
                rec = dict(family=a.family, cont_id=cid, task=task, try_=t, pose_i=i, yaw_deg=yaw, xy=[x, y], face=X.face_of(Rm.as_matrix()), rail_contact=rail_c, com0=com0.round(5).tolist(), edge_dist_m=float(com0[1] - EDGE_Y), foot_to_edge_m=float(Vm[:, 1].min() - EDGE_Y), gap_to_rail_m=float(max(rail_x0 - Vm[:, 0].max(), Vm[:, 0].min() - rail_x1)) if (Vm[:, 1].max() > rail_y0 and Vm[:, 1].min() < rail_y1) else None, tilt_deg=float(np.degrees(np.arccos(np.clip(np.max(np.abs(Rm.as_matrix()[2, :])), -1, 1)))), goal_kind=goal["kind"], goal_face=goal["face"], val=val)
                state = to_np(u.get_state_dict()); break
        finally:
            pass
        if rec is None:
            log.append(dict(cont_id=cid, accepted=False)); print(json.dumps(log[-1]), flush=True); continue
        torch.save(dict(state=state, goal=goal, com0=com0, q0=np.asarray(R_to_wxyz(Rm), float), ticks=0, cont_id=cid, scene_root=cid, task=task, kind=a.family, sample=rec), str(fo) + ".tmp"); os.replace(str(fo) + ".tmp", fo); log.append(dict(rec, accepted=True)); print(json.dumps({k: (round(rec[k], 4) if isinstance(rec[k], float) else rec[k]) for k in ("family", "cont_id", "task", "face", "rail_contact", "edge_dist_m", "foot_to_edge_m", "gap_to_rail_m", "tilt_deg", "goal_face", "try_")}), flush=True)
    if env is not None:
        env.close()
    print("MKSTARTS_DONE", flush=True)


if __name__ == "__main__":
    main()
