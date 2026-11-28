"""Phase 5.2 reorientation MPC (CLAUDE_INSTRUCTIONS_52 §10) on the fixed box system with the registered interior fixture layout (play52 /
scene52). Built on the Phase 5 MPC (scripts/v5/mpc5.py: frozen start family, library proposals, deployable nominal-command contract,
Phase 3.11 executor, hold-and-measure) with:
  goals      a support-face-change reorientation goal per root, frozen by the root seed: R_goal = Rot(horizontal long body axis, 90°) · R0 in the
             sense that moves the box top away from the robot base (+x; toward +y when the long axis lies along x) — the box ends resting on a
             long narrow side; the planar reference is the COM shifted 12 cm along the tilt direction (the median COM travel of stable face changes in the development collections). FULL-POSE goals (odd roots) add a yaw
             of ±U(20, 60)° and a 3 cm planar offset in a free direction; orientation-only goals (even roots) score rotation only. No 'stand the
             thin box upright' goal (user standard).
  stage cost one route-stage objective shared by EVERY selector (learned and privileged): route decision from geometry at the decision state
             (fixture route if the box is within FIX_NEAR of the step, edge route if within EDGE_NEAR of the table edge, else direct table pivot);
             preparation candidates (seat / to_edge) of the decided route are scored by predicted progress to the registered pre-pivot condition
             (fixture gap < 1 cm; overhang > 0) while that condition is unmet; every candidate is scored by the predicted rotation error (deg) [+ 2 x
             COM-xy error (cm) for full-pose goals] at the 40-tick window end + 180 x p(lost); after the face change the same cost refines the pose.
  proposals  the goal-agnostic Phase 5 library (Collector5.one, K draws) PLUS route-chain proposals: tpivot candidates (both pivot senses),
             seat / to_edge transports when the decided route needs preparation, hpivot / eflip5 when the pre-pivot condition holds.
  selectors  random | wm (Ens52 ensemble of --ens with the chunks52 descriptor computed from the candidate: route / stage / axis class / moment
             arm / source gap / overhang) | sim (privileged: every candidate simulated from the archived decision state, best realised window
             cost at the settled primitive END executed — diagnostic upper bound, not deployable; the learned selectors see only the 40-tick window). --rank-all stores the simulated cost of every candidate for online regret.
  limits     adaptive, frozen before confirmation: orientation-only goals 6 decisions / 900 ticks; full-pose goals or a decided fixture / edge route
             with preparation 10 decisions / 1,500 ticks. Success = not lost, final rotation error <= 15° (and COM-xy error <= 3 cm for full-pose
             goals) after 30 hold ticks; face-change success = the final stable support face differs from the start face.
  P39_CTX=p52 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v52/mpc52.py \\
    --arm sim --roots 0-19 --rank-all --out results/phase_5_2/mpc/oracle20
  ... --arm wm --ens results/phase_5_2/wm/models/Ours52_w256 --tag WM-Ours52 --roots 100-123 --rank-all --out results/phase_5_2/mpc/dev24"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "scripts/v5")
import play52 as P52                                                                               # installs the Phase 5.2 layout into play5 (scene52.install)
import mpc5 as M
P5 = M.P5; P311 = M.P311; P38 = M.P38; P39 = M.P39
from play36gr import to_np, to_torch
from opportunistic_play.common import R_to_wxyz, geodesic_deg, wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX as PI, aggregate_pairs, label_modes
from opportunistic_play.envs.robot_controller import DT
from opportunistic_play.models import so3
from opportunistic_play.phase311.exec311 import make_prim, run_prim_full
from opportunistic_play.objects import ObjectModel
from opportunistic_play.phase312 import chunks312 as C312
from opportunistic_play.phase41.chunks41 import H41
from opportunistic_play.phase5 import chunks5 as C5, dit5 as M5
from opportunistic_play.phase51 import desc51 as D
from opportunistic_play.phase52 import chunks52 as C52, ens52 as E52
from opportunistic_play.phase38.prims38 import pivot_geometry

MPC52_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]
GOAL = dict(tilt_deg=90.0, yaw_deg=(20.0, 60.0), d_m=0.03, pivot_shift_m=0.12, min_step_m=0.0, min_edge_m=0.10, ws_margin_m=0.04)   # pivot_shift_m = median COM translation of stable face changes in the Ours52 development runs (11.7 / 12.1 cm); min_step_m 0: the tilted box legitimately rests on / against the 8 mm step (registered 21:40)
COST = dict(w_pos_per_cm=2.0, w_prep_per_cm=2.0, lost=180.0)
STAGE = dict(FIX_NEAR=0.03, EDGE_NEAR=0.03, fixture_gap_ok=0.01, edge_margin_ok=0.02)
STOP = dict(rot_deg=8.0, pos_cm=1.5); SUCCESS = dict(rot_deg=15.0, pos_cm=3.0); HOLD_TICKS = 30; CLAMP = 8.0
LIMITS = dict(orientation=dict(decisions=6, cap=900), prepared=dict(decisions=10, cap=1500))
ARMS = ("random", "wm", "sim")
ROUTE_FAMS = dict(table=("tpivot",), fixture=("seat", "hpivot"), edge=("to_edge", "eflip5")); PREP = dict(seat="fixture", to_edge="edge")


def atomic(obj, f):
    M.atomic(obj, f)


def long_axis_body(obj):
    ext = np.asarray(obj.hull.bounds[1] - obj.hull.bounds[0], float); return int(np.argmax(ext))


def draw_goal(rng, com0, R0, obj, bx, edge_y, full):
    """R_goal = Rot(world-horizontal direction of the long body axis, ±90°) · R0 [· Rz(yaw) for full-pose goals]; planar COM goal for full-pose goals."""
    ext = np.asarray(obj.hull.bounds[1] - obj.hull.bounds[0], float); k = int(np.argmax(ext)); ax = R0.apply(np.eye(3)[k]); ax[2] = 0.0; n = np.linalg.norm(ax)
    if n < 0.3:
        return None
    ax /= n; top = np.cross(ax, [0.0, 0.0, 1.0])                                                       # direction in which the box top moves for a +1 tilt about ax
    sign = (1.0 if top[0] > 0 else -1.0) if abs(top[0]) > 0.5 else (1.0 if top[1] > 0 else -1.0)        # tilt sense: top moves away from the robot base (+x), else toward +y (away from the table edge)
    Rg = R.from_rotvec(np.radians(GOAL["tilt_deg"]) * sign * ax) * R0; tdir = sign * top / max(np.linalg.norm(top), 1e-9)
    xy_piv = np.asarray(com0[:2], float) + GOAL["pivot_shift_m"] * tdir[:2]                       # planar reference: COM after a typical pivot (development-data median shift along the tilt direction)
    g = dict(kind="full" if full else "orientation", tilt_sign=sign, axis_world=ax.round(5).tolist(), tilt_dir=tdir.round(5).tolist(), yaw_deg=0.0, xy=xy_piv, xy_pivot=xy_piv.round(5).tolist(), Rg=Rg)
    if full:
        from opportunistic_play.envs.robot_controller import WORKSPACE
        yaw = float(rng.choice([-1.0, 1.0]) * rng.uniform(*GOAL["yaw_deg"])); Rg = R.from_euler("z", yaw, degrees=True) * Rg; b = bx[0]; c = np.asarray(b["center"], float); h = np.asarray(b["half"], float)
        for _ in range(200):
            ang = float(rng.uniform(0, 2 * np.pi)); xy = xy_piv + GOAL["d_m"] * np.array([np.cos(ang), np.sin(ang)]); yw = float(b.get("yaw", 0.0)); rel = np.array([[np.cos(yw), np.sin(yw)], [-np.sin(yw), np.cos(yw)]]) @ (xy - c[:2]); d_step = np.linalg.norm(np.maximum(np.abs(rel) - h[:2], 0.0))   # yaw-aware footprint distance
            ok = d_step >= GOAL["min_step_m"] and (xy[1] - edge_y) >= GOAL["min_edge_m"] and WORKSPACE["x"][0] + GOAL["ws_margin_m"] <= xy[0] <= WORKSPACE["x"][1] - GOAL["ws_margin_m"] and WORKSPACE["y"][0] + GOAL["ws_margin_m"] <= xy[1] <= WORKSPACE["y"][1] - GOAL["ws_margin_m"]
            if ok:
                g.update(yaw_deg=yaw, xy=xy, Rg=Rg, dir_deg=float(np.degrees(ang))); return g
        return None
    return g


def cost_np(com, Rm, goal, lost=0.0):
    rot = float(geodesic_deg(R.from_matrix(np.asarray(Rm)), goal["Rg"])); pos = 100.0 * float(np.linalg.norm(np.asarray(com)[:2] - goal["xy"])) if goal["kind"] == "full" else 0.0
    return dict(J=rot + COST["w_pos_per_cm"] * pos + COST["lost"] * float(lost), rot=rot, pos_cm=pos)


def face_of(Rm):
    v = -np.asarray(Rm)[2, :]; k = int(np.argmax(np.abs(v))); return f"{'+' if v[k] >= 0 else '-'}c{k}"


def route_decision(d):
    """Shared geometry rule at a decision state (desc51 descriptor d): fixture if within FIX_NEAR of the step, edge if within EDGE_NEAR of the table edge, else table."""
    if d.get("step_gap") is not None and d["step_gap"] < STAGE["FIX_NEAR"]:
        return "fixture"
    if (d.get("overhang") or 0.0) > 0.0 or (d.get("edge_margin") is not None and d["edge_margin"] < STAGE["EDGE_NEAR"]):
        return "edge"
    return "table"


def pre_pivot_ok(route, d):
    if route == "table":
        return True
    if route == "fixture":
        return d.get("step_gap") is not None and d["step_gap"] < STAGE["fixture_gap_ok"]
    return (d.get("overhang") or 0.0) > 0.0 or (d.get("edge_margin") is not None and d["edge_margin"] < STAGE["edge_margin_ok"])


def prep_progress_cm(fam, d, com_now, com_end, bx, edge_y):
    """Predicted remaining distance (cm) to the pre-pivot condition after a preparation candidate: fixture gap along the step normal, or the edge margin."""
    dc = np.asarray(com_end[:2], float) - np.asarray(com_now[:2], float)
    if fam == "seat":
        c = np.asarray(bx[0]["center"][:2], float); n = c - np.asarray(com_now[:2], float); n = n / max(np.linalg.norm(n), 1e-9); gap = d.get("step_gap") if d.get("step_gap") is not None else 0.1; return 100.0 * max(gap - float(dc @ n), 0.0)
    if fam == "to_edge":
        margin = d.get("edge_margin") if d.get("edge_margin") is not None else float(com_now[1] - edge_y); return 100.0 * max(margin - float(-dc[1]) - STAGE["edge_margin_ok"], 0.0)
    return 0.0


def stage_cost(cands, com_now, com_end, R_end, p_lost, goal, d, route, bx, edge_y):
    """Shared route-stage objective: rotation error [+ position error for full-pose goals] + preparation progress for the decided route's preparation candidates while the pre-pivot condition is unmet + loss penalty. Returns J (K,), parts."""
    K = len(cands); J = np.zeros(K); rot = np.zeros(K); pos = np.zeros(K); prep = np.zeros(K); need_prep = not pre_pivot_ok(route, d)
    for i, u in enumerate(cands):
        c = cost_np(com_end[i], R_end[i], goal); rot[i] = c["rot"]; pos[i] = c["pos_cm"]; fam = u["family"]
        if need_prep and PREP.get(fam) == route:
            prep[i] = prep_progress_cm(fam, d, com_now, com_end[i], bx, edge_y); J[i] = c["rot"] + COST["w_pos_per_cm"] * c["pos_cm"] + COST["w_prep_per_cm"] * prep[i] - COST["w_prep_per_cm"] * prep_progress_cm(fam, d, com_now, com_now, bx, edge_y)   # progress relative to standing still
        else:
            J[i] = c["J"]
        J[i] += COST["lost"] * float(p_lost[i])
    return J, dict(rot=rot, pos=pos, prep=prep)


