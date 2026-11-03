"""Phase 2.9 interaction collection in random fixture scenes: every decision labels several contact primitives in the simulator from one saved state, then the object continues from the end of one of them, so tilted and leaning states are reached by contact, never placed.
No benchmark goal is used: an intention is a rotation drawn here, it only shapes which contacts are sampled, and each record stores it for ranking. Sampling mixture per decision:
  coverage     uniform contact-screw parameters;
  contact      rotation-following contacts and rising pushes for a random tilt or yaw;
  transition   fixture affordances (drive, brace, slide, pivot) from planning/affordances29.py.
Which proposals get labelled (--select active): those the Phase 2.8 outcome model expects to rotate most, those its members disagree on, and random ones. Which rollout continues: the rarest outcome so far (tilt bin, fixture contact). --select uniform labels and continues at random; that is the control.
After a rollout the tool backs off and the object settles, so each record has the pose at the end of the primitive and the settled pose; a tilt that falls back is visible in the label.
Arm reset: for a rollout that starts in free space the arm is placed at the proposal's pre-contact pose, reached by walking inverse kinematics along the free path, instead of simulating the travel. Only the arm moves; records carry arm_reset=True and the object is never placed.
Power loss: a finished scene is written atomically; resume reads index.json and goes on with the next scene. Rollouts of the lost scene are the only loss.
  python -m opportunistic_play.play.play29 --asset A --tool ycb:T --seconds 300 --seed 1 --out results/oplay29/play/f/A/T/ds --scenes mixed"""
from __future__ import annotations

import argparse, hashlib, json, os, time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import R_to_wxyz, dump_json, geodesic_deg, split_file, wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX, aggregate_pairs, label_modes
from opportunistic_play.envs.cube_scene import make_env
from opportunistic_play.envs.effectors import EffectorGeometry
from opportunistic_play.envs.robot_controller import DT, MedianReflex, SafetyMonitor, force_reflex, robot_force
from opportunistic_play.envs.scenes29 import STEP_29, env_fixtures, load_cfg, sample_scene, start_pose, world_hull
from opportunistic_play.envs.fixtures import depth
from opportunistic_play.planning.affordances29 import fixture_thetas
from opportunistic_play.planning.eval28 import object_spec, settle
from opportunistic_play.play.arc import rising_push
from opportunistic_play.play.collector import EpisodeLog
from opportunistic_play.play.effect_library import THETA_KEYS

SAVE = ("cube_p", "cube_q", "cube_v", "cube_w", "tcp_p", "tcp_q", "tcp_v", "tcp_w", "tokens", "modes", "agg_J", "action")
MIX = dict(coverage=0.2, contact=0.5, transition=0.3)


def atomic_savez(path, **arrs):
    tmp = Path(str(path) + ".tmp.npz"); np.savez_compressed(tmp, **arrs); os.replace(tmp, path)


def atomic_json(obj, path):
    tmp = Path(str(path) + ".tmp"); tmp.write_text(json.dumps(obj, default=lambda x: x.item() if hasattr(x, "item") else x.tolist())); os.replace(tmp, path)


def tilt_between(R0, R1):
    """Angle between the body-frame gravity directions of two orientations (deg)."""
    g = np.array([0, 0, -1.0]); a = R0.inv().apply(g); b = R1.inv().apply(g); return float(np.degrees(np.arctan2(np.linalg.norm(np.cross(a, b)), a @ b)))


def contact_key(m, n_fx):
    """Contact set of this tick: R robot, T table, F fixture, with the ids of the touched fixtures."""
    s = set(); ids = np.zeros(max(1, n_fx), bool)
    for c in m["contacts"]:
        if c["pair"] == "robot":
            s.add("R")
        elif c["pair"] == "table":
            s.add("T")
        else:
            s.add("F"); i = 0 if c["link"] == "step" else int(c["link"].split("_")[-1]); ids[min(i, len(ids) - 1)] = True
    return "".join(sorted(s)) or "-", ids


