"""Teaser images (user 12-03 16:4x): post-skill states of DIFFERENT contact skills applied from ONE frame -- the pear (016_pear, grasp g61_0) and
the T06 plant pot over the 15 mm ledge, rollout E31h1_F62t3_ours_L100_s1 / unseen_combination / 016g0_T06 / reorient / root 941012, decision 6
(starts at tick 259; method_figs_62 flip2 frame01 is tick 263 of the same decision).
  A) simulated in the simulator: the logged state at tick 259 (robot joints, tool and object poses; velocities zero, the object is at rest) is
     set in a fresh physics env built like the evaluation run (same object, tool, grasp, ledge fixture, physics variant), then real candidate
     skills of that decision's candidate pool (push = slide / poke, yaw rotation, table pivot, seat) are executed with the controller's own
     executor (exec311.run_prim_full) and the post-skill state (after release and settle) is rendered. Each candidate starts from the same state.
  B) skills this start state's pool does not contain (table-edge pivot, fixture pivot) are taken from real logged rollouts of the SAME tool and
     object (pear grasp g61_4 + T06, Table IV selection run): the state before and after that decision.
Rendering: render-only (figs62L Scene), whole visible table, backdrop walls moved away, pear drawn in one uniform colour (its texture has seam
lines), same camera and crop for all images of part A. Output (local only): ~/Documents/KTH/method_figs_62/7_teaser_skill_effects/
  python scripts/v62/figs62T.py"""
import json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, "scripts/v61"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b")
import figs62L as F
import figs62N as N

OUT = F.OUT / "7_teaser_skill_effects"
J = "results/phase_6_1/checks/E31h1_F62t3_ours_L100_s1/unseen_combination/016g0_T06/reorient/W61/root_941012.json"; DEC = 6
CAM = dict(target=None)
PICK = dict(slide=2, poke=2, yawarc=3, tpivot=3, seat=2)
NAME = dict(slide="push_slide", poke="push_poke", yawarc="yaw_rotate", tpivot="table_pivot", seat="seat")
REAL = [("edge_pivot_eflip5", "results/phase_6_1/checks/SEL64_SEL_F62m_s0/s64medium@step8/016g4_T06/repose/W61/root_981029.json", 7),
        ("fixture_pivot_hpivot", "results/phase_6_1/checks/SEL64_SEL_F62m_s0/s64medium@step8/016g4_T06/repose/W61/root_981029.json", 12)]