def moment_arm(obj, m, u, bx):
    if u.get("family") not in ("tpivot", "hpivot") or "d" not in u:
        return None
    try:
        Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); dv = Rc.apply(np.asarray(u["d"], float)); dv = np.array([dv[0], dv[1], 0.0]); q_w, u_w, _ = pivot_geometry(obj, Rc, p, dv / max(np.linalg.norm(dv), 1e-9), bx if u["family"] == "hpivot" else None); s_w = Rc.apply(np.asarray(u["s"], float)) + p; return float(np.linalg.norm(np.cross(s_w - q_w, u_w)))
    except Exception:
        return None


class Predictor52:
    """Ens52 behind one call: candidates at one decision state -> predicted end COM / rotation / p_lost per member (mean used for the cost)."""

    def __init__(self, path, dev="cpu", ckpt="best.pt"):
        self.path = str(path); self.dev = dev; self.model = E52.load(path, dev, name=ckpt); self.lat = []; self.ckpt = ckpt

    @torch.no_grad()
    def __call__(self, st, A, hraw, edge_y, desc):
        t_ = time.time(); K = st["com"].shape[0]; dev = self.dev; tok = C5.build_tokens5(st, A, np.full(K, H41), hraw, np.full(K, edge_y, float), dev); tok = M5.prepare5(tok, dev); tok["desc"] = torch.as_tensor(np.asarray(desc, np.float32), device=dev)
        for k in ("ctx", "hist", "appr", "act"):
            tok[k] = tok[k].clamp(-CLAMP, CLAMP)
        S = self.model(tok); N = S.shape[0]; com = []; Rm = []
        for i in range(N):
            c_, R_ = C5.decode_future(S[i], tok["meta"]); com.append(c_[:, -1]); Rm.append(R_[:, -1])
        com = torch.stack(com); Rm = torch.stack(Rm); lost = (S[:, :, -1, C312.FUT["lost"][0]] > 0).float(); self.lat.append(time.time() - t_)
        return dict(com=com.mean(0).cpu().numpy(), R=so3.mean_rotation(Rm, 0).cpu().numpy(), p_lost=lost.mean(0).cpu().numpy(), spread=torch.rad2deg(so3.geodesic(Rm, so3.mean_rotation(Rm, 0)[None].expand_as(Rm))).mean(0).cpu().numpy())


