"""Phase 3.1 goal-free play with a physically held tool (section 7.1 of the plan). Reuses the Phase 2.9 collector (proposal pool, labelled branch
set, settle, record schema) with: a physical acquisition of one training grasp per scene (2 attempts, charged), the tool geometry refreshed from
the measured relative pose at every decision, no pre-contact teleport (the arm navigates), drop = end of the branch and of the scene, and per-tick
tool state in the trajectory arrays (tool_p/q/v/w, T_GT, gap, retained, jaw_cmd) next to the Phase 2.9 arrays. Scenes alternate no fixture / the
Phase 2.9 step. Output: results/phase_3_1/play/<tool>/<object>/g<split>/ (index.json, rec_*.json, sc_*.npz) — the train28 shard layout.
  OPLAY_SPLIT=... PYTHONPATH=src python scripts/v31/play31.py --tool ycb:040_large_marker --asset 061_foam_brick --bank results/phase_3_1/grasps/GRASP_SPLIT_31.json --split train --ticks 3000 --seed 0 --out results/phase_3_1/play/...
"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src")
import opportunistic_play.play.play29 as P29
from opportunistic_play.common import R_to_wxyz, split_file, wxyz_to_R, geodesic_deg
from opportunistic_play.contacts.extract import PAIR_IDX, aggregate_pairs, label_modes
from opportunistic_play.envs.physical_tool import make_phys_env, PhysicalToolGeometry
from opportunistic_play.envs.robot_controller import DT, MedianReflex, SafetyMonitor, force_reflex, robot_force
from opportunistic_play.envs.scenes29 import STEP_29
from opportunistic_play.planning.eval28 import object_spec, settle
from opportunistic_play.play.collector import EpisodeLog
from opportunistic_play.play.effect_library import THETA_KEYS

PI = PAIR_IDX; TOOL_KEYS = ("tool_p", "tool_q", "tool_v", "tool_w", "T_GT", "retained", "jaw_cmd")


class EpisodeLog31(EpisodeLog):
    KEYS = EpisodeLog.KEYS + TOOL_KEYS

    def add_state(self, m, agg, modes, conf, step_idx):
        super().add_state(m, agg, modes, conf, step_idx)
        self.d["tool_p"].append(m["tool_p"]); self.d["tool_q"].append(m["tool_q"]); self.d["tool_v"].append(m["tool_v"]); self.d["tool_w"].append(m["tool_w"]); self.d["T_GT"].append(np.asarray(m["T_GT"], np.float32).reshape(16)); self.d["retained"].append(float(m["retained"])); self.d["jaw_cmd"].append(float(m["jaw_cmd"]))


P29.EpisodeLog = EpisodeLog31; P29.SAVE = P29.SAVE + TOOL_KEYS


def tilt_between(R0, R1):
    return float(np.degrees(np.arccos(np.clip(R0.inv().apply([0, 0, -1.0]) @ R1.inv().apply([0, 0, -1.0]), -1, 1))))


class Collector31(P29.Collector):
    def __init__(self, a, split, bank, grasp_ids):
        super().__init__(a, split); self.bank = bank; self.grasp_ids = list(grasp_ids); self.acq_log = []

    def scene(self, i):
        sc = super().scene(i); sc["fixtures"] = [dict(STEP_29)] if i % 2 == 1 else []; sc["arrangement"] = "step" if sc["fixtures"] else "none"; return sc

    def rollout(self, pl, c, saved, R_goal, q_pre, sc, mask):
        """Phase 2.9 rollout with the tool state per tick; a drop (both pads lost) ends the branch with reason 'drop'. No pre-contact teleport."""
        env = pl.env; u = env.unwrapped; u.set_state_dict(saved); u.agent.controller.reset(); wps = c["wps"]; nn = int(c["meta"].get("n_nav", 0))
        m = u.measure(); agg = aggregate_pairs(m); tl = EpisodeLog31(pl.obj); pv = agg; md, cf = label_modes(None, agg, m["w"], DT); tl.add_state(m, agg, md, cf, 0); self.g.update(m["T_GT"])
        it = dict(wps=wps, until=c["until"], jaw=c["jaw"], family=c["family"], expected=c["expected"], target_patch=c["target_patch"], meta=dict(c["meta"], n_nav=nn, touch_k=c["meta"].get("touch_k")), ticks=0, k=0, trail=[], actions=np.asarray(c["actions"]))
        q0 = np.asarray(m["q"], float).copy(); p0 = np.asarray(m["p"], float).copy(); R0 = wxyz_to_R(q0); nrc = 0; envc = False; fmax = 0.0; peak = 0.0; seq = []; n_fx = len(sc["fixtures"]); T = int(pl.c.get("intent_timeout", 90)); reason = None; safety = SafetyMonitor(); safety.reset(); reflex = MedianReflex(); T_ref = np.asarray(m["T_GT"]); slip = 0.0
        def tick(a):
            nonlocal m, agg, pv, nrc, envc, fmax, peak, reason, slip
            a = np.array(a, np.float32); a = (reflex(a, m) if self.a.reflex == 2 else force_reflex(a, m) if self.a.reflex else a); env.step(torch.as_tensor(a)[None]); m = u.measure(); agg = aggregate_pairs(m); md_, cf_ = label_modes(pv, agg, m["w"], DT); pv = agg; tl.add_action(a, "play31", "contact", 0.0); tl.add_state(m, agg, md_, cf_, 0)
            k_ = P29.contact_key(m, n_fx)[0]
            if not seq or seq[-1] != k_:
                seq.append(k_)
            nrc += int(bool(agg["active"][PI["robot"]])); envc = envc or bool(agg["active"][PI["step"]]); fmax = max(fmax, float(robot_force(m))); peak = max(peak, tilt_between(R0, wxyz_to_R(m["q"]))); reason = reason or safety.check(m)
            d = np.linalg.inv(T_ref) @ np.asarray(m["T_GT"]); slip = max(slip, 1000 * float(np.linalg.norm(d[:3, 3])))
            if not m["retained"]:
                reason = reason or "drop"
        n_set = 0
        while it["ticks"] < T and reason is None:
            in_c = bool(agg["active"][PI["robot"]]); pl._progress(it, m, in_c); cc = pl.gen.from_waypoints(m, it["wps"][it["k"]:], it["jaw"], it["family"], it["expected"], it["until"], it["target_patch"], it["meta"])
            if cc is None or pl._done(it, m):
                break
            for a in cc["actions"][:2]:
                tick(a); it["ticks"] += 1; it["touch_n"] = it.get("touch_n", 0) + 1 if bool(agg["active"][PI["robot"]]) else 0
                if reason:
                    break
            it["trail"].append(np.asarray(m["tcp_p"]).copy()); nb = max(1, pl.c["stall_ticks"] // 2)
            if len(it["trail"]) > nb and np.linalg.norm(it["trail"][-1] - it["trail"][-1 - nb]) < 0.003 and it["k"] == len(it["wps"]) - 1:
                break
        q1 = np.asarray(m["q"], float).copy(); p1 = np.asarray(m["p"], float).copy(); end_state = u.get_state_dict() if reason is None else None; moving = np.linalg.norm(m["w"]) > 0.15 or np.linalg.norm(m["v"]) > 0.01; tilted = tilt_between(R0, wxyz_to_R(q1)) > 6.0; touching = bool(agg["active"][PI["robot"]])
        if reason is None and (moving or tilted or touching):
            th = c["meta"]["theta"]; rp = np.asarray(m["tcp_p"], float) - 0.05 * wxyz_to_R(m["q"]).apply(np.asarray(th["a"], float)); rp[2] += 0.03; Rt = wxyz_to_R(m["tcp_q"])
            for _ in range(8):
                cc = pl.gen.from_waypoints(m, [(rp, Rt)], it["jaw"], it["family"], it["expected"], it["until"], it["target_patch"], it["meta"])
                if cc is None or reason:
                    break
                tick(cc["actions"][0]); n_set += 1
            calm = 0
            for _ in range(int(self.a.settle)):
                if reason:
                    break
                tick(np.zeros(7, np.float32)); n_set += 1; calm = calm + 1 if np.linalg.norm(m["v"]) < 0.01 and np.linalg.norm(m["w"]) < 0.05 else 0
                if calm >= 3:
                    break
        q2 = np.asarray(m["q"], float); p2 = np.asarray(m["p"], float); rest = np.linalg.norm(m["v"]) < 0.02 and np.linalg.norm(m["w"]) < 0.15; th = c["meta"]["theta"]; wp = c["wps"][min(nn, len(c["wps"]) - 1)]
        rec = dict(eff=self.g.eid, source=c["meta"].get("source"), theta={k: (np.asarray(th[k]).tolist() if isinstance(th.get(k), (list, tuple, np.ndarray)) else th.get(k)) for k in THETA_KEYS if k in th}, arm_reset=False, reason=reason,
                   effect=dict(contact=nrc, env=bool(envc), force=fmax, ticks=int(it["ticks"]), settle_ticks=n_set, status="play31", tilt_end=tilt_between(R0, wxyz_to_R(q1)), tilt_settled=tilt_between(R0, wxyz_to_R(q2)), tilt_peak=peak, rest=bool(rest), ang_settled=float(geodesic_deg(R0, wxyz_to_R(q2))), seq="".join(seq)),
                   graph=dict(q0=q0.tolist(), p0=p0.tolist(), q1=q1.tolist(), p1=p1.tolist(), q2=q2.tolist(), p2=p2.tolist(), pre_p=np.asarray(wp[0], float).tolist(), pre_q=np.asarray(R_to_wxyz(wp[1]), float).tolist(), q_goal=np.asarray(R_to_wxyz(R_goal), float).tolist()),
                   tool=dict(slip_max_mm=round(slip, 2), retained_end=bool(m["retained"]), T_GT_end=np.asarray(m["T_GT"]).round(5).tolist()))
        return rec, tl, end_state, (u.get_state_dict() if reason is None else None)

    def run_scene(self, i):
        from opportunistic_play.planning.mpc28 import make_planner
        a = self.a; sc = self.scene(i); rng = np.random.default_rng(sc["seed"]); fx = [dict(name="step", center=f["center"], half=f["half"], yaw=f.get("yaw", 0.0), mu=f.get("mu", 0.6)) for f in sc["fixtures"]] or None; q = sc["q_start_xyzw"]
        env = make_phys_env(a.tool, tool_collision=self.bank["tools"][a.tool]["collision"], object_spec=self.spec, fixtures=fx); u = env.unwrapped; out_r, out_t, stat = [], [], dict(decisions=0, invalid=0, acq_attempts=0, acq_ok=0, acq_ticks=0, drops=0)
        try:
            u.set_start(np.array([*sc["xy"], 0.03]), np.array([q[3], q[0], q[1], q[2]]), 0.0); env.reset(seed=int(rng.integers(1 << 31)))
            gid = self.grasp_ids[int(rng.integers(len(self.grasp_ids)))]; g_ = self.bank["grasps"][gid]; acq = None
            for att in range(2):                                                     # two acquisition attempts, both charged (acquisition first: settle() leaves the arm controller in a state that breaks the approach servo)
                stat["acq_attempts"] += 1; acq = u.acquire(np.asarray(g_.get("T_GT_requested", g_.get("T_GT")))); stat["acq_ticks"] += acq["ticks"]
                if acq["ok"]:
                    break
                env.reset(seed=int(rng.integers(1 << 31)))
            sc["grasp_id"] = gid; sc["grasp_split"] = g_["split"]; sc["acquisition"] = dict(ok=acq["ok"], reason=acq["reason"], attempts=stat["acq_attempts"], T_GT_after_lift=acq.get("T_GT_after_lift")); self.acq_log.append(sc["acquisition"])
            if not acq["ok"]:
                return sc, out_r, out_t, stat
            ok_r, n_r, ret_r = u.go_ready(); stat["acq_ticks"] += n_r; sc["ready"] = dict(reached=ok_r, ticks=n_r, retained=ret_r)
            if not ret_r:
                sc["acquisition"]["dropped_in_transport"] = True; stat["drops"] += 1; return sc, out_r, out_t, stat
            ok, _ = settle(env, u); m = u.measure(); start_valid = bool(ok) and abs(m["p"][0]) < 0.4 and abs(m["p"][1]) < 0.4 and m["retained"]; sc["start_valid"] = start_valid
            if not start_valid:
                stat["invalid"] = 1; return sc, out_r, out_t, stat
            stat["acq_ok"] = 1; m = u.measure(); self.g = PhysicalToolGeometry(a.tool, u.tool_info, m["T_GT"], working=tuple(self.bank["tools"][a.tool]["working"]))
            pl = make_planner("oracle", env, u, self.g, u.obj, a.tool, None, None, dict(candidates=a.k, frac_arc=0.7, frac_chain=0.0, frac_direct=0.0, w_library=0.0, w_chain=0.0, rising=True, fixture_set=True, min_turn=True, fly_turn=True, mem=False), rng=rng, mask=False); pl.reset(); pl.gen.H = 60; pl.gen.mpc_mode = True; bx = u.fixture_geometry(); t0 = time.time()
            for d in range(int(a.decisions)):
                if time.time() - t0 > float(a.scene_limit):
                    break
                m = u.measure(); self.g.update(m["T_GT"]); agg = aggregate_pairs(m); Rc = wxyz_to_R(m["q"]); R_goal = self.intention(rng, Rc); pl.z_rest = pl.z_rest or float(m["p"][2]); saved = u.get_state_dict(); pl.gen.env_contact_normal = agg["n_w"][PI["step"]].copy() if bool(agg["active"][PI["step"]]) else None
                cands, kind = self.pool(pl, m, Rc, R_goal, bx, rng); ok_c = []
                for c in cands:
                    if self.walk(pl, c, m) is not None:
                        ok_c.append((c, None))
                    if len(ok_c) >= 2 * int(a.pool) // 3:
                        break
                if not ok_c:
                    break
                sel = self.label_set(pl, [c for c, _ in ok_c], m, Rc, rng); ends = []; stat["decisions"] += 1
                for j in sel:
                    c, _ = ok_c[int(j)]; rec, tl, e1, e2 = self.rollout(pl, c, saved, R_goal, None, sc, False); rec.update(scene=i, decision=d, kind=kind, group=f"{i}:{d}", grasp_id=gid); rec["bin"] = self.bin_of(rec); out_r.append(rec); ends.append((rec, e1, e2))
                    if rec["effect"]["contact"] > 0 or rec["reason"] == "drop" or rng.random() < 0.2:
                        z = tl.arrays(); out_t.append({k: z[k].astype(np.float32) if z[k].dtype == np.float64 else z[k] for k in P29.SAVE})
                    if rec["reason"] == "drop":
                        stat["drops"] += 1
                ok_e = [x for x in ends if x[2] is not None and x[0]["tool"]["retained_end"]]
                if not ok_e:
                    break
                r = ok_e[int(rng.integers(len(ok_e)))]; r[0]["chosen"] = True
                for x in ends:
                    self.counts[x[0]["bin"]] = self.counts.get(x[0]["bin"], 0) + 1
                u.set_state_dict(r[1] if (r[1] is not None and rng.random() < float(a.p_hold)) else r[2])
        finally:
            env.close()
        return sc, out_r, out_t, stat


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tool", required=True); ap.add_argument("--asset", required=True); ap.add_argument("--bank", required=True); ap.add_argument("--split", default="train"); ap.add_argument("--ticks", type=int, default=30000); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--out", required=True)
    ap.add_argument("--pool", type=int, default=24); ap.add_argument("--k", type=int, default=8); ap.add_argument("--decisions", type=int, default=10); ap.add_argument("--settle", type=int, default=20); ap.add_argument("--scene-limit", type=float, default=600); ap.add_argument("--grasp-ids", nargs="*", default=None); x = ap.parse_args()
    split = json.loads(split_file().read_text()); bank = json.load(open(x.bank)); gids = x.grasp_ids or [g for g, v in bank["grasps"].items() if v["tool"] == x.tool and v["split"] == x.split]
    a = argparse.Namespace(asset=x.asset, tool=x.tool, seed=x.seed, pool=x.pool, k=x.k, decisions=x.decisions, settle=x.settle, scene_limit=x.scene_limit, select="uniform", pom=None, reflex=2, p_hold=0.5, mix="{}", scale=None, scenes="single", library=None)
    out = Path(x.out); out.mkdir(parents=True, exist_ok=True); f = out / "index.json"; C = Collector31(a, split, bank, gids)
    I = json.loads(f.read_text()) if f.exists() else dict(manifest=dict(object_spec=C.spec, args=vars(x), tool=x.tool, bank=x.bank, bank_sha=hashlib.sha256(Path(x.bank).read_bytes()).hexdigest()[:12], grasp_ids=gids, split=x.split, attachment="physical", play_version="31"), episodes=[], scenes=[], seconds=0.0, counts={}, ticks=0, acq_ticks=0, status="RUNNING")
    C.counts = dict(I.get("counts", {})); i = len(I["scenes"]); t_job = time.time()
    while I["ticks"] < x.ticks:
        t0 = time.time(); sc, recs, trajs, stat = C.run_scene(i); fn = f"sc_{i:05d}.npz"; fr = f"rec_{i:05d}.json"
        arrs = {f"{j}/{k}": v for j, z in enumerate(trajs) for k, v in z.items()}
        if arrs:
            P29.atomic_savez(out / fn, **arrs)
        P29.atomic_json(recs, out / fr); F = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]
        I["episodes"] += [dict(file=fn, key=j, effector_id=x.tool, n_ticks=int(len(z["action"])), fixtures=F, scene=i, grasp_id=sc.get("grasp_id"), grasp_split=sc.get("grasp_split")) for j, z in enumerate(trajs)]
        n_t = sum(int(len(z["action"])) for z in trajs); I["scenes"].append(dict(sc, n_rec=len(recs), stat=stat, wall=round(time.time() - t0, 1), ticks=n_t)); I["ticks"] += n_t; I["acq_ticks"] += stat["acq_ticks"]; I["counts"] = C.counts; I["seconds"] += time.time() - t0
        P29.atomic_json(I, f); i += 1
        print(f"[play31 {x.tool} {x.asset} {x.split}] scene {i} grasp {sc.get('grasp_id')} acq={stat['acq_ok']}/{stat['acq_attempts']} decisions {stat['decisions']} drops {stat['drops']} recs {len(recs)} ticks {I['ticks']}/{x.ticks} (+acq {I['acq_ticks']}) wall {time.time() - t_job:.0f}s", flush=True)
    I["status"] = "COMPLETE"; P29.atomic_json(I, f); print("done", len(I["scenes"]), "scenes", I["ticks"], "ticks", flush=True)


if __name__ == "__main__":
    main()
