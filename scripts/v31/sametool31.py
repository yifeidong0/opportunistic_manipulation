"""Section 9.1: one tool, one object, several grasps / affordances. Common target / start / goal / fixture / seed (a manifest trial of the tool);
grasps chosen by family and split coverage (declared below), seen and held-out mixed.
  probe  matched working-part probe: the tool's working patch is commanded along the SAME world path (approach above the object's side, descend,
         push 8 cm through the object) for every grasp; the TCP pose follows from the realized T_GT (T_WG = T_WT_desired T_GT^-1). Isolates reach,
         clearance and torque transmission; an unreachable pose is a recorded outcome.
  mpc    the same controller (w31) adapts to each grasp from the same start (eval31.run_pair, physical branch only).
Records in the evaluation format (video31 replays them) -> results/phase_3_1/sametool/<mode>/<grasp>.json and a side manifest for the renderer.
  OPLAY_SPLIT=... PYTHONPATH=src python scripts/v31/sametool31.py --mode probe [--tool ycb:031_spoon --trial <id>]"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v31")
from opportunistic_play.bench210.eval210 import atomic_json, object_spec, TB, forces
from opportunistic_play.common import R_to_wxyz, wxyz_to_R
from opportunistic_play.envs.physical_tool import make_phys_env
from opportunistic_play.grasps31.proposals import regions
from opportunistic_play.planning.eval28 import settle

D = Path("docs/cross_effector_wm_3_1"); BANK = json.load(open(D / "GRASP_SPLIT_31.json")); MAN = json.load(open(D / "MANIFEST_31.json")); T = {t["id"]: t for c in MAN["cells"].values() for t in c["trials"]}
GRASPS = {"ycb:031_spoon": ["031_spoon:015", "031_spoon:006", "031_spoon:026", "031_spoon:014", "031_spoon:000", "031_spoon:034"]}   # transverse / reversed / axial seen, transverse / axial held-out, reversed dev (declared 01:30 before any outcome)


def rel(T_a, T_b):
    d = np.linalg.inv(np.asarray(T_a)) @ np.asarray(T_b); return 1000 * float(np.linalg.norm(d[:3, 3])), float(np.degrees(np.linalg.norm(R.from_matrix(d[:3, :3]).as_rotvec())))


def log_init(m, com):
    return dict(q=[m["q"].round(5).tolist()], p=[m["p"].round(5).tolist()], com=[com.round(5).tolist()], tcp=[m["tcp_p"].round(5).tolist()], tcpq=[m["tcp_q"].round(5).tolist()], qpos=[m["qpos"].round(5).tolist()], tool_p=[m["tool_p"].round(5).tolist()], tool_q=[m["tool_q"].round(5).tolist()], eR=[0.0], ep=[0.0], F=[forces(m)], Ff=[round(m["acc"].get("finger|tool", {}).get("F_mean", 0.0), 2)], slip=[0.0], retained=[bool(m["retained"])], dec=[], reflex=[])


def log_add(L, m, com, T_ref):
    mm, dg = rel(T_ref, m["T_GT"])
    for k, v in (("q", m["q"]), ("p", m["p"]), ("com", com), ("tcp", m["tcp_p"]), ("tcpq", m["tcp_q"]), ("qpos", m["qpos"]), ("tool_p", m["tool_p"]), ("tool_q", m["tool_q"])):
        L[k].append(np.asarray(v).round(5).tolist())
    L["eR"].append(0.0); L["ep"].append(0.0); L["F"].append(forces(m)); L["Ff"].append(round(m["acc"].get("finger|tool", {}).get("F_mean", 0.0), 2)); L["slip"].append(round(mm, 2)); L["retained"].append(bool(m["retained"])); return mm, dg


def probe_logged(t, gid, out, direction="base", z_push=0.025):
    """Matched working-part probe, every control tick logged. Desired TOOL path (world), identical for all grasps of the tool: lift the held tool
    clear (TCP z >= 0.32, current orientation), bring the working patch above the object's near side (the side facing the robot base) with the tool
    horizontal (axis handle->working end along the base->object direction r, flat normal up) at 15 cm height, descend to 1.5 cm height 2 cm short
    of the side, push 8 cm along r through the object. The TCP target follows from the realized grasp: T_WG = T_WT_desired T_GT^-1."""
    g = BANK["grasps"][gid]; split = json.loads(TB.read_text()); boxes = t.get("boxes") or None; fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(boxes)] if boxes else None
    env = make_phys_env(t["tool"], tool_collision=BANK["tools"][t["tool"]]["collision"], object_spec=object_spec(split, t["asset"]), fixtures=fx); u = env.unwrapped
    rec = dict(id=f"probe{direction[0]}_{gid.replace(':', '-')}", pair_id=f"probe_{direction}_{gid}", attachment="physical", mode="probe", direction=direction, grasp_id=gid, grasp_split=("seen" if g["split"] == "train" else ("held_out" if g["split"] == "test" else "dev")), asset=t["asset"], tool=t["tool"], family="probe", stratum=None, n_fix=t["n_fix"], seed=0, ctrl="matched working-part probe", success=False, success_task=False, t_success=None, drop_tick=None)
    try:
        q0 = R.from_quat(t["q_start_xyzw"]); u.set_start(np.array([*t["origin_xy"], 0.03]), R_to_wxyz(q0), 0.0); env.reset(seed=1000 + int(t["entry_k"])); acq = u.acquire(np.asarray(g["T_GT_requested"])); rec["acquisition"] = dict(ok=acq["ok"], reason=acq["reason"], ticks=acq["ticks"], T_GT_after_lift=acq.get("T_GT_after_lift"))
        if not acq["ok"]:
            rec["reason"] = "acquisition_failed"; rec["log"] = {}; rec["n_actions"] = 0; return rec
        ok_r, n_r, ret_r = u.go_ready(); settle(env, u); m = u.measure(); com_b = np.asarray(u.obj.hull.center_mass, float); com = lambda m_: np.asarray(m_["p"], float) + wxyz_to_R(m_["q"]).apply(com_b); T_ref = np.asarray(m["T_GT"]); L = log_init(m, com(m)); state = dict(n=0, drop=None, slip=(0.0, 0.0))
        _step = u.step
        def step_logged(action):
            r_ = _step(action); m_ = u.measure(); mm, dg = log_add(L, m_, com(m_), T_ref); state["n"] += 1; state["slip"] = (max(state["slip"][0], mm), max(state["slip"][1], dg))
            if not m_["retained"] and state["drop"] is None:
                state["drop"] = state["n"]
            return r_
        u.step = step_logged
        V = u.tool_info["V_mesh"]; reg = regions(V, dict(handle=BANK["tools"][t["tool"]]["handle"], working=BANK["tools"][t["tool"]]["working"])); w_body = V[(reg["t"] >= reg["working"][0]) & (reg["t"] <= reg["working"][1])].mean(0); ax_b = np.asarray(reg["axis"], float)
        Vc = V - V.mean(0); n_b = np.linalg.svd(Vc, full_matrices=False)[2][2]; n_b = n_b - ax_b * (n_b @ ax_b); n_b /= np.linalg.norm(n_b); n_b = n_b if n_b[2] >= 0 else -n_b
        base = np.asarray(u.agent.robot.pose.p[0].cpu().numpy(), float); pc = com(m); r_ = pc[:2] - base[:2]; r_ = np.array([*(r_ / np.linalg.norm(r_)), 0.0])
        if direction == "side":
            r_ = np.array([-r_[1], r_[0], 0.0])                                       # push across the base direction: the handle (and the arm) stays beside the object, not between it and the base
        Vw = wxyz_to_R(m["q"]).apply(np.asarray(u.obj.hull.vertices, float)) + np.asarray(m["p"], float); near_half = float(pc @ r_ - (Vw @ r_).min())
        side = pc - (near_half + 0.015) * r_; side[2] = z_push
        R_WT = R.align_vectors([-r_, [0, 0, 1.0]], [ax_b, n_b])[0]                        # tool axis (+ = handle) along -r: handle toward the robot, working end away; flat normal up
        def T_desired(patch_w):
            T_ = np.eye(4); T_[:3, :3] = R_WT.as_matrix(); T_[:3, 3] = patch_w - R_WT.apply(w_body); return T_
        T_lift = np.asarray(m["T_WG"]).copy(); T_lift[2, 3] = max(T_lift[2, 3], 0.32)
        stages = [("lift", None), ("above", side - 0.03 * r_ + np.array([0, 0, 0.135])), ("descend", side - 0.02 * r_), ("push", side + 0.06 * r_)]; outcome = {}; p_obj0 = pc.copy(); reason = None
        for name, patch in stages:
            T_WG = T_lift if patch is None else T_desired(patch) @ np.linalg.inv(np.asarray(m["T_GT"])); ok, n = u.servo(T_WG, max_ticks=(30 if name != "push" else 40), tol_mm=6.0, tol_deg=6.0); m = u.measure(); mm, dg = rel(T_ref, m["T_GT"]); _, d_res, a_res = u.action_toward(T_WG)
            outcome[name] = dict(reached=bool(ok), ticks=n, residual_mm=round(1000 * d_res, 1), residual_deg=round(a_res, 1), slip_mm=round(mm, 2), slip_deg=round(dg, 2), retained=bool(m["retained"]), object_moved_cm=round(100 * float(np.linalg.norm(com(m)[:2] - p_obj0[:2])), 2), tcp_z=round(float(m["tcp_p"][2]), 3))
            if state["drop"] is not None:
                reason = "drop"; break
        m = u.measure(); d_obj = float(np.linalg.norm(com(m)[:2] - p_obj0[:2]))
        rec.update(outcome=outcome, object_moved_cm=round(100 * d_obj, 2), n_actions=state["n"], reason=reason, drop_tick=state["drop"], retained_end=bool(m["retained"]), slip_max_mm=round(state["slip"][0], 2), slip_max_deg=round(state["slip"][1], 2), success_task=bool(d_obj > 0.03), success=bool(d_obj > 0.03 and m["retained"] and state["drop"] is None), log=L, T_GT_start=T_ref.round(5).tolist(), T_GT_end=np.asarray(m["T_GT"]).round(5).tolist(), acquisition_ticks=acq["ticks"] + n_r, path=dict(r=r_.round(4).tolist(), side=side.round(4).tolist(), near_half_cm=round(100 * near_half, 2)))
    finally:
        env.close()
    return rec


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--mode", default="probe", choices=["probe", "mpc"]); ap.add_argument("--dir", default="base", choices=["base", "side"]); ap.add_argument("--tool", default="ycb:031_spoon"); ap.add_argument("--trial", default="g31_031_spoon-015_061_foam_bri_none_rot_00"); ap.add_argument("--ctrl", default="w31"); a = ap.parse_args()
    t = T[a.trial]; out = Path("results/phase_3_1/sametool") / a.mode; out.mkdir(parents=True, exist_ok=True); side = {}
    for gid in GRASPS[a.tool]:
        f = out / f"{a.dir[0]}_{gid.replace(':', '-')}.json"
        if a.mode == "probe":
            tt = dict(t, id=f"probe{a.dir[0]}_{gid.replace(':', '-')}", pair_id=f"probe_{a.dir}_{gid}", grasp_id=gid, grasp_split=("seen" if BANK["grasps"][gid]["split"] == "train" else "held_out"), family="probe", direction=a.dir); [tt.pop(k, None) for k in ("q_goal_xyzw", "p_goal_xy", "goal_origin_xy", "stratum")]; cx, cy = t["origin_xy"]; tt["cam"] = [[cx + 0.24, cy - 0.34, 0.27], [cx, cy, 0.04]]; side[tt["id"]] = tt
            if not f.exists():
                t0 = time.time(); r = probe_logged(t, gid, out, direction=a.dir); atomic_json(r, f); print(f"[probe] {gid} acq={r['acquisition']['ok']} reason={r.get('reason')} outcome={r.get('outcome')} moved={r.get('object_moved_cm')}cm slip={r.get('slip_max_mm')}mm {time.time() - t0:.0f}s", flush=True)
        else:
            import eval31
            spec = dict(eval31.C31[a.ctrl], name=a.ctrl); wm = None
            if spec.get("wm"):
                from opportunistic_play.models.wm28 import load_any
                wm = load_any(spec["wm"])
            tt = dict(t, id=f"mpc_{gid.replace(':', '-')}", pair_id=f"mpc_{gid}", grasp_id=gid, grasp_split=("seen" if BANK["grasps"][gid]["split"] == "train" else "held_out")); side[tt["id"]] = tt; (out / "physical").mkdir(exist_ok=True)
            if not (out / "physical" / f"{tt['id']}.json").exists():
                eval31.run_pair(tt, spec, wm, ["physical"], 600, 0, out)
    atomic_json(side, Path("results/phase_3_1/sametool") / f"trials_{a.mode}{'_' + a.dir if a.mode == 'probe' else ''}.json"); print("side manifest", len(side))


if __name__ == "__main__":
    main()