class PredictorDiT:
    """Phase 5 x0-DiT (phase5/dit5) behind the Predictor52 interface: N sampled futures -> sample-mean end COM / chordal-mean rotation, p_lost, spread. The route descriptor is not an input of the DiT."""

    def __init__(self, path, dev="cpu", n_samp=8, steps=10, seed=0):
        self.path = str(path); self.dev = dev; self.model = M5.load(path, dev); self.n_samp = n_samp; self.steps = steps; self.gen = torch.Generator(device=dev); self.gen.manual_seed(seed); self.lat = []; self.ckpt = "dit.pt"

    @torch.no_grad()
    def __call__(self, st, A, hraw, edge_y, desc):
        t_ = time.time(); K = st["com"].shape[0]; dev = self.dev; tok = C5.build_tokens5(st, A, np.full(K, H41), hraw, np.full(K, edge_y, float), dev); tok = M5.prepare5(tok, dev)
        for k in ("ctx", "hist", "appr", "act"):
            tok[k] = tok[k].clamp(-CLAMP, CLAMP)
        S = M5.sample5(self.model, tok, M5.make_flags5(K, tok["hist_ok"], dev), n=self.n_samp, steps=self.steps, gen=self.gen); N = S.shape[0]; com = []; Rm = []
        for i in range(N):
            c_, R_ = C5.decode_future(S[i], tok["meta"]); com.append(c_[:, -1]); Rm.append(R_[:, -1])
        com = torch.stack(com); Rm = torch.stack(Rm); lost = (S[:, :, -1, C312.FUT["lost"][0]] > 0).float(); self.lat.append(time.time() - t_)
        return dict(com=com.mean(0).cpu().numpy(), R=so3.mean_rotation(Rm, 0).cpu().numpy(), p_lost=lost.mean(0).cpu().numpy(), spread=torch.rad2deg(so3.geodesic(Rm, so3.mean_rotation(Rm, 0)[None].expand_as(Rm))).mean(0).cpu().numpy())


def desc_now(m, prev_agg, obj, bx, edge_y, perm):
    agg = aggregate_pairs(m); modes, _ = label_modes(prev_agg, agg, m["w"], DT); return D.phi(m, agg, modes, obj, bx, edge_y, perm), agg


