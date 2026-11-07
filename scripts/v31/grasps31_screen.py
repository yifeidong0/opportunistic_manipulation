"""Phase 3.1 grasp funnel for one tool: proposals -> geometric screen -> stratified 48 -> physical screen (acquire, transport, hold, loads at the
working patch, torques about the axis, release). One record per candidate written atomically to results/phase_3_1/grasps/<tool>/cand_<i>.json
(resumable: existing records are skipped). Summary -> results/phase_3_1/grasps/<tool>/funnel.json.
  OPLAY_SPLIT=... PYTHONPATH=src python scripts/v31/grasps31_screen.py --tool ycb:040_large_marker [--n 1200 --keep 48 --seed 0]"""
import argparse, json, os, sys, time
from pathlib import Path

import numpy as np
import torch
import yaml
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src")
from opportunistic_play.envs.physical_tool import make_phys_env
from opportunistic_play.grasps31.proposals import propose, stratified_pick, regions, exposed_working

CFG = yaml.safe_load(open("src/opportunistic_play/configs/phase31_physical_grasps.yaml"))


def atomic_json(obj, path):
    tmp = str(path) + ".tmp"; Path(tmp).write_text(json.dumps(obj, indent=1, default=lambda x: x.tolist() if hasattr(x, "tolist") else str(x))); os.replace(tmp, path)


def rel(T_a, T_b):
    d = np.linalg.inv(np.asarray(T_a)) @ np.asarray(T_b); return 1000 * float(np.linalg.norm(d[:3, 3])), float(np.degrees(np.linalg.norm(R.from_matrix(d[:3, :3]).as_rotvec())))


def settle(u, n, log=None):
    for _ in range(n):
        u.step(torch.zeros(1, 7))