def simulate(r, L, t0, cands):
    import argparse
    import mpc61 as X
    from opportunistic_play.phase311.exec311 import run_prim_full
    M7 = X.M7; P5 = X.P5; P38 = X.P38; X.inject_grasps(); split = json.loads(P38.P31.split_file().read_text()); M7.M52.GOAL["pivot_shift_m"] = M7.PIVOT57["base_m"]
    s57 = r["system57"]; ns = type("A", (), dict(assets="docs/cross_effector_wm_6_1/ASSETS_61.json", system=s57["id"], grasp=s57["grasp_id"]))(); sysd, grasp = M7.load_system57(ns, split)
    args = argparse.Namespace(asset=sysd["asset"], tool=grasp["tool"], seed=5590, pool=30, k=8, decisions=10, settle=14, scene_limit=900, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = P5.Collector5(args, split, grasp, s57["id"]); X.apply_variant(C, r["phase61"]["variant"]); M7.P39._cur["phys"] = C.phys5; sc = r["scene"]
    fx = [dict(name=f"fx{q}", center=f_["center"], half=f_["half"], yaw=f_.get("yaw", 0.0), mu=f_.get("mu", 0.6)) for q, f_ in enumerate(sc["fixtures"])]; bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]
    env = P38.make_rigid_env(C.a.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx); u = env.unwrapped; env.reset(seed=int(sc["seed"])); T = lambda x: torch.as_tensor(np.asarray(x, np.float32))[None]
    from mani_skill.utils.structs.pose import Pose
    out = []
    try:
        def set_start():
            u.agent.robot.set_qpos(T(L["qpos"][t0])); u.agent.robot.set_qvel(T(np.zeros_like(L["qpos"][t0])))
            for act, p, q in ((u.cube, L["cube_p"][t0], L["cube_q"][t0]), (u.tool, L["tool_p"][t0], L["tool_q"][t0])):
                act.set_pose(Pose.create_from_pq(T(p), T(q))); act.set_linear_velocity(T([0, 0, 0])); act.set_angular_velocity(T([0, 0, 0]))
            u.agent.controller.reset()
        set_start(); m0 = u.measure(); start = dict(qpos=np.asarray(m0["qpos"], float), cube=(np.asarray(m0["p"], float), np.asarray(m0["q"], float)))
        print("start object pose error vs log (cm):", round(100 * float(np.linalg.norm(start["cube"][0][:2] - np.asarray(L["cube_p"][t0], float)[:2])), 3), flush=True)
        for c in cands:
            set_start(); m0 = u.measure(); geom = M7.P311.PhysicalToolGeometry(C.a.tool, u.tool_info, m0["T_GT"], working=(0.0, 0.3))
            uu = {k: (np.asarray(v, float) if isinstance(v, list) else v) for k, v in c["u"].items() if k not in ("route", "stage", "src", "pert")}
            t1 = time.time(); rec, tr, _ = run_prim_full(env, u, geom, u.obj, bx, dict(uu), saved=None, log=False)
            res = dict(i=c["i"], family=c["family"], endpoint=rec.get("endpoint"), reason=rec.get("reason"), ticks=rec.get("charged"), theta_rel_deg=rec.get("theta_rel_deg"),
                       tilt_settled_deg=(rec.get("effect") or {}).get("tilt_settled"), ang_settled_deg=(rec.get("effect") or {}).get("ang_settled"), wall_s=round(time.time() - t1, 1),
                       qpos=np.asarray(u.agent.robot.get_qpos()[0].cpu().numpy(), float).tolist(), cube_p=u.cube.pose.p[0].cpu().numpy().tolist(), cube_q=u.cube.pose.q[0].cpu().numpy().tolist(),
                       tool_p=u.tool.pose.p[0].cpu().numpy().tolist(), tool_q=u.tool.pose.q[0].cpu().numpy().tolist(), wm_pred_J=(c.get("wm") or {}).get("J"))
            out.append(res); print(json.dumps({k: v for k, v in res.items() if k not in ("qpos", "cube_p", "cube_q", "tool_p", "tool_q")}), flush=True)
    finally:
        env.close()
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True); r, L = F.load_eval(J); d = r["decisions"][DEC]; t0 = int(d["tick"])
    pool = [c for c in d["cands"] if c.get("ok") and c.get("u")]; cands = []
    for fam, k in PICK.items():
        cs = [c for c in pool if c["family"] == fam]
        cands += [cs[int(round(x))] for x in np.linspace(0, len(cs) - 1, min(k, len(cs)))] if cs else []
    simf = OUT / "simulated_post_skill_states.json"
    if simf.exists():
        sims = json.loads(simf.read_text())
    else:
        sims = simulate(r, L, t0, cands); tmp = simf.with_suffix(".tmp"); tmp.write_text(json.dumps(dict(source=J, decision=DEC, start_tick=t0, rule=__doc__, results=sims), indent=1)); os.replace(tmp, simf); sims = json.loads(simf.read_text())
    sims = sims["results"] if isinstance(sims, dict) else sims
    # ---------------- render part A (same camera / crop for all)
    P = [json.loads(l) for l in open(F.OUT / "provenance.jsonl") if json.loads(l)["image"] == "2_flip_keyframes/flip2_016g0_T06_ledge15/frame01_t263.png"][-1]; cam = P["camera"]
    S = F.scene_of_eval(r)
    try:
        N.hide_backdrops(S); tinfo = N.uniform_tool(S, S.grasp["tool"]); tgt = np.array(cam["target"])
        states = [("00_start_tick259", L["qpos"][t0], (L["cube_p"][t0], L["cube_q"][t0]), (L["tool_p"][t0], L["tool_q"][t0]), None)]
        for n, s in enumerate(sims):
            nm = f"{n + 1:02d}_{NAME.get(s['family'], s['family'])}_cand{s['i']}_{s['endpoint']}"
            states.append((nm, s["qpos"], (s["cube_p"], s["cube_q"]), (s["tool_p"], s["tool_q"]), s))
        box = None
        for nm, q, cu, tl, s in states:
            S.state(q, cu, tl); _, _, seg, _ = S.shoot(tgt, cam["az"], cam["el"], cam["dist"]); b = F.zoom_box(np.isin(seg, list(S.I["tool"] | S.I["cube"] | S.I["grip"])), 1.25, 1200)
            box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
        for nm, q, cu, tl, s in states:
            path = OUT / "A_from_this_frame" / f"{nm}.png"
            S.state(q, cu, tl); rgb, Pw, seg, c2 = S.shoot(tgt, cam["az"], cam["el"], cam["dist"]); F.save(F.finish(rgb, S.mask(seg, Pw, ["robot", "tool", "cube", "fix", "table"]), box), path, white=True)
            F.prov(dict(image=str(path.relative_to(F.OUT)), source=J, decision=DEC, start_tick=t0, camera=c2, tool_recolour=tinfo,
                        what=("start state of decision 6 (logged)" if s is None else f"post-skill state SIMULATED from the logged start state: candidate {s['i']} ({s['family']}) of the decision's own candidate pool executed by exec311.run_prim_full; endpoint {s['endpoint']}"),
                        result=None if s is None else {k: v for k, v in s.items() if k not in ("qpos", "cube_p", "cube_q", "tool_p", "tool_q")}))
            print(path, flush=True)
    finally:
        S.close()
    # ---------------- part B: real rollouts of the same tool + object (edge pivot, fixture pivot)
    for nm, j, dd in REAL:
        r2, L2 = F.load_eval(j); S = F.scene_of_eval(r2)
        try:
            N.hide_backdrops(S); tinfo = N.uniform_tool(S, S.grasp["tool"]); dec = np.asarray(L2["decision"]).astype(int); t = np.where(dec == dd)[0]; ta, tb = int(t[0]), int(t[-1])
            obj = np.asarray(L2["cube_p"][tb], float); tl = np.asarray(L2["tool_p"][tb], float); tgt = 0.65 * obj + 0.35 * tl; tgt[2] = max(float(tgt[2]), 0.02)
            S.from_log(L2, tb); az = S.best_az(tgt, [0, 25, 50, 75, 100], 32, 0.55); box = None
            for i in (ta, tb):
                S.from_log(L2, i); _, _, seg, _ = S.shoot(tgt, az, 32, 0.55); b = F.zoom_box(np.isin(seg, list(S.I["tool"] | S.I["cube"] | S.I["grip"])), 1.3, 1200)
                box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
            for lab, i in (("before", ta), ("after", tb)):
                path = OUT / "B_same_tool_object_other_rollout" / f"{nm}_{lab}_t{i}.png"; S.from_log(L2, i); rgb, Pw, seg, c2 = S.shoot(tgt, az, 32, 0.55)
                F.save(F.finish(rgb, S.mask(seg, Pw, ["robot", "tool", "cube", "fix", "table"]), box), path, white=True)
                F.prov(dict(image=str(path.relative_to(F.OUT)), source=j, decision=dd, tick=i, family=str(L2["family"][i]), camera=c2, tool_recolour=tinfo,
                            what=f"real logged rollout of the same tool and object (pear grasp g61_4 + T06): state {lab} decision {dd}"))
                print(path, flush=True)
        finally:
            S.close()
    print(time.strftime("%H:%M:%S"), "FIGS62T_DONE", flush=True)


if __name__ == "__main__":
    main()