def run_root(a, C, models, r, out_dir):
    f = out_dir / f"root_{r:03d}.json"
    if f.exists():
        return json.loads(f.read_text())
    t_root = time.time(); sc = C.scene5(r); rng = np.random.default_rng(sc["seed"] + 311); g_rng = np.random.default_rng(sc["seed"] + 529); sel_rng = np.random.default_rng(sc["seed"] + 5290 + ARMS.index(a.arm))
    P39._cur["phys"] = C.phys5; fx = [dict(name=f"fx{k}", center=f_["center"], half=f_["half"], yaw=f_.get("yaw", 0.0), mu=f_.get("mu", 0.6)) for k, f_ in enumerate(sc["fixtures"])]; bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]
    fx8 = np.zeros(8, np.float32); fx8[0] = 1.0; fx8[1:4] = bx[0]["center"]; fx8[4:7] = bx[0]["half"]; fx8[7] = float(bx[0]["yaw"]); edge_y = float(P311.EDGE_Y)
    env = P38.make_rigid_env(C.a.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx); u = env.unwrapped; env.reset(seed=int(sc["seed"]))
    LOG = {k: [] for k in ("qpos", "cube_p", "cube_q", "tool_p", "tool_q", "tcp_p", "tcp_q", "tokens", "agg_J", "phase", "decision", "family")}
    def log_arrays(tr, d_, fam_, skip0):
        n_ = len(tr["cube_q"]); sl = slice(1 if skip0 else 0, n_)
        for k in ("qpos", "cube_p", "cube_q", "tool_p", "tool_q", "tcp_p", "tcp_q", "tokens", "agg_J", "phase"):
            LOG[k] += list(tr[k][sl])
        LOG["decision"] += [d_] * (n_ - sl.start); LOG["family"] += [fam_] * (n_ - sl.start)
    def log_measure(m_, d_, fam_, ph_):
        from opportunistic_play.contacts.extract import contact_tokens
        agg_ = aggregate_pairs(m_); modes_, _ = label_modes(None, agg_, m_["w"], DT)
        for k, v_ in (("qpos", m_["qpos"]), ("cube_p", m_["p"]), ("cube_q", m_["q"]), ("tool_p", m_["tool_p"]), ("tool_q", m_["tool_q"]), ("tcp_p", m_["tcp_p"]), ("tcp_q", m_["tcp_q"])):
            LOG[k].append(np.asarray(v_, np.float32))
        LOG["tokens"].append(np.asarray(contact_tokens(agg_, modes_), np.float32)); LOG["agg_J"].append(np.asarray(agg_["J"], np.float32)); LOG["phase"].append(ph_); LOG["decision"].append(d_); LOG["family"].append(fam_)
    res = dict(root=r, arm=a.arm, tag=a.tag, seed=int(sc["seed"]), scene=sc, k=a.k, decisions=[], ticks=0, status="RUNNING", mpc52=MPC52_SHA, mpc5=M.MPC5_SHA, play5=P5.PLAY5_SHA, exec311=P311.EXEC311_SHA, layout=P52.LAYOUT["sha"], commit=M.commit(), models={k: dict(path=v.path, ckpt=v.ckpt) for k, v in models.items() if hasattr(v, "path")}, cost=COST, stage=STAGE, stop=STOP, success_rule=SUCCESS, hold_ticks=HOLD_TICKS, goal_rule=GOAL, limits=LIMITS)
    npz = {}
    try:
        RG = P5.RootGen5(env, u, u.obj, C.entry, bx, C.T_GT, rng, pose_i=C.sysd["start_pose_index"]); rec_root = None
        for _ in range(8):
            rec_root, snap = RG.sample("ordinary", C.a.tool)
            if snap is not None:
                break
            rec_root = None
        if rec_root is None:
            res.update(status="NO_ROOT"); atomic(res, f); return res
        m = u.measure(); obj = u.obj; geom = P311.PhysicalToolGeometry(C.a.tool, u.tool_info, m["T_GT"], working=(0.0, 0.3)); com_b = np.asarray(models["F"].O["com"][models["oid"]], np.float32); perm = D.canon_perm(obj.hull)[0]
        R0 = wxyz_to_R(m["q"]); com0 = np.asarray(m["p"], float) + R0.as_matrix() @ com_b; full = (r % 2 == 1) if a.goals == "mixed" else (a.goals == "full"); goal = draw_goal(g_rng, com0, R0, obj, bx, edge_y, full)
        if goal is None:
            res.update(status="NO_GOAL"); atomic(res, f); return res
        face0 = face_of(R0.as_matrix()); res["start"] = dict(p=np.asarray(m["p"], float).round(5).tolist(), q=np.asarray(m["q"], float).round(5).tolist(), com=com0.round(5).tolist(), face=face0, root=rec_root)
        res["goal"] = dict(kind=goal["kind"], tilt_sign=goal["tilt_sign"], axis_world=goal["axis_world"], tilt_dir=goal.get("tilt_dir"), xy_pivot=goal.get("xy_pivot"), yaw_deg=goal["yaw_deg"], xy=np.asarray(goal["xy"], float).round(5).tolist(), q_wxyz=np.asarray(R_to_wxyz(goal["Rg"]), float).round(6).tolist(), face=face_of(goal["Rg"].as_matrix()))
        H = M.Hist(com_b); H.push_measure(m); c0 = cost_np(com0, R0.as_matrix(), goal); res["J0"] = c0; ticks = 0; d = 0; lost = False; early = False; cur = c0; prev_agg = None; lim = LIMITS["prepared"] if goal["kind"] == "full" else LIMITS["orientation"]; res["limit"] = dict(lim)
        while d < lim["decisions"] and ticks < lim["cap"] and not lost:
            m = u.measure(); agg = aggregate_pairs(m); C._in_c = bool(agg["active"][PI["robot"]]); C._u_env = u; Rm = wxyz_to_R(m["q"]).as_matrix(); com = np.asarray(m["p"], float) + Rm @ com_b; cur = cost_np(com, Rm, goal); dnow, prev_agg = desc_now(m, prev_agg, obj, bx, edge_y, perm); route = route_decision(dnow); need_prep = not pre_pivot_ok(route, dnow)
            if route != "table" and need_prep and lim is LIMITS["orientation"]:
                lim = LIMITS["prepared"]; res["limit"] = dict(lim, raised_at_decision=d)
            if cur["rot"] <= STOP["rot_deg"] and (goal["kind"] != "full" or cur["pos_cm"] <= STOP["pos_cm"]):
                early = True; break
            # ---- candidate pool: library draws + route-chain proposals
            w = C.fam_weights(m, obj, bx, None); fams = [x for x in w if w[x] > 0]; pr = np.array([w[x] for x in fams]); pr /= pr.sum(); cands = []; tries = 0
            while len(cands) < a.k and tries < 6 * a.k:
                tries += 1; fam = str(rng.choice(fams, p=pr)); us = C.one(fam, m, geom, obj, bx, rng)
                if us:
                    cands.append(dict(us[0], route=None, stage=None, src="lib"))
            route_props = []
            for fam, n_ in (("tpivot", 3),) + (((ROUTE_FAMS[route][0], 2),) if (route != "table" and need_prep) else ()) + (((ROUTE_FAMS[route][1], 2),) if (route != "table" and not need_prep) else ()):
                got = 0; t2 = 0
                while got < n_ and t2 < 8 * n_:
                    t2 += 1; us = C.one(fam, m, geom, obj, bx, rng)
                    if us:
                        rt = "table" if fam == "tpivot" else route; stg = 1 if fam in ("tpivot", "seat", "to_edge") else 2; route_props.append(dict(us[0], route=rt, stage=stg, src="route")); got += 1
            cands += route_props
            dec = dict(decision=d, tick=ticks, J_now=cur, in_contact=C._in_c, route=route, need_prep=bool(need_prep), face_now=face_of(Rm), d_now=dict(step_gap=dnow.get("step_gap"), overhang=dnow.get("overhang"), edge_margin=dnow.get("edge_margin"), stable=bool(dnow.get("stable")), support=dnow.get("support_red")), cands=[], wall=None); t_dec = time.time(); prepared = []
            for i, uu in enumerate(cands):
                pr_ = make_prim({k: v for k, v in uu.items() if k not in ("route", "stage", "src")}, geom, obj, bx, u); ok, why = pr_.prepare(m); ma = moment_arm(obj, m, uu, bx); axc = P52.axis_class(uu, dnow)
                c = dict(i=i, family=uu["family"], tag=uu.get("tag", uu["family"]), src=uu["src"], route=uu["route"], stage=uu["stage"], ok=bool(ok), why=why, axis_class=axc, moment_arm_m=ma, u={k: (np.asarray(v, float).round(5).tolist() if isinstance(v, (list, tuple, np.ndarray)) else v) for k, v in uu.items()})
                if ok and getattr(pr_, "pre_p", None) is None:
                    ok = False; c.update(ok=False, why="no_nominal_contract")                      # the edge-flip executor has no pre-contact pose: excluded from every selector's pool (reported as a limitation)
                if ok:
                    A, n_live, ph = M.nominal_commands(pr_, m); c.update(nominal_ticks=int(n_live), pre_p=np.asarray(pr_.pre_p, float).round(5).tolist()); prepared.append((i, uu, A, np.asarray(pr_.pre_p, np.float32), pr_.Rt.as_matrix().astype(np.float32), C52.descriptor_from_proposal(uu, dnow, uu["route"], uu["stage"], ma, axc)))
                dec["cands"].append(c)
            valid = [x[0] for x in prepared]
            if not valid:
                dec["selected"] = None; dec["why"] = "no_valid_candidate"; res["decisions"].append(dec); d += 1; continue
            K = len(prepared); hraw = H.raw(K, "cpu"); A_nom = torch.as_tensor(np.stack([x[2] for x in prepared])); st = M.state_tensors(m, com_b, fx8, K, [x[3] for x in prepared], [x[4] for x in prepared], "cpu"); desc = np.stack([x[5] for x in prepared]); vc = [cands[i] for i in valid]; pred = {}
            if "wm" in models:
                P = models["wm"](st, A_nom, hraw, edge_y, desc); J, parts = stage_cost(vc, com, P["com"], P["R"], P["p_lost"], goal, dnow, route, bx, edge_y); pred["wm"] = J
                for j, i in enumerate(valid):
                    dec["cands"][i]["wm"] = dict(J=float(J[j]), rot=float(parts["rot"][j]), pos=float(parts["pos"][j]), prep=float(parts["prep"][j]), p_lost=float(P["p_lost"][j]), spread=float(P["spread"][j]), face=face_of(P["R"][j]))
            sim = None
            if a.arm == "sim" or a.rank_all:
                saved = to_np(u.get_state_dict()); sim = {}; com_e = np.zeros((K, 3)); R_e = np.zeros((K, 3, 3)); lost_e = np.zeros(K)
                for j, i in enumerate(valid):
                    uu = {k: v for k, v in prepared[j][1].items() if k not in ("route", "stage", "src")}; rec, tr, _ = run_prim_full(env, u, geom, obj, bx, uu, saved=to_torch(saved, u.get_state_dict()), log=True)
                    if rec["endpoint"] == "entry_fail" or tr is None:
                        sim[i] = dict(J_win=None, endpoint=rec["endpoint"], why=rec.get("reason")); com_e[j] = com; R_e[j] = Rm; lost_e[j] = 1.0; continue
                    o = M.window_outcome(tr, rec, com_b, goal); q = tr["cube_q"]; Rk = R.from_quat(q[:, [1, 2, 3, 0]]).as_matrix(); ck = tr["cube_p"] + Rk @ com_b; com_e[j] = ck[-1]; R_e[j] = Rk[-1]; lost_e[j] = float(o["lost"]); o["face_end"] = face_of(Rk[-1]); o["face_win"] = face_of(Rk[o["te"]]); sim[i] = o; dec["cands"][i]["sim"] = o
                u.set_state_dict(to_torch(saved, u.get_state_dict())); u.agent.controller.reset()
                Js, parts = stage_cost(vc, com, com_e, R_e, lost_e, goal, dnow, route, bx, edge_y)
                for j, i in enumerate(valid):
                    if sim[i].get("J_win") is not None:
                        sim[i]["J_stage"] = float(Js[j]); dec["cands"][i]["sim"]["J_stage"] = float(Js[j])
                Jw = np.array([sim[i]["J_stage"] if sim[i].get("J_win") is not None else np.inf for i in valid]); dec["sim_best"] = dict(i=int(valid[int(np.argmin(Jw))]), J_stage=float(Jw.min()), useful=bool(Jw.min() < cur["J"] - 5.0)) if np.isfinite(Jw).any() else None; npz[f"d{d}/A_nom"] = A_nom.numpy(); npz[f"d{d}/valid"] = np.array(valid)
            choice = dict(random=int(sel_rng.choice(valid)))
            if "wm" in pred:
                choice["wm"] = int(valid[int(np.argmin(pred["wm"]))])
            if sim is not None and dec.get("sim_best") is not None:
                choice["sim"] = dec["sim_best"]["i"]
            sel = choice.get(a.arm, choice["random"]); dec["choice"] = choice; dec["selected"] = int(sel)
            if sim is not None:
                Jw = {i: sim[i]["J_stage"] for i in valid if sim[i].get("J_win") is not None}
                if Jw:
                    best = min(Jw.values()); dec["regret"] = {k: (float(Jw[v] - best) if v in Jw else None) for k, v in choice.items()}
            uu = {k: v for k, v in cands[sel].items() if k not in ("route", "stage", "src")}; rec, tr, end = run_prim_full(env, u, geom, obj, bx, uu, saved=None, log=True); dec["selected_family"] = uu["family"]; dec["selected_route"] = cands[sel]["route"]; dec["selected_src"] = cands[sel]["src"]
            if rec["endpoint"] == "entry_fail" or tr is None:
                dec["exec"] = dict(endpoint=rec["endpoint"], why=rec.get("reason"), ticks=0); res["decisions"].append(dec); d += 1; continue
            o = M.window_outcome(tr, rec, com_b, goal); dec["exec"] = o; H.push_arrays(tr); ticks += int(rec["charged"]); res["ticks"] = ticks; lost = bool(o["lost"]) or end is None
            if a.log:
                log_arrays(tr, d, uu["family"], skip0=len(LOG["phase"]) > 0)
            m2 = u.measure(); Rm2 = wxyz_to_R(m2["q"]).as_matrix(); com2 = np.asarray(m2["p"], float) + Rm2 @ com_b; dec["J_after"] = cost_np(com2, Rm2, goal); dec["face_after"] = face_of(Rm2)
            if abs(com2[2] - com0[2]) > 0.12 or np.linalg.norm(com2[:2]) > 0.6:
                lost = True; dec["J_after"]["off_table"] = True
            dec["wall"] = round(time.time() - t_dec, 1); res["decisions"].append(dec); d += 1
            print(f"[mpc52 {a.tag}] root {r} dec {d} route {route}{'/prep' if need_prep else ''} sel {sel} ({uu['family']}, {cands[sel]['src']}) J {cur['J']:.1f} -> {dec['J_after']['J']:.1f} (rot {dec['J_after']['rot']:.1f} pos {dec['J_after']['pos_cm']:.1f} face {dec['face_after']}) ticks {ticks} regret {dec.get('regret', {}).get(a.arm)} wall {dec['wall']}s", flush=True)
        hold = 0
        if not lost:
            for _ in range(HOLD_TICKS):
                env.step(torch.zeros(1, 7)); hold += 1
                if a.log:
                    log_measure(u.measure(), d, "hold", "HOLD")
            m3 = u.measure(); H.push_measure(m3); Rm3 = wxyz_to_R(m3["q"]).as_matrix(); com3 = np.asarray(m3["p"], float) + Rm3 @ com_b; fin = cost_np(com3, Rm3, goal); fin["face"] = face_of(Rm3); dn, _ = desc_now(m3, None, obj, bx, edge_y, perm); fin["stable"] = bool(dn.get("stable")); fin["support_red"] = dn.get("support_red")
            if abs(com3[2] - com0[2]) > 0.12:
                lost = True
        if lost:
            fin = dict(J=COST["lost"], rot=None, pos_cm=None, face=None, stable=False)
        succ = bool(not lost and fin["rot"] <= SUCCESS["rot_deg"] and (goal["kind"] != "full" or fin["pos_cm"] <= SUCCESS["pos_cm"]))
        res.update(final=fin, lost=bool(lost), early_stop=bool(early), n_decisions=d, hold_ticks=hold, success=succ, face_change=bool(not lost and fin.get("face") is not None and fin["face"] != face0 and fin.get("stable", True)), goal_face_reached=bool(not lost and fin.get("face") == res["goal"]["face"]), routes_selected=[x.get("selected_route") for x in res["decisions"] if x.get("selected") is not None], status="DONE", wall=round(time.time() - t_root, 1))
        res["latency_s"] = {k: dict(n=len(v.lat), mean=float(np.mean(v.lat)) if v.lat else None, max=float(np.max(v.lat)) if v.lat else None) for k, v in models.items() if hasattr(v, "lat")}
        for v in models.values():
            if hasattr(v, "lat"):
                v.lat = []
    finally:
        env.close()
    if npz:
        np.savez_compressed(out_dir / f"root_{r:03d}.npz.tmp.npz", **npz); os.replace(out_dir / f"root_{r:03d}.npz.tmp.npz", out_dir / f"root_{r:03d}.npz")
    if a.log and LOG["phase"]:
        arr = {k: (np.asarray(v_, np.float32) if k not in ("phase", "family", "decision") else np.asarray(v_)) for k, v_ in LOG.items()}
        np.savez_compressed(out_dir / f"root_{r:03d}_log.tmp.npz", **arr); os.replace(out_dir / f"root_{r:03d}_log.tmp.npz", out_dir / f"root_{r:03d}_log.npz"); res["log"] = f"root_{r:03d}_log.npz"; res["log_ticks"] = int(len(LOG["phase"]))
    atomic(res, f); print(f"[mpc52 {a.tag}] root {r} {res['status']} success {res.get('success')} face_change {res.get('face_change')} lost {res.get('lost')} final {res.get('final')} decisions {res.get('n_decisions')} ticks {res.get('ticks')} wall {res.get('wall')}s", flush=True); return res