class Collector:
    def __init__(self, a, split):
        from opportunistic_play.objects import ObjectModel
        self.a = a; self.split = split; self.entry = split["objects"][a.asset]; self.spec = object_spec(split, a.asset)
        if a.scale:                                                           # geometry augmentation: a training object stretched along its body axes; stable poses of the original are only starts, physics settles them
            sc = [float(x) for x in a.scale.split(",")]; self.spec = dict(self.spec, scale=sc, name=f"{a.asset}@{a.scale}")
        self.V = np.asarray(ObjectModel.from_spec(self.spec).hull.vertices, float); self.g = EffectorGeometry(a.tool); self.cfg = load_cfg(); self.pom = None; self.counts = {}; self.mix = dict(MIX, **json.loads(a.mix)); self.t_used = 0.0
        if a.select == "active" and a.pom:
            from opportunistic_play.models.pom28 import POM
            self.pom = POM.load(a.pom)

    def scene(self, i):
        s = int(hashlib.sha256(f"{self.a.seed}:{self.a.asset}:{self.a.tool}:{i}".encode()).hexdigest(), 16) % (2 ** 31)
        if self.a.scenes == "canonical":                                      # the Phase 2.8 step, object anywhere in the start region that does not overlap it
            rng = np.random.default_rng(s)
            for _ in range(500):
                ip, yaw, xy, Rs = start_pose(rng, self.entry, self.cfg)
                if rng.random() < 0.3:
                    c = np.array(STEP_29["center"][:2]); xy = [float(c[0] + rng.uniform(-0.08, 0.08)), float(c[1] - 0.03 - rng.uniform(0.004, 0.03) - (Rs.apply(self.V)[:, 1].max()))]
                if depth(world_hull(self.V, Rs, xy), dict(STEP_29, half=np.asarray(STEP_29["half"]) + 0.003)).max() == 0:
                    return dict(seed=s, n=1, arrangement="canonical", holdout=False, fixtures=[dict(STEP_29)], pose=ip, yaw_deg=yaw, xy=xy, q_start_xyzw=Rs.as_quat().tolist(), rejected={})
            raise RuntimeError("no canonical start")
        return sample_scene(s, self.V, self.entry, n=1 if self.a.scenes == "single" else None, cfg=self.cfg)

    def intention(self, rng, Rc):
        """A rotation to aim the sampler at, drawn here, not a benchmark trial: about the vertical, toward a neighbouring stable pose of this hull, or a tilt about a random horizontal axis. Aiming at neighbouring poses gives labelled sets like the ones the planner meets on a tilt."""
        u = rng.random()
        if u < 0.25:
            return R.from_euler("z", float(rng.choice([-1, 1]) * rng.uniform(50, 180)), degrees=True) * Rc
        P = self.entry["poses"]; D = np.array(P[0]["down_b"], float) * 0 + np.array([x["down_b"] for x in P]); i = int(np.argmax(D @ Rc.inv().apply([0, 0, -1.0]))); opts = [x for x in (self.entry.get("valid_pairs") or []) if x["i"] == i]
        if u < 0.85 and opts:
            x = opts[int(rng.integers(len(opts)))]; Rp = R.from_quat(P[i]["q_xyzw"]); dz = (Rc * Rp.inv()).as_rotvec()[2]; rv = R.from_euler("z", dz).apply(np.asarray(x["rotvec_w"], float)); return R.from_rotvec(rv) * Rc
        ph = float(rng.uniform(-np.pi, np.pi)); ax = np.array([np.cos(ph), np.sin(ph), 0.0]); return R.from_rotvec(ax * np.radians(rng.uniform(60, 120))) * Rc

    def pool(self, pl, m, Rc, R_goal, fx, rng):
        kind = str(rng.choice(list(self.mix), p=np.array(list(self.mix.values())) / sum(self.mix.values()))); n = int(self.a.pool); out = []; rv = (R_goal * Rc.inv()).as_rotvec(); p = np.asarray(m["p"], float); Th = []
        if kind == "transition" and fx:
            Th = [(t, t.pop("src")) for t in fixture_thetas(pl.obj, Rc, p, fx, rng, n=n)]
        if kind == "contact":                                                 # the planner's own proposal distribution for this intention
            return pl._propose28(m, None, R_goal, Rc, n), kind
        if kind == "transition" and len(Th) < n // 3:
            Th += [(t, "arc" if t.get("arc") else "rise") for t in pl._arc_pool(m, Rc, R_goal, rv, n, rng)]
        if kind == "coverage" or len(Th) < n // 2:
            Th += [(pl.gen.sample_theta(m, rng), "cov") for _ in range(n)]
        for th, src in Th:
            if len(out) >= n:
                break
            c = pl.gen.instantiate(m, th, source=src)
            if c is not None:
                out.append(c)
        return out, kind

    def walk(self, pl, c, m):
        """Joint configuration at the pre-contact pose, by inverse kinematics along the free path in controller-sized steps; the rest of the path must solve too. None when the arm cannot do it."""
        from mani_skill.utils.structs.pose import Pose
        u = pl.env.unwrapped; ctrl = u.agent.controller.controllers["arm"]; k = ctrl.kinematics; rob = u.agent.robot; root = ctrl.root_link.pose.inv(); q = rob.get_qpos().clone(); lim = rob.get_qlimits()[0, :7].cpu().numpy(); p = np.asarray(m["tcp_p"], float); Rr = wxyz_to_R(m["tcp_q"]); nn = int(c["meta"].get("n_nav", 0)); q_pre = None
        for j, x in enumerate(c["wps"]):
            pw = np.asarray(x[0], float); rv = (x[1] * Rr.inv()).as_rotvec(); n = int(np.ceil(max(np.linalg.norm(pw - p) / 0.03, np.linalg.norm(rv) / 0.15, 1.0)))
            for i in range(1, n + 1):
                pi = p + (pw - p) * i / n; Ri = R.from_rotvec(rv * i / n) * Rr; sol = k.compute_ik(root * Pose.create_from_pq(torch.as_tensor(pi, dtype=torch.float32)[None], torch.as_tensor(R_to_wxyz(Ri), dtype=torch.float32)[None]), q)
                if sol is None:
                    return None
                a = sol[0, :7].cpu().numpy()
                if np.minimum(a - lim[:, 0], lim[:, 1] - a).min() < 0.03 or np.abs(a - q[0, :7].cpu().numpy()).max() > 0.6:
                    return None
                q[0, :7] = sol[0, :7]
            p, Rr = pw, x[1]
            if j == nn:
                q_pre = q.clone()
        return q_pre if q_pre is not None else q.clone()

    def rollout(self, pl, c, saved, R_goal, q_pre, sc, mask):
        """One labelled closed-loop intention from the saved state, same rules as execution, then back-off and settling. Returns the record, the trajectory, the states at the end of the primitive and after settling."""
        from opportunistic_play.contacts.extract import PAIR_IDX as PI
        env = pl.env; u = env.unwrapped; u.set_state_dict(saved); wps = c["wps"]; nn = int(c["meta"].get("n_nav", 0)); arm = False
        if q_pre is not None:
            rob = u.agent.robot; rob.set_qpos(q_pre); rob.set_qvel(torch.zeros_like(q_pre)); u.agent.controller.reset(); wps = wps[nn:]; arm = True
            if u.gpu_sim_enabled:
                raise RuntimeError("cpu only")
            env.step(torch.zeros(1, 7))
        m = u.measure(); agg = aggregate_pairs(m); tl = EpisodeLog(pl.obj); pv = agg; md, cf = label_modes(None, agg, m["w"], DT); tl.add_state(m, agg, md, cf, 0)
        it = dict(wps=wps, until=c["until"], jaw=c["jaw"], family=c["family"], expected=c["expected"], target_patch=c["target_patch"], meta=dict(c["meta"], n_nav=0 if arm else nn, touch_k=(1 if arm else c["meta"].get("touch_k"))), ticks=0, k=0, trail=[], actions=np.asarray(c["actions"]))
        q0 = np.asarray(m["q"], float).copy(); p0 = np.asarray(m["p"], float).copy(); R0 = wxyz_to_R(q0); nrc = 0; envc = False; fmax = 0.0; peak = 0.0; seq = []; n_fx = len(sc["fixtures"]); fx_t = []; T = int(pl.c.get("intent_timeout", 90)); reason = None; safety = SafetyMonitor(); safety.reset()
        reflex = MedianReflex()
        def tick(a):
            nonlocal m, agg, pv, nrc, envc, fmax, peak, reason
            a = np.array(a, np.float32)
            if mask:
                a[6] = 0.0
            a = (reflex(a, m) if self.a.reflex == 2 else force_reflex(a, m) if self.a.reflex else a); env.step(torch.as_tensor(a)[None]); m = u.measure(); agg = aggregate_pairs(m); md_, cf_ = label_modes(pv, agg, m["w"], DT); pv = agg; tl.add_action(a, "play29", "contact", 0.0); tl.add_state(m, agg, md_, cf_, 0)
            k_, ids = contact_key(m, n_fx); fx_t.append(ids)
            if not seq or seq[-1] != k_:
                seq.append(k_)
            nrc += int(bool(agg["active"][PI["robot"]])); envc = envc or bool(agg["active"][PI["step"]]); fmax = max(fmax, float(robot_force(m))); peak = max(peak, tilt_between(R0, wxyz_to_R(m["q"]))); reason = reason or safety.check(m)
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
        q1 = np.asarray(m["q"], float).copy(); p1 = np.asarray(m["p"], float).copy(); end_state = u.get_state_dict() if reason is None else None; moving = np.linalg.norm(m["w"]) > 0.15 or np.linalg.norm(m["v"]) > 0.01; tilted = tilt_between(R0, wxyz_to_R(q1)) > 6.0; touching = bool(agg["active"][PI["robot"]]); n_set = 0
        if reason is None and (moving or tilted or touching):                  # the tool leaves along the approach, then up; the object does what gravity says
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
        rec = dict(eff=self.g.eid, source=c["meta"].get("source"), theta={k: (np.asarray(th[k]).tolist() if isinstance(th.get(k), (list, tuple, np.ndarray)) else th.get(k)) for k in THETA_KEYS if k in th}, arm_reset=arm, reason=reason,
                   effect=dict(contact=nrc, env=bool(envc), force=fmax, ticks=int(it["ticks"]), settle_ticks=n_set, status="play29", tilt_end=tilt_between(R0, wxyz_to_R(q1)), tilt_settled=tilt_between(R0, wxyz_to_R(q2)), tilt_peak=peak, rest=bool(rest), ang_settled=float(geodesic_deg(R0, wxyz_to_R(q2))), seq=">".join(seq)[:80], fx_ids=[int(x) for x in np.flatnonzero(np.any(fx_t, 0))] if fx_t else []),
                   graph=dict(q0=q0.tolist(), p0=p0.tolist(), q1=q1.tolist(), p1=p1.tolist(), q2=q2.tolist(), p2=p2.tolist(), pre_p=np.asarray(wp[0], float).tolist(), pre_q=np.asarray(R_to_wxyz(wp[1]), float).tolist(), q_goal=np.asarray(R_to_wxyz(R_goal), float).tolist()))
        return rec, tl, end_state, (u.get_state_dict() if reason is None else None)

    def label_set(self, pl, cands, m, Rc, rng):
        """Which proposals to simulate. Active: predicted rotation and disagreement of the Phase 2.8 outcome model, the rest random."""
        K = int(self.a.k)
        if len(cands) <= K:
            return list(range(len(cands)))
        if self.pom is None:
            return list(rng.choice(len(cands), K, replace=False))
        com = np.asarray(m["p"], float) + Rc.apply(np.asarray(pl.obj.hull.center_mass, float)); nn = lambda c: int(c["meta"].get("n_nav", 0)); pres = [(c["wps"][min(nn(c), len(c["wps"]) - 1)][0], c["wps"][min(nn(c), len(c["wps"]) - 1)][1]) for c in cands]; sg = pl._near_box(com)
        rv, _, pm, _, _, _ = self.pom.predict(pl.obj, self.a.tool, Rc, com, [c["meta"]["theta"] for c in cands], pres, (sg["center"] if sg is not None else None), (sg["half"] if sg is not None else None))
        ang = (pm * np.linalg.norm(rv[..., :2], axis=-1)).mean(0); dis = np.linalg.norm(rv - rv.mean(0), axis=-1).mean(0); pick = []
        for order in (np.argsort(-ang), np.argsort(-dis)):
            for i in order:
                if len(pick) >= (K * 3) // 8 * (1 if not pick or len(pick) < (K * 3) // 8 else 2):
                    break
                if int(i) not in pick:
                    pick.append(int(i))
        rest = [i for i in range(len(cands)) if i not in pick]; rng.shuffle(rest); return (pick + rest)[:K]

    def bin_of(self, rec):
        e = rec["effect"]; return f"{min(int(e['tilt_settled'] // 30), 3)}{int(e['tilt_peak'] > 30)}{int(e['env'])}{int(rec['reason'] is not None)}"

    def run_scene(self, i):
        from opportunistic_play.planning.mpc28 import make_planner
        a = self.a; sc = self.scene(i); rng = np.random.default_rng(sc["seed"]); fx = env_fixtures(sc); q = sc["q_start_xyzw"]; env = make_env(a.tool, step=False, object_spec=self.spec, fixtures=fx); u = env.unwrapped; mask = self.g.fixed_aperture is not None; out_r = []; out_t = []; t0 = time.time(); stat = dict(decisions=0, invalid=0)
        try:
            u.set_start(np.array([*sc["xy"], 0.03]), np.array([q[3], q[0], q[1], q[2]]), 0.0); env.reset(seed=int(rng.integers(1 << 31))); ok, _ = settle(env, u); m = u.measure(); start_valid = bool(ok) and abs(m["p"][0]) < 0.4 and abs(m["p"][1]) < 0.4
            sc["start_valid"] = start_valid
            if not start_valid:
                stat["invalid"] = 1; return sc, out_r, out_t, stat
            pl = make_planner("oracle", env, u, self.g, u.obj, a.tool, None, None, dict(candidates=a.k, frac_arc=0.7, frac_chain=0.0, frac_direct=0.0, w_library=0.0, w_chain=0.0, rising=True, fixture_set=True, min_turn=True, fly_turn=True, mem=False), rng=rng, mask=mask); pl.reset(); pl.gen.H = 60; pl.gen.mpc_mode = True; bx = u.fixture_geometry() if fx else None
            for d in range(int(a.decisions)):
                if time.time() - t0 > float(a.scene_limit):
                    break
                m = u.measure(); agg = aggregate_pairs(m); Rc = wxyz_to_R(m["q"]); R_goal = self.intention(rng, Rc); pl.z_rest = pl.z_rest or float(m["p"][2]); saved = u.get_state_dict(); pl.gen.env_contact_normal = agg["n_w"][PAIR_IDX["step"]].copy() if bool(agg["active"][PAIR_IDX["step"]]) else None
                cands, kind = self.pool(pl, m, Rc, R_goal, bx, rng); free = not bool(agg["active"][PAIR_IDX["robot"]]) and np.linalg.norm(m["w"]) < 0.1; ok_c = []
                for c in cands:
                    qp = self.walk(pl, c, m)
                    if qp is not None:
                        ok_c.append((c, qp if free else None))
                    if len(ok_c) >= 2 * int(a.pool) // 3:
                        break
                if not ok_c:
                    break
                sel = self.label_set(pl, [c for c, _ in ok_c], m, Rc, rng); ends = []; stat["decisions"] += 1
                for j in sel:
                    c, qp = ok_c[int(j)]; rec, tl, e1, e2 = self.rollout(pl, c, saved, R_goal, qp, sc, mask); rec.update(scene=i, decision=d, kind=kind, group=f"{i}:{d}"); rec["bin"] = self.bin_of(rec); out_r.append(rec); ends.append((rec, e1, e2))
                    if rec["effect"]["contact"] > 0 or rng.random() < 0.2:
                        z = tl.arrays(); out_t.append({k: z[k].astype(np.float32) if z[k].dtype == np.float64 else z[k] for k in SAVE})
                ok_e = [x for x in ends if x[2] is not None]
                if not ok_e:
                    break
                if a.select == "active" and rng.random() > 0.2:                # continue from the rarest outcome so far
                    r = min(ok_e, key=lambda x: self.counts.get(x[0]["bin"], 0) + rng.random())
                else:
                    r = ok_e[int(rng.integers(len(ok_e)))]
                for x in ends:
                    self.counts[x[0]["bin"]] = self.counts.get(x[0]["bin"], 0) + 1
                r[0]["chosen"] = True
                u.set_state_dict(r[1] if (r[1] is not None and rng.random() < float(a.p_hold)) else r[2])     # sometimes the next decision starts with the tool still on the object
        finally:
            env.close()
        return sc, out_r, out_t, stat


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--asset", required=True); ap.add_argument("--tool", required=True); ap.add_argument("--seconds", type=float, default=300); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--out", required=True); ap.add_argument("--scenes", default="mixed", choices=["mixed", "single", "canonical"]); ap.add_argument("--select", default="active", choices=["active", "uniform"]); ap.add_argument("--pom", default="results/oplay28c/pom/p"); ap.add_argument("--k", type=int, default=8); ap.add_argument("--pool", type=int, default=30); ap.add_argument("--decisions", type=int, default=6); ap.add_argument("--settle", type=int, default=14); ap.add_argument("--p-hold", dest="p_hold", type=float, default=0.25); ap.add_argument("--mix", default="{}"); ap.add_argument("--reflex", type=int, default=1); ap.add_argument("--scale", default=""); ap.add_argument("--scene-limit", dest="scene_limit", type=float, default=120.0)
    a = ap.parse_args(); split = json.loads(split_file().read_text()); assert a.asset in split["train"] + split.get("dev_exposed", []), "play runs on training and development objects only"; out = Path(a.out); out.mkdir(parents=True, exist_ok=True); f = out / "index.json"; C = Collector(a, split); I = json.loads(f.read_text()) if f.exists() else dict(manifest=dict(object_spec=C.spec, args=vars(a), split=str(split_file())), episodes=[], scenes=[], seconds=0.0, counts={})
    C.counts = dict(I.get("counts", {})); budget_used = float(I["seconds"]); i = len(I["scenes"]); t_job = time.time(); base = budget_used
    while budget_used < a.seconds:
        t0 = time.time(); sc, recs, trajs, stat = C.run_scene(i); fn = f"sc_{i:05d}.npz"; fr = f"rec_{i:05d}.json"
        arrs = {f"{j}/{k}": v for j, z in enumerate(trajs) for k, v in z.items()}
        if arrs:
            atomic_savez(out / fn, **arrs)
        atomic_json(recs, out / fr); F = [dict(center=b["center"], half=b["half"], yaw=b["yaw"]) for b in sc["fixtures"]]
        I["episodes"] += [dict(file=fn, key=j, effector_id=a.tool, n_ticks=int(len(z["action"])), fixtures=F, scene=i) for j, z in enumerate(trajs)]; I["scenes"].append(dict(sc, n_rec=len(recs), stat=stat, wall=round(time.time() - t0, 1), play_version=2)); budget_used = base + time.time() - t_job; I["seconds"] = budget_used; I["counts"] = C.counts; atomic_json(I, f); i += 1
    print("done", len(I["scenes"]), "scenes", sum(s["n_rec"] for s in I["scenes"]), "records", sum(e["n_ticks"] for e in I["episodes"]), "ticks", round(budget_used), "s", flush=True)


if __name__ == "__main__":
    main()