def physical_screen(u, V, reg, T_GT, prior):
    """Acquire, transport, hold, load and torque probes, release. Returns the record."""
    rec = dict(ok_acquire=False); env_reset = u
    rec["acquire"] = u.acquire(T_GT)
    if not rec["acquire"]["ok"]:
        return rec
    rec["ok_acquire"] = True; ref = np.asarray(rec["acquire"]["T_GT_after_lift"]); m = u.measure(); T0 = m["T_WG"]; thr = CFG["slip_thresholds"]
    # free hold 1 s
    settle(u, 10); m = u.measure(); mm, dg = rel(ref, m["T_GT"]); rec["hold"] = dict(slip_mm=mm, slip_deg=dg, retained=m["retained"], ok=bool(m["retained"] and mm <= thr["hold_mm"] and dg <= thr["hold_deg"]))
    # transport: three orientations and a lateral + vertical path at controller speed
    rec["transport"] = []; worst = (0.0, 0.0)
    for name, dR, dp in (("tilt_x+30", R.from_rotvec([0.5, 0, 0]), [0, 0, 0]), ("tilt_y-30", R.from_rotvec([0, -0.5, 0]), [0, 0, 0]), ("yaw+60", R.from_rotvec([0, 0, 1.0]), [0, 0, 0]), ("lateral", R.identity(), [0.0, -0.12, 0.0]), ("down", R.identity(), [0.0, -0.12, -0.05])):
        T = np.eye(4); T[:3, :3] = (dR * R.from_matrix(T0[:3, :3])).as_matrix(); T[:3, 3] = T0[:3, 3] + np.asarray(dp); ok, n = u.servo(T, max_ticks=20, tol_mm=5.0, tol_deg=5.0); settle(u, 5)
        m = u.measure(); mm, dg = rel(ref, m["T_GT"]); worst = (max(worst[0], mm), max(worst[1], dg)); rec["transport"].append(dict(stage=name, reached=bool(ok), retained=m["retained"], slip_mm=mm, slip_deg=dg))
        if not m["retained"]:
            rec["transport_drop"] = name; return rec
    rec["transport_worst_mm_deg"] = list(worst); rec["transport_ok"] = bool(worst[0] <= thr["probe_mm"] and worst[1] <= thr["probe_deg"])
    # loads at the working patch centre (world point from the current tool pose), 1 s each, 0.5 s settle; torques about the tool axis
    Vw = V[(reg["t"] >= reg["working"][0]) & (reg["t"] <= reg["working"][1])]; w_body = Vw.mean(0); rec["loads"] = []; cap = 0.0; capT = 0.0
    for F in CFG["loads_N"]:
        m = u.measure(); before = m["T_GT"]; pw = (m["T_WT"] @ np.r_[w_body, 1.0])[:3]; dirs = [np.array([1.0, 0, 0]), np.array([0, 0, -1.0])]
        for d in dirs:
            for k in range(10):
                m = u.measure(); pw = (m["T_WT"] @ np.r_[w_body, 1.0])[:3]; u.apply_tool_force(F * d, pw); u.step(torch.zeros(1, 7))
            settle(u, 5); m = u.measure(); mm, dg = rel(before, m["T_GT"]); mm_r, dg_r = rel(ref, m["T_GT"]); ev = bool(mm > thr["probe_mm"] or dg > thr["probe_deg"]); rec["loads"].append(dict(F_N=F, dir=d.tolist(), slip_mm=mm, slip_deg=dg, drift_from_lift_mm=mm_r, drift_from_lift_deg=dg_r, retained=m["retained"], slip_event=ev))
            if not m["retained"]:
                rec["load_drop_N"] = F; return rec
            if ev:
                rec["load_slip_N"] = rec.get("load_slip_N", F)
        if not rec.get("load_slip_N"):
            cap = F
    rec["load_capacity_at_least_N"] = cap
    rec["torques"] = []
    for tq in CFG["torques_Nm"]:
        m = u.measure(); before = m["T_GT"]; ax_w = m["T_WT"][:3, :3] @ reg["axis"]
        for k in range(10):
            for body in u.tool._bodies:
                body.add_force_torque(np.zeros(3, np.float32), (tq * ax_w).astype(np.float32))
            u.step(torch.zeros(1, 7))
        settle(u, 5); m = u.measure(); mm, dg = rel(before, m["T_GT"]); ev = bool(mm > thr["probe_mm"] or dg > thr["probe_deg"]); rec["torques"].append(dict(tau_Nm=tq, slip_mm=mm, slip_deg=dg, retained=m["retained"], slip_event=ev))
        if not m["retained"]:
            rec["torque_drop_Nm"] = tq; return rec
        if ev:
            rec["torque_slip_Nm"] = rec.get("torque_slip_Nm", tq)
        else:
            capT = tq
    rec["torque_capacity_at_least_Nm"] = capT
    m = u.measure(); rec["final"] = dict(retained=m["retained"], drift_from_lift=list(rel(ref, m["T_GT"])), T_GT_final=m["T_GT"].tolist())
    rec["stable"] = bool(rec["hold"]["ok"] and rec["transport_ok"] and rec.get("load_capacity_at_least_N", 0) >= 1.0 and m["retained"])
    rec["release"] = dict(tool_z_before=float(m["tool_p"][2])); m2 = u.release(ticks=15); rec["release"].update(tool_z_after=float(m2["tool_p"][2]), fell=bool(m2["tool_p"][2] < rec["release"]["tool_z_before"] - 0.03), finger_contact_after=m2["finger_links_on_tool"])
    return rec


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tool", required=True); ap.add_argument("--n", type=int, default=1200); ap.add_argument("--keep", type=int, default=48); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--out", default="results/phase_3_1/grasps"); a = ap.parse_args()
    prior = CFG["tools"][a.tool]; out = Path(a.out) / a.tool.split(":")[1]; out.mkdir(parents=True, exist_ok=True)
    env = make_phys_env(a.tool, tool_collision=prior["collision"]); u = env.unwrapped; env.reset(seed=a.seed); V = u.tool_info["V_mesh"]
    props, reg = propose(V, prior, n=a.n, seed=a.seed); feas = [p for p in props if p["ok"]]; picked = stratified_pick(props, k=a.keep, seed=a.seed)
    from collections import Counter
    funnel = dict(tool=a.tool, prior=prior, n_proposed=len(props), n_geometry_feasible=len(feas), reject_reasons=dict(Counter(r for p in props for r in p["reasons"])), by_family_feasible=dict(Counter(p["family"] for p in feas)), n_picked=len(picked), collision_pieces=u.n_collision_pieces, tool_mass_kg=u.tool_mass, length_m=reg["length"], physics=CFG["physics"], acquisition=CFG["acquisition"])
    atomic_json(dict(funnel=funnel, proposals=props), out / "proposals.json"); print("funnel", {k: v for k, v in funnel.items() if k not in ("prior", "physics", "acquisition")}, flush=True)
    for i, p in enumerate(picked):
        f = out / f"cand_{i:03d}.json"
        if f.exists():
            continue
        t0 = time.time(); env.reset(seed=a.seed + i); rec = dict(id=i, proposal=p, tool=a.tool); rec.update(physical_screen(u, V, reg, np.asarray(p["T_GT"]), prior)); rec["seconds"] = round(time.time() - t0, 1); atomic_json(rec, f)
        print(f"cand {i:03d} {p['family']:10s} s={p['station']:+.3f} roll={np.degrees(p['roll']):+.0f} acq={rec['ok_acquire']} hold={rec.get('hold', {}).get('ok')} transport={rec.get('transport_ok')} worst={rec.get('transport_worst_mm_deg')} loadN>={rec.get('load_capacity_at_least_N')} tq>={rec.get('torque_capacity_at_least_Nm')} stable={rec.get('stable')} {rec['seconds']}s", flush=True)
    recs = [json.loads(f.read_text()) for f in sorted(out.glob("cand_*.json"))]; funnel.update(n_acquired=sum(r["ok_acquire"] for r in recs), n_transport_ok=sum(bool(r.get("transport_ok")) for r in recs), n_stable=sum(bool(r.get("stable")) for r in recs), n_screened=len(recs))
    atomic_json(funnel, out / "funnel.json"); print("done", {k: funnel[k] for k in ("n_proposed", "n_geometry_feasible", "n_picked", "n_screened", "n_acquired", "n_transport_ok", "n_stable")}, flush=True)


if __name__ == "__main__":
    main()