def table(out_root, tags):
    """Per controller: success, face-change success, goal-face reached, lost, final errors, decisions / ticks, routes selected, latency; per goal kind; paired contrasts vs the privileged selector and vs WM-U52 over common roots (bootstrap CI of the paired success difference, exact McNemar / sign test); online regret per selector over all decision states with simulated pools."""
    from scipy.stats import binomtest
    rows = {}; L = []; dec_states = []
    for tag in tags:
        files = sorted((out_root / tag).glob("root_*.json")); T = [json.loads(f.read_text()) for f in files]; T = [t for t in T if t.get("status") == "DONE"]
        if not T:
            continue
        n = len(T); by_kind = {}
        for kind in ("orientation", "full"):
            Tk = [t for t in T if t["goal"]["kind"] == kind]
            if Tk:
                by_kind[kind] = dict(n=len(Tk), success=sum(bool(t["success"]) for t in Tk), face=sum(bool(t.get("face_change")) for t in Tk), lost=sum(bool(t["lost"]) for t in Tk))
        rot = [t["final"]["rot"] for t in T if t["final"]["rot"] is not None]; pos = [t["final"]["pos_cm"] for t in T if t["final"]["pos_cm"] is not None and t["goal"]["kind"] == "full"]; lat = [x for x in (t.get("latency_s", {}).get("wm", {}).get("mean") for t in T) if x]
        routes = {}
        for t in T:
            for rr in t.get("routes_selected", []):
                routes[str(rr)] = routes.get(str(rr), 0) + 1
        rows[tag] = dict(n=n, success=sum(bool(t["success"]) for t in T), rot_success=sum(bool(not t["lost"] and t["final"]["rot"] is not None and t["final"]["rot"] <= SUCCESS["rot_deg"]) for t in T), face=sum(bool(t.get("face_change")) for t in T), goal_face=sum(bool(t.get("goal_face_reached")) for t in T), lost=sum(bool(t["lost"]) for t in T), rot=float(np.mean(rot)) if rot else None, pos=float(np.mean(pos)) if pos else None, dec=float(np.mean([t["n_decisions"] for t in T])), ticks=float(np.mean([t["ticks"] for t in T])), dec_succ=float(np.mean([t["n_decisions"] for t in T if t["success"]])) if any(t["success"] for t in T) else None, lat=float(np.mean(lat)) if lat else None, by_kind=by_kind, routes=routes, by_root={t["root"]: t for t in T})
        for t in T:
            for dc in t["decisions"]:
                if dc.get("regret"):
                    dec_states.append(dict(tag=tag, root=t["root"], d=dc["decision"], regret=dc["regret"], useful=(dc.get("sim_best") or {}).get("useful")))
    fm = lambda x, d=1: "–" if x is None else f"{x:.{d}f}"
    L.append("| controller | roots | success | rotation-only success (rot ≤ 15°) | face-change success | goal face reached | lost | orientation-only: success / face | full-pose: success / face | final rot (°) | final pos (cm, full-pose) | decisions (to success) | ticks | routes selected | latency (s) |"); L.append("|---|---:|---|---|---|---|---:|---|---|---:|---:|---|---:|---|---:|")
    for tag, r in rows.items():
        bk = r["by_kind"]; o = bk.get("orientation", {}); fu = bk.get("full", {})
        L.append(f"| {tag} | {r['n']} | {r['success']} / {r['n']} ({100 * r['success'] / r['n']:.0f} %) | {r['rot_success']} / {r['n']} | {r['face']} / {r['n']} ({100 * r['face'] / r['n']:.0f} %) | {r['goal_face']} | {r['lost']} | {o.get('success', '–')} / {o.get('face', '–')} of {o.get('n', 0)} | {fu.get('success', '–')} / {fu.get('face', '–')} of {fu.get('n', 0)} | {fm(r['rot'])} | {fm(r['pos'])} | {r['dec']:.1f} ({fm(r['dec_succ'])}) | {r['ticks']:.0f} | {', '.join(f'{k} {v}' for k, v in sorted(r['routes'].items()))} | {fm(r['lat'], 2)} |")
    refs = [t for t in ("sim", "WM-U52", "random") if t in rows]
    for ref in refs:
        for tag in rows:
            if tag == ref:
                continue
            common = sorted(set(rows[tag]["by_root"]) & set(rows[ref]["by_root"]))
            if len(common) < 4:
                continue
            for key in ("success", "face_change"):
                a_ = np.array([int(bool(rows[tag]["by_root"][x].get(key))) for x in common]); b_ = np.array([int(bool(rows[ref]["by_root"][x].get(key))) for x in common]); dlt = a_ - b_; rng = np.random.default_rng(0); bs = [rng.choice(dlt, len(dlt)).mean() for _ in range(4000)]; wins = int((dlt > 0).sum()); losses = int((dlt < 0).sum()); p = binomtest(wins, wins + losses, 0.5).pvalue if wins + losses else 1.0
                L.append(f"\nPaired {key} {tag} − {ref} over {len(common)} common roots: {100 * dlt.mean():+.1f} pp [95 % bootstrap {100 * np.percentile(bs, 2.5):+.1f}, {100 * np.percentile(bs, 97.5):+.1f}] ({wins} wins / {losses} losses / {len(common) - wins - losses} ties; exact sign test p = {p:.3f}).")
    if dec_states:
        keys = sorted({k for s_ in dec_states for k in s_["regret"]}); L.append(f"\nDecision states with simulated candidate pools: {len(dec_states)}; useful candidate (best simulated stage cost < current − 5): {sum(bool(s_['useful']) for s_ in dec_states)} / {len(dec_states)}."); L.append("\n| selector | mean online regret (stage-cost units ≈ deg) | median | regret < 1 | states |"); L.append("|---|---:|---:|---:|---:|")
        for k in keys:
            v = [s_["regret"][k] for s_ in dec_states if s_["regret"].get(k) is not None]
            if v:
                L.append(f"| {k} | {np.mean(v):.2f} | {np.median(v):.2f} | {np.mean(np.array(v) < 1.0):.2f} | {len(v)} |")
        for tag in sorted({s_["tag"] for s_ in dec_states}):
            v = [s_["regret"]["wm"] for s_ in dec_states if s_["tag"] == tag and s_["regret"].get("wm") is not None]
            if v:
                L.append(f"\n{tag}: online regret of its own selector {np.mean(v):.2f} (median {np.median(v):.2f}, n = {len(v)} decision states).")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--arm", default="wm", choices=ARMS); ap.add_argument("--tag", default=None); ap.add_argument("--roots", default="0-19"); ap.add_argument("--out", required=True); ap.add_argument("--seed", type=int, default=5290); ap.add_argument("--ens", default=None); ap.add_argument("--dit", default=None, help="Phase 5 DiT checkpoint dir (used as the wm selector instead of --ens)"); ap.add_argument("--ckpt", default="best.pt"); ap.add_argument("--k", type=int, default=8); ap.add_argument("--rank-all", action="store_true"); ap.add_argument("--log", action="store_true"); ap.add_argument("--goals", default="mixed", choices=["mixed", "orientation", "full"]); ap.add_argument("--table", nargs="*", default=None); a = ap.parse_args()
    out_root = Path(a.out); a.tag = a.tag or a.arm
    if a.table is not None:
        t = table(out_root, a.table or [p.name for p in sorted(out_root.iterdir()) if p.is_dir()]); (out_root / "table.md").write_text(t); print(t); return
    split = json.loads(P38.P31.split_file().read_text()); sysd = P5.ASSETS["systems"]["B"]; grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]
    ns = argparse.Namespace(asset=sysd["asset"], tool=P5.ASSETS["tool"], seed=a.seed, pool=30, k=a.k, decisions=10, settle=14, scene_limit=900, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = P5.Collector5(ns, split, grasp, "B"); models = {}; F = C312.feature_builder(); oid = F.add_object(C.spec.get("name"), ObjectModel.from_spec(C.spec)); F._stack(); models["F"] = F; models["oid"] = oid
    if a.ens:
        models["wm"] = Predictor52(a.ens, "cpu", a.ckpt)
    if a.dit:
        models["wm"] = PredictorDiT(a.dit, "cpu", seed=a.seed)
    assert a.arm != "wm" or "wm" in models, "arm wm needs --ens"
    out_dir = out_root / a.tag; out_dir.mkdir(parents=True, exist_ok=True); atomic(dict(args=vars(a), mpc52=MPC52_SHA, mpc5=M.MPC5_SHA, layout=P52.LAYOUT, commit=M.commit(), goal=GOAL, cost=COST, stage=STAGE, stop=STOP, success=SUCCESS, hold=HOLD_TICKS, limits=LIMITS, system=sysd, com_b=np.asarray(F.O["com"][oid], float).round(6).tolist()), out_dir / "manifest.json")
    for r in M.parse_roots(a.roots):
        run_root(a, C, models, r, out_dir)
    print("done", flush=True)


if __name__ == "__main__":
    from opportunistic_play.envs.cube_scene import object_collision_mode
    assert object_collision_mode() == "decomp", "Phase 5.2 MPC uses decomposed object collision"
    main()
