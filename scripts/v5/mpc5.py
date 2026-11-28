"""Phase 5 fixed-system MPC screen (PLAN_5 §4.3-4.4, §6.3; subphases 5.29-5.31) on ONE track (B: wood block, H: plant container).
Common pipeline for every arm: the Phase 5 fixed system and roots of scripts/v5/play5.py (fixed tool / grasp / step / physics, registered
start pose with planar + yaw jitter; a fresh --seed gives fresh starts of the same family) -> a planar goal per root (COM displacement 6 cm in a
random free direction + yaw of +-[30, 75] deg about the world vertical, frozen by the root seed) -> at every decision the SAME goal-agnostic
proposal pool (K library draws of the Phase 5 families through Collector5.one at the current state, entry check at the current TCP pose)
-> a selector picks one candidate -> the Phase 3.11 executor runs it from the current state (NAV, acquire, core, release, settle, shared
safety guards) -> repeat until the measured cost is below the stop threshold, the decision budget or the tick cap is reached, or the object is
lost -> 30 zero-action hold ticks -> sustained success is measured.
Selectors (arms):  random | ens5 | dit5 | sim.  The learned arms score every candidate with the SAME frozen goal cost applied to each predicted
trajectory sample (DiT: N samples, ensemble: members) before averaging (expected cost; PLAN_5 §4.4), under the DEPLOYABLE input contract:
context = measured object state and contact history at the decision tick, TCP at the candidate's pre-contact pose, action tokens = the
candidate's NOMINAL commands (the executor dry-run from the pre-contact pose against a kinematic TCP with the object frozen and a synthetic
contact flag once the tool face reaches the planned contact point; no simulator future).  `sim` is the privileged diagnostic: every candidate
is simulated from the archived decision state and the best realised window-end cost is executed (not a deployable baseline).
With --rank-all (always on for `sim`) every candidate of every decision is simulated from the archived state, giving per decision: the
simulator cost of each candidate (5.29: is there a useful candidate?), the regret of every selector at the same state, and the models'
rankings under BOTH input contracts (nominal commands = online; the sibling's recorded commands with its recorded pre-contact TCP pose =
offline, privileged) for 5.30.  Outputs one JSON per root (atomic; resume = skip existing) and a per-root NPZ with the nominal / recorded
command windows.  --table aggregates an arm set.
  P39_CTX=mpc5 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 \
    python scripts/v5/mpc5.py --track B --arm dit5 --roots 0-15 --out results/phase_5/5.29/B --seed 5290 \
      --ens results/phase_5/5.21/B/ens_s0_6k --dit results/phase_5/5.21/B/dit_x0_s0_6k [--rank-all] [--k 8]"""
import argparse, hashlib, json, os, subprocess, sys, time
from collections import deque
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v5"); sys.path.insert(0, "scripts/v41"); sys.path.insert(0, "scripts/v311"); sys.path.insert(0, "scripts/v310"); sys.path.insert(0, "scripts/v39"); sys.path.insert(0, "scripts/v38"); sys.path.insert(0, "scripts/v36")
import play5 as P5
P41 = P5.P41; P311 = P5.P311; P38 = P5.P38; P39 = P5.P39
from play36gr import to_np, to_torch
from opportunistic_play.common import R_to_wxyz, geodesic_deg, wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX as PI, aggregate_pairs, contact_tokens, label_modes
from opportunistic_play.envs.robot_controller import DT, POS_STEP, REALIZE, ROT_SIGN, ROT_STEP
from opportunistic_play.models import so3
from opportunistic_play.phase311.exec311 import make_prim, run_prim_full
from opportunistic_play.objects import ObjectModel
from opportunistic_play.phase312 import chunks312 as C312
from opportunistic_play.phase41.chunks41 import H41, HIST_STEP, N41, N_HIST
from opportunistic_play.phase5 import chunks5 as C5, dit5 as M5, ens5 as E5

MPC5_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]
GOAL = dict(d_m=0.06, yaw_deg=(30.0, 75.0), min_step_m=0.05, min_edge_m=0.10, ws_margin_m=0.04)
COST = dict(w_pos_per_cm=2.0, lost=180.0)                                            # J = rot error (deg) + 2 x COM-xy error (cm) + 180 x lost
STOP = dict(rot_deg=6.0, pos_cm=1.5); SUCCESS = dict(rot_deg=10.0, pos_cm=2.5); HOLD_TICKS = 30; CLAMP = 8.0
ARMS = ("random", "ens5", "dit5", "sim")


def _default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.ndarray,)):
        return o.tolist()
    if isinstance(o, (np.bool_,)):
        return bool(o)
    raise TypeError(f"not serialisable: {type(o)}")


def atomic(obj, f):
    f = Path(f); f.parent.mkdir(parents=True, exist_ok=True); t = f.with_suffix(f.suffix + ".tmp"); t.write_text(json.dumps(obj, indent=1, default=_default)); os.replace(t, f)


def commit():
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        return None


def cost_np(com_xy, Rm, goal, lost=0.0):
    rot = float(geodesic_deg(R.from_matrix(np.asarray(Rm)), goal["Rg"])); pos = 100.0 * float(np.linalg.norm(np.asarray(com_xy)[:2] - goal["xy"])); return dict(J=rot + COST["w_pos_per_cm"] * pos + COST["lost"] * float(lost), rot=rot, pos_cm=pos)


def cost_t(com, Rm, Rg, xy_g, lost):
    """Torch: com (..., 3), Rm (..., 3, 3), lost (...) -> J (...), rot (deg), pos (cm)."""
    rot = torch.rad2deg(so3.geodesic(Rm, Rg.expand_as(Rm))); pos = 100.0 * (com[..., :2] - xy_g).norm(dim=-1); return rot + COST["w_pos_per_cm"] * pos + COST["lost"] * lost, rot, pos


def draw_goal(rng, com0, R0, bx, edge_y):
    """Planar goal: COM displaced GOAL.d_m in a random direction that keeps the goal >= min_step_m from the step footprint, >= min_edge_m from the
    table edge and inside the TCP workspace margin; yaw +-U(30, 75) deg about the world vertical (R_goal = Rz(yaw) R0)."""
    from opportunistic_play.envs.robot_controller import WORKSPACE
    b = bx[0]; c = np.asarray(b["center"], float); h = np.asarray(b["half"], float)
    for _ in range(200):
        ang = float(rng.uniform(0, 2 * np.pi)); xy = np.asarray(com0[:2], float) + GOAL["d_m"] * np.array([np.cos(ang), np.sin(ang)])
        d_step = np.linalg.norm(np.maximum(np.abs(xy - c[:2]) - h[:2], 0.0)); ok = d_step >= GOAL["min_step_m"] and (xy[1] - edge_y) >= GOAL["min_edge_m"]
        ok = ok and WORKSPACE["x"][0] + GOAL["ws_margin_m"] <= xy[0] <= WORKSPACE["x"][1] - GOAL["ws_margin_m"] and WORKSPACE["y"][0] + GOAL["ws_margin_m"] <= xy[1] <= WORKSPACE["y"][1] - GOAL["ws_margin_m"]
        if ok:
            yaw = float(rng.choice([-1.0, 1.0]) * rng.uniform(*GOAL["yaw_deg"])); Rg = R.from_euler("z", yaw, degrees=True) * R0
            return dict(xy=xy, yaw_deg=yaw, Rg=Rg, dir_deg=float(np.degrees(ang)))
    return None


class Hist:
    """Per-tick object state and contact tokens (as chunks41 history: N_HIST steps HIST_STEP ticks apart before the decision tick)."""

    def __init__(self, com_b):
        self.com_b = np.asarray(com_b, float); self.buf = deque(maxlen=HIST_STEP * N_HIST + 4); self.prev = None; self.t = 0

    def push_measure(self, m):
        agg = aggregate_pairs(m); modes, _ = label_modes(self.prev, agg, m["w"], DT); self.prev = agg; self.push(np.asarray(m["p"], float), wxyz_to_R(m["q"]).as_matrix(), np.asarray(m["v"], float), np.asarray(m["w"], float), np.asarray(contact_tokens(agg, modes), np.float32))

    def push(self, p, Rm, v, w, tok):
        self.buf.append(dict(t=self.t, com=(np.asarray(p, float) + np.asarray(Rm, float) @ self.com_b).astype(np.float32), R=np.asarray(Rm, np.float32), v=np.asarray(v, np.float32), w=np.asarray(w, np.float32), tok=np.asarray(tok, np.float32).reshape(3, 17))); self.t += 1

    def push_arrays(self, tr):
        q = tr["cube_q"]; Rm = R.from_quat(q[:, [1, 2, 3, 0]]).as_matrix()
        for i in range(1, len(q)):                                                         # index 0 of a record is the state the primitive started from (already pushed)
            self.push(tr["cube_p"][i], Rm[i], tr["cube_v"][i], tr["cube_w"][i], tr["tokens"][i])

    def raw(self, K, dev):
        if not self.buf:
            return None
        now = self.buf[-1]["t"]; rows = []; oks = []
        for k in range(1, N_HIST + 1):
            want = now - HIST_STEP * k; cand = [b for b in self.buf if b["t"] <= want]
            rows.append(cand[-1] if cand else self.buf[-1]); oks.append(1.0 if cand else 0.0)
        tt = lambda a: torch.as_tensor(np.stack(a), device=dev)[None].expand(K, *np.stack(a).shape).clone()
        return dict(com=tt([r["com"] for r in rows]), cR=tt([r["R"] for r in rows]), cv=tt([r["v"] for r in rows]), cw=tt([r["w"] for r in rows]), tok=tt([r["tok"] for r in rows]), ok=tt(np.array(oks, np.float32)), dt=tt(np.array([-HIST_STEP * k for k in range(1, N_HIST + 1)], np.float32)))


def nominal_commands(prim, m, H=H41, traj=None, com_b=None):
    """Deployable action window of a prepared primitive: dry-run its controller from the pre-contact pose against a kinematic TCP (the chunks41
    nominal integration: POS_STEP x REALIZE per unit command, ROT_STEP x ROT_SIGN x REALIZE) with the object frozen at the decision state and a
    synthetic robot contact once the tool face point has reached the planned contact point along the approach direction (unit force, below the
    moment-test threshold). Returns A (H, 7) zero-padded after the primitive ends, the number of live ticks and the phase sequence."""
    p = np.asarray(prim.pre_p, float).copy(); Rr = prim.Rt; ms = dict(m); ms["tcp_p"] = p.copy(); ms["tcp_q"] = R_to_wxyz(Rr); ms["v"] = np.zeros(3); ms["w"] = np.zeros(3)
    def agg_of(in_c):
        act = np.zeros(3, bool); act[PI["robot"]] = in_c; act[PI["table"]] = True; J = np.zeros(3); J[PI["robot"]] = 1.0 if in_c else 0.0; xw = np.full((3, 3), np.nan); nw = np.full((3, 3), np.nan)
        if in_c:
            xw[PI["robot"]] = prim.s_w; nw[PI["robot"]] = prim.a_w
        return dict(active=act, J=J, x_w=xw, n_w=nw, v_rel_t=np.zeros(3))
    prim.k = len(prim.wps); agg = agg_of(False); prim.step(ms, agg)                                # NAV complete -> the ACQ transition tick (zero action, as recorded)
    A = np.zeros((H, 7), np.float32); phases = []; n = 0; s_b = np.asarray(prim.u["s"], float); a_b = np.asarray(prim.u["a"], float); s_w = np.asarray(prim.s_w, float); a_w = np.asarray(prim.a_w, float)
    for h in range(H):
        if prim.done:
            break
        a, _ = prim.step(ms, agg)
        if prim.done:
            break
        a = np.asarray(a, np.float32); A[h] = a; n = h + 1; phases.append(prim.phase)
        p = p + np.clip(a[:3], -1, 1) * (POS_STEP * REALIZE); Rr = R.from_rotvec(np.clip(a[3:6], -1, 1) * (ROT_STEP * ROT_SIGN * REALIZE)) * Rr
        if traj is not None:                                                                      # self-consistent contract: the object follows the model's predicted trajectory (tick h+1)
            Ro = R.from_matrix(traj[1][min(h, len(traj[1]) - 1)]); po = np.asarray(traj[0][min(h, len(traj[0]) - 1)], float) - Ro.apply(np.asarray(com_b, float)); ms["q"] = R_to_wxyz(Ro); ms["p"] = po; s_w = Ro.apply(s_b) + po; a_w = Ro.apply(a_b)
        ms["tcp_p"] = p.copy(); ms["tcp_q"] = R_to_wxyz(Rr); fp = p + Rr.apply(prim.fp_tcp); agg = agg_of(bool((fp - s_w) @ a_w >= -0.001))
    return A, n, phases


class Predictor:
    """ens5 / dit5 behind one call: candidates (K) at one decision state -> expected cost, rot / pos components, p_lost, per-sample end states."""

    def __init__(self, kind, path, dev="cpu", n_samp=8, steps=10, seed=0):
        self.kind = kind; self.dev = dev; self.n_samp = n_samp; self.steps = steps; self.path = str(path)
        self.model = M5.load(path, dev) if kind == "dit" else E5.load(path, dev); self.gen = torch.Generator(device=dev); self.gen.manual_seed(seed); self.lat = []

    @torch.no_grad()
    def __call__(self, st, A, hraw, edge_y, goal):
        t_ = time.time(); K = st["com"].shape[0]; dev = self.dev; tok = C5.build_tokens5(st, A, np.full(K, H41), hraw, np.full(K, edge_y, float), dev); tok = M5.prepare5(tok, dev)
        for k in ("ctx", "hist", "appr", "act", "fut"):
            tok[k] = tok[k].clamp(-CLAMP, CLAMP)
        S = M5.sample5(self.model, tok, M5.make_flags5(K, tok["hist_ok"], dev), n=self.n_samp, steps=self.steps, gen=self.gen) if self.kind == "dit" else self.model(tok)
        N = S.shape[0]; com = []; Rm = []
        for i in range(N):
            c_, R_ = C5.decode_future(S[i], tok["meta"]); com.append(c_[:, -1]); Rm.append(R_[:, -1])
        com = torch.stack(com); Rm = torch.stack(Rm); lost = (S[:, :, -1, C312.FUT["lost"][0]] > 0).float()
        Rg = torch.as_tensor(goal["Rg"].as_matrix(), dtype=torch.float32, device=dev); xy = torch.as_tensor(goal["xy"], dtype=torch.float32, device=dev)
        J, rot, pos = cost_t(com, Rm, Rg, xy, lost); self.lat.append(time.time() - t_)
        return dict(J=J.mean(0).cpu().numpy(), rot=rot.mean(0).cpu().numpy(), pos=pos.mean(0).cpu().numpy(), p_lost=lost.mean(0).cpu().numpy(), J_std=J.std(0).cpu().numpy() if N > 1 else np.zeros(K), com=com.cpu().numpy(), R=Rm.cpu().numpy(), S=S, meta=tok["meta"])

    @torch.no_grad()
    def tracks(self, P, H=H41):
        """Per-tick sample-mean object trajectory of a prediction: (K, H, 3) COM, (K, H, 3, 3) rotation (anchors interpolated as ditwm312)."""
        from opportunistic_play.phase312.ditwm312 import interp_tracks
        S = P["S"]; meta = P["meta"]; N = S.shape[0]; comA = []; RA = []
        for i in range(N):
            c_, R_ = C5.decode_future(S[i], meta); comA.append(c_); RA.append(R_)
        comA = torch.stack(comA); RA = torch.stack(RA); tau = meta["tau"][0]; cp, cR = interp_tracks(meta["com_d"], meta["R_d"], comA, RA, tau, H)
        return cp.mean(0).cpu().numpy(), so3.mean_rotation(cR, 0).cpu().numpy()


def propose_cand(a, C, fam, m, geom, obj, bx, rng, goal, com):
    """One library draw of family `fam`. --proposals lib: the goal-agnostic Phase 5 library (Collector5.one). --proposals goal: the same families
    with goal-aware parameters only — push direction toward the goal COM (+-20 deg jitter; prims38.propose uses it with probability 0.8),
    yaw-arc sign = sign of the remaining yaw error and target arc = the remaining yaw magnitude (clipped to 20-110 deg); pivots / seat unchanged."""
    if a.proposals == "lib":
        return C.one(fam, m, geom, obj, bx, rng)
    from opportunistic_play.phase38.prims38 import propose
    from opportunistic_play.phase311.yaw311 import propose_yawarc
    if fam in ("slide", "poke"):
        d = np.asarray(goal["xy"], float) - np.asarray(com[:2], float); ang = np.arctan2(d[1], d[0]) + np.radians(rng.uniform(-20.0, 20.0)); d_w = np.array([np.cos(ang), np.sin(ang), 0.0])
        us = propose(fam, m, geom, obj, bx, rng, n=1, d_w=d_w); return [dict(x, tag=x.get("tag", fam)) for x in us]
    if fam == "yawarc":
        rv = (goal["Rg"] * wxyz_to_R(m["q"]).inv()).as_rotvec(); yaw_err = float(np.degrees(rv[2])); sgn = 1.0 if yaw_err >= 0 else -1.0
        us = propose_yawarc(m, geom, obj, bx, rng, signs=(sgn,), per_sign=1, phis_deg=(float(np.clip(abs(yaw_err), 20.0, 110.0)),)); return [dict(x, tag=x.get("tag", fam)) for x in us]
    return C.one(fam, m, geom, obj, bx, rng)


def state_tensors(m, com_b, fx8, K, tp, tR, dev):
    Rm = wxyz_to_R(m["q"]).as_matrix().astype(np.float32); com = (np.asarray(m["p"], np.float32) + Rm @ com_b).astype(np.float32); tt = lambda x: torch.as_tensor(np.asarray(x, np.float32), device=dev)
    return dict(com=tt(com)[None].expand(K, 3).clone(), cR=tt(Rm)[None].expand(K, 3, 3).clone(), cv=tt(m["v"])[None].expand(K, 3).clone(), cw=tt(m["w"])[None].expand(K, 3).clone(), tp=tt(np.stack(tp)), tR=tt(np.stack(tR)), tv=torch.zeros(K, 3, device=dev), tw=torch.zeros(K, 3, device=dev), fix=tt(fx8)[None, None].expand(K, 1, 8).clone())


def window_outcome(tr, rec, com_b, goal):
    """Realised cost of an executed candidate at the 40-tick window end after the pre-contact tick and at the record end (settled)."""
    ph = tr["phase"]; nav = np.array([str(p) == "NAV" for p in ph]); T = len(ph); t_acq = int(np.argmin(nav)) if not nav.all() else T - 1; te = min(t_acq + H41, T - 1)
    q = tr["cube_q"]; Rm = R.from_quat(q[:, [1, 2, 3, 0]]).as_matrix(); com = tr["cube_p"] + Rm @ com_b; lost = rec["endpoint"] in ("lost", "safety")
    w = cost_np(com[te], Rm[te], goal, lost and te == T - 1); e = cost_np(com[-1], Rm[-1], goal, lost)
    return dict(t_acq=t_acq, te=te, T=T, J_win=w["J"], rot_win=w["rot"], pos_win=w["pos_cm"], J_end=e["J"], rot_end=e["rot"], pos_end=e["pos_cm"], lost=bool(lost), endpoint=rec["endpoint"], ticks=int(rec["charged"]))


def run_root(a, C, models, r, out_dir):
    """One trial: root r of the frozen start family, its goal, the arm's closed loop; writes root_<r>.json (+ .npz)."""
    f = out_dir / f"root_{r:03d}.json"
    if f.exists():
        return json.loads(f.read_text())
    t_root = time.time(); sc = C.scene5(r); rng = np.random.default_rng(sc["seed"] + 311); g_rng = np.random.default_rng(sc["seed"] + 529); sel_rng = np.random.default_rng(sc["seed"] + 5290 + ARMS.index(a.arm))
    P39._cur["phys"] = C.phys5; fx = [dict(name=f"fx{k}", center=f_["center"], half=f_["half"], yaw=f_.get("yaw", 0.0), mu=f_.get("mu", 0.6)) for k, f_ in enumerate(sc["fixtures"])]; bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]
    fx8 = np.zeros(8, np.float32); fx8[0] = 1.0; fx8[1:4] = bx[0]["center"]; fx8[4:7] = bx[0]["half"]; fx8[7] = float(bx[0]["yaw"]); edge_y = float(P311.EDGE_Y)
    env = P38.make_rigid_env(C.a.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx); u = env.unwrapped; env.reset(seed=int(sc["seed"]))
    if a.reseed_per_root:
        for v_ in models.values():
            if hasattr(v_, "gen"):
                v_.gen.manual_seed(int(a.seed) * 1000 + int(r))
    LOG = {k: [] for k in ("qpos", "cube_p", "cube_q", "tool_p", "tool_q", "tcp_p", "tcp_q", "tokens", "agg_J", "phase", "decision", "family")}
    def log_arrays(tr, d_, fam_, skip0):
        n_ = len(tr["cube_q"]); sl = slice(1 if skip0 else 0, n_)
        for k in ("qpos", "cube_p", "cube_q", "tool_p", "tool_q", "tcp_p", "tcp_q", "tokens", "agg_J", "phase"):
            LOG[k] += list(tr[k][sl])
        LOG["decision"] += [d_] * (n_ - sl.start); LOG["family"] += [fam_] * (n_ - sl.start)
    def log_measure(m_, d_, fam_, ph_):
        agg_ = aggregate_pairs(m_); modes_, _ = label_modes(None, agg_, m_["w"], DT)
        for k, v_ in (("qpos", m_["qpos"]), ("cube_p", m_["p"]), ("cube_q", m_["q"]), ("tool_p", m_["tool_p"]), ("tool_q", m_["tool_q"]), ("tcp_p", m_["tcp_p"]), ("tcp_q", m_["tcp_q"])):
            LOG[k].append(np.asarray(v_, np.float32))
        LOG["tokens"].append(np.asarray(contact_tokens(agg_, modes_), np.float32)); LOG["agg_J"].append(np.asarray(agg_["J"], np.float32)); LOG["phase"].append(ph_); LOG["decision"].append(d_); LOG["family"].append(fam_)
    res = dict(root=r, arm=a.arm, track=a.track, seed=int(sc["seed"]), scene=sc, k=a.k, proposals=a.proposals, contract=a.contract, reseed_per_root=bool(a.reseed_per_root), decisions=[], ticks=0, status="RUNNING", mpc5=MPC5_SHA, play5=P5.PLAY5_SHA, exec311=P311.EXEC311_SHA, commit=commit(), models={k: v.path for k, v in models.items() if hasattr(v, "path")}, cost=COST, stop=STOP, success_rule=SUCCESS, hold_ticks=HOLD_TICKS, goal_rule=GOAL)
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
        m = u.measure(); obj = u.obj; geom = P311.PhysicalToolGeometry(C.a.tool, u.tool_info, m["T_GT"], working=(0.0, 0.3)); com_b = np.asarray(models["F"].O["com"][models["oid"]], np.float32)
        R0 = wxyz_to_R(m["q"]); com0 = np.asarray(m["p"], float) + R0.as_matrix() @ com_b; goal = draw_goal(g_rng, com0, R0, bx, edge_y)
        if goal is None:
            res.update(status="NO_GOAL"); atomic(res, f); return res
        res["start"] = dict(p=np.asarray(m["p"], float).round(5).tolist(), q=np.asarray(m["q"], float).round(5).tolist(), com=com0.round(5).tolist(), root=rec_root); res["goal"] = dict(xy=goal["xy"].round(5).tolist(), yaw_deg=goal["yaw_deg"], dir_deg=goal["dir_deg"], q_wxyz=np.asarray(R_to_wxyz(goal["Rg"]), float).round(6).tolist())
        H = Hist(com_b); H.push_measure(m); c0 = cost_np(com0, R0.as_matrix(), goal); res["J0"] = c0; ticks = 0; d = 0; lost = False; early = False; cur = c0
        while d < a.decisions and ticks < a.cap and not lost:
            m = u.measure(); agg = aggregate_pairs(m); C._in_c = bool(agg["active"][PI["robot"]]); C._u_env = u; Rm = wxyz_to_R(m["q"]).as_matrix(); com = np.asarray(m["p"], float) + Rm @ com_b; cur = cost_np(com, Rm, goal)
            if cur["rot"] <= STOP["rot_deg"] and cur["pos_cm"] <= STOP["pos_cm"]:
                early = True; break
            w = C.fam_weights(m, obj, bx, None); fams = [x for x in w if w[x] > 0]; pr = np.array([w[x] for x in fams]); pr /= pr.sum(); cands = []; tries = 0
            while len(cands) < a.k and tries < 6 * a.k:
                tries += 1; fam = str(rng.choice(fams, p=pr)); us = propose_cand(a, C, fam, m, geom, obj, bx, rng, goal, com)
                if us:
                    cands.append(us[0])
            dec = dict(decision=d, tick=ticks, J_now=cur, in_contact=C._in_c, cands=[], wall=None); t_dec = time.time(); prepared = []
            for i, uu in enumerate(cands):
                pr_ = make_prim(dict(uu), geom, obj, bx, u); ok, why = pr_.prepare(m); c = dict(i=i, family=uu["family"], tag=uu.get("tag", uu["family"]), ok=bool(ok), why=why, u={k: (np.asarray(v, float).round(5).tolist() if isinstance(v, (list, tuple, np.ndarray)) else v) for k, v in uu.items()})
                if ok:
                    A, n_live, ph = nominal_commands(pr_, m); c.update(nominal_ticks=int(n_live), nominal_phases=ph[:1] + [ph[j] for j in range(1, len(ph)) if ph[j] != ph[j - 1]], pre_p=np.asarray(pr_.pre_p, float).round(5).tolist()); prepared.append((i, uu, A, np.asarray(pr_.pre_p, np.float32), pr_.Rt.as_matrix().astype(np.float32)))
                dec["cands"].append(c)
            valid = [x[0] for x in prepared]
            if not valid:
                dec["selected"] = None; dec["why"] = "no_valid_candidate"; res["decisions"].append(dec); d += 1; continue
            K = len(prepared); hraw = H.raw(K, "cpu"); A_nom = torch.as_tensor(np.stack([x[2] for x in prepared]))
            st = state_tensors(m, com_b, fx8, K, [x[3] for x in prepared], [x[4] for x in prepared], "cpu"); pred = {}
            for name in ("ens5", "dit5"):
                if name in models:
                    P = models[name](st, A_nom, hraw, edge_y, goal); pred[name] = P
                    for j, i in enumerate(valid):
                        dec["cands"][i][f"{name}_nom"] = dict(J=float(P["J"][j]), rot=float(P["rot"][j]), pos=float(P["pos"][j]), p_lost=float(P["p_lost"][j]), J_std=float(P["J_std"][j]))
                    if a.contract == "selfcons":                                                   # second pass: commands re-generated against the model's own predicted object trajectory
                        cp, cR = models[name].tracks(P); A_sc = []
                        for j, i in enumerate(valid):
                            pr_ = make_prim(dict(prepared[j][1]), geom, obj, bx, u); ok, _ = pr_.prepare(m); A2, n2, _ = nominal_commands(pr_, m, traj=(cp[j], cR[j]), com_b=com_b) if ok else (prepared[j][2], 0, []); A_sc.append(A2); dec["cands"][i][f"{name}_sc_ticks"] = int(n2)
                        A_sc = torch.as_tensor(np.stack(A_sc)); P2 = models[name](st, A_sc, hraw, edge_y, goal); pred[name + "_sc"] = P2
                        for j, i in enumerate(valid):
                            dec["cands"][i][f"{name}_sc"] = dict(J=float(P2["J"][j]), rot=float(P2["rot"][j]), pos=float(P2["pos"][j]), p_lost=float(P2["p_lost"][j]), J_std=float(P2["J_std"][j]), cmd_diff_sc=float(np.abs(A_sc[j].numpy() - prepared[j][2]).mean()))
                        npz[f"d{d}/A_sc_{name}"] = A_sc.numpy()
            sim = None
            if a.arm == "sim" or a.rank_all:
                saved = to_np(u.get_state_dict()); sim = {}; A_rec = []; tp_rec = []; tR_rec = []
                for j, i in enumerate(valid):
                    uu = prepared[j][1]; rec, tr, _ = run_prim_full(env, u, geom, obj, bx, uu, saved=to_torch(saved, u.get_state_dict()), log=True)
                    if rec["endpoint"] == "entry_fail" or tr is None:
                        sim[i] = dict(J_win=None, endpoint=rec["endpoint"], why=rec.get("reason")); A_rec.append(np.zeros((H41, 7), np.float32)); tp_rec.append(prepared[j][3]); tR_rec.append(prepared[j][4]); continue
                    o = window_outcome(tr, rec, com_b, goal); sim[i] = o; ta = o["t_acq"]; act = tr["action"]; win = act[ta:ta + H41]; A_rec.append(np.concatenate([win, np.zeros((H41 - len(win), 7), np.float32)]) if len(win) < H41 else win[:H41])
                    tp_rec.append(np.asarray(tr["tcp_p"][ta], np.float32)); tR_rec.append(wxyz_to_R(tr["tcp_q"][ta]).as_matrix().astype(np.float32)); dec["cands"][i]["sim"] = o
                    dec["cands"][i]["cmd_diff"] = float(np.abs(A_rec[-1] - prepared[j][2]).mean())
                u.set_state_dict(to_torch(saved, u.get_state_dict())); u.agent.controller.reset()
                A_rec_t = torch.as_tensor(np.stack(A_rec)); st_rec = state_tensors(m, com_b, fx8, K, tp_rec, tR_rec, "cpu")
                for name in ("ens5", "dit5"):                                                      # offline contract (privileged): recorded commands and recorded pre-contact TCP
                    if name in models:
                        P = models[name](st_rec, A_rec_t, hraw, edge_y, goal)
                        for j, i in enumerate(valid):
                            dec["cands"][i][f"{name}_rec"] = dict(J=float(P["J"][j]), rot=float(P["rot"][j]), pos=float(P["pos"][j]), p_lost=float(P["p_lost"][j]))
                npz[f"d{d}/A_nom"] = A_nom.numpy(); npz[f"d{d}/A_rec"] = np.stack(A_rec); npz[f"d{d}/valid"] = np.array(valid)
                Jw = np.array([sim[i]["J_win"] if sim[i].get("J_win") is not None else np.inf for i in valid]); dec["sim_best"] = dict(i=int(valid[int(np.argmin(Jw))]), J_win=float(Jw.min()), useful=bool(Jw.min() < cur["J"] - 5.0)) if np.isfinite(Jw).any() else None
            # ---- selection
            choice = {}
            choice["random"] = int(sel_rng.choice(valid))
            for name in ("ens5", "dit5"):
                if name in pred:
                    choice[name] = int(valid[int(np.argmin(pred[name]["J"]))])
                    if name + "_sc" in pred:
                        choice[name + "_sc"] = int(valid[int(np.argmin(pred[name + "_sc"]["J"]))])
                    if sim is not None:
                        Jr = np.array([dec["cands"][i][f"{name}_rec"]["J"] for i in valid]); choice[name + "_rec"] = int(valid[int(np.argmin(Jr))])
            if sim is not None and dec.get("sim_best") is not None:
                choice["sim"] = dec["sim_best"]["i"]
            sel = choice.get(a.arm + ("_sc" if (a.contract == "selfcons" and a.arm in ("ens5", "dit5")) else ""), choice["random"])
            if a.arm == "sim" and "sim" not in choice:
                dec["why"] = "no_simulable_candidate"
            dec["choice"] = choice; dec["selected"] = int(sel)
            if sim is not None:
                Jw = {i: sim[i]["J_win"] for i in valid if sim[i].get("J_win") is not None}
                if Jw:
                    best = min(Jw.values()); dec["regret"] = {k: (float(Jw[v] - best) if v in Jw else None) for k, v in choice.items()}
            # ---- execute the selected candidate from the current (restored) state
            uu = cands[sel]; rec, tr, end = run_prim_full(env, u, geom, obj, bx, uu, saved=None, log=True)
            if rec["endpoint"] == "entry_fail" or tr is None:
                dec["exec"] = dict(endpoint=rec["endpoint"], why=rec.get("reason"), ticks=0); res["decisions"].append(dec); d += 1; continue
            o = window_outcome(tr, rec, com_b, goal); dec["exec"] = o; H.push_arrays(tr); ticks += int(rec["charged"]); res["ticks"] = ticks; lost = bool(o["lost"]) or end is None
            if a.log:
                log_arrays(tr, d, uu["family"], skip0=len(LOG["phase"]) > 0)
            m2 = u.measure(); Rm2 = wxyz_to_R(m2["q"]).as_matrix(); com2 = np.asarray(m2["p"], float) + Rm2 @ com_b; dec["J_after"] = cost_np(com2, Rm2, goal)
            if abs(com2[2] - com0[2]) > 0.08 or np.linalg.norm(com2[:2]) > 0.6:
                lost = True; dec["J_after"]["off_table"] = True
            dec["wall"] = round(time.time() - t_dec, 1); res["decisions"].append(dec); d += 1
            print(f"[mpc5 {a.track} {a.arm}] root {r} dec {d} sel {sel} ({uu['family']}) J {cur['J']:.1f} -> {dec['J_after']['J']:.1f} (rot {dec['J_after']['rot']:.1f} pos {dec['J_after']['pos_cm']:.1f}) ticks {ticks} regret {dec.get('regret', {}).get(a.arm)} wall {dec['wall']}s", flush=True)
        # ---- hold and measure
        hold = 0
        if not lost:
            for _ in range(HOLD_TICKS):
                env.step(torch.zeros(1, 7)); hold += 1
                if a.log:
                    log_measure(u.measure(), d, "hold", "HOLD")
            m3 = u.measure(); H.push_measure(m3); Rm3 = wxyz_to_R(m3["q"]).as_matrix(); com3 = np.asarray(m3["p"], float) + Rm3 @ com_b; fin = cost_np(com3, Rm3, goal)
            if abs(com3[2] - com0[2]) > 0.08:
                lost = True
        if lost:
            fin = dict(J=COST["lost"], rot=None, pos_cm=None)
        res.update(final=fin, lost=bool(lost), early_stop=bool(early), n_decisions=d, hold_ticks=hold, success=bool(not lost and fin["rot"] <= SUCCESS["rot_deg"] and fin["pos_cm"] <= SUCCESS["pos_cm"]), status="DONE", wall=round(time.time() - t_root, 1))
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
    atomic(res, f); print(f"[mpc5 {a.track} {a.arm}] root {r} {res['status']} success {res.get('success')} lost {res.get('lost')} final {res.get('final')} decisions {res.get('n_decisions')} ticks {res.get('ticks')} wall {res.get('wall')}s", flush=True); return res


def parse_roots(s):
    out = []
    for part in s.split(","):
        if "-" in part:
            a_, b_ = part.split("-"); out += list(range(int(a_), int(b_) + 1))
        else:
            out.append(int(part))
    return out


def table(out_root, arms):
    """Aggregate: per arm success / sustained counts, final errors, lost, decisions, ticks, latency; 5.29 useful-candidate rate and 5.30 regrets
    per selector x contract over all decision states that have simulator costs (from every arm's roots with --rank-all)."""
    from scipy.stats import wilcoxon
    rows = {}; dec_states = []; L = []
    for arm in arms:
        files = sorted((out_root / arm).glob("root_*.json")); T = [json.loads(f.read_text()) for f in files]; T = [t for t in T if t.get("status") == "DONE"]
        if not T:
            continue
        n = len(T); s = sum(bool(t["success"]) for t in T); lost = sum(bool(t["lost"]) for t in T); rot = [t["final"]["rot"] for t in T if t["final"]["rot"] is not None]; pos = [t["final"]["pos_cm"] for t in T if t["final"]["pos_cm"] is not None]
        lat = [t.get("latency_s", {}).get(arm, {}).get("mean") for t in T]; lat = [x for x in lat if x]
        rows[arm] = dict(n=n, success=s, lost=lost, rot=float(np.mean(rot)) if rot else None, pos=float(np.mean(pos)) if pos else None, dec=float(np.mean([t["n_decisions"] for t in T])), ticks=float(np.mean([t["ticks"] for t in T])), lat=float(np.mean(lat)) if lat else None, by_root={t["root"]: t for t in T})
        for t in T:
            for dc in t["decisions"]:
                if dc.get("regret"):
                    dec_states.append(dict(arm=arm, root=t["root"], d=dc["decision"], regret=dc["regret"], useful=(dc.get("sim_best") or {}).get("useful"), J_now=dc["J_now"]["J"], J_best=(dc.get("sim_best") or {}).get("J_win")))
    L.append("| arm (selector) | roots | success | lost | final rot (°) | final pos (cm) | decisions | ticks | selector latency (s) |"); L.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for arm, r in rows.items():
        fm = lambda x, d=1: "–" if x is None else f"{x:.{d}f}"
        L.append(f"| {arm} | {r['n']} | {r['success']} / {r['n']} ({100 * r['success'] / r['n']:.0f} %) | {r['lost']} | {fm(r['rot'])} | {fm(r['pos'])} | {r['dec']:.1f} | {r['ticks']:.0f} | {fm(r['lat'], 2)} |")
    if "ens5" in rows and "dit5" in rows:
        common = sorted(set(rows["ens5"]["by_root"]) & set(rows["dit5"]["by_root"])); de = [int(rows["dit5"]["by_root"][r]["success"]) - int(rows["ens5"]["by_root"][r]["success"]) for r in common]
        L.append(f"\nPaired dit5 − ens5 success over {len(common)} common roots: {sum(de):+d} roots (dit wins {sum(x > 0 for x in de)}, ens wins {sum(x < 0 for x in de)}, ties {sum(x == 0 for x in de)}).")
    if dec_states:
        keys = sorted({k for s_ in dec_states for k in s_["regret"]}); L.append(f"\nDecision states with simulated candidate pools: {len(dec_states)} (from arms {sorted({s_['arm'] for s_ in dec_states})}); useful candidate (best simulated window cost < current − 5): {sum(bool(s_['useful']) for s_ in dec_states)} / {len(dec_states)}.")
        L.append("\n| selector | contract | mean regret (cost units) | median | top-1 (regret < 1) | states |"); L.append("|---|---|---:|---:|---:|---:|")
        for k in keys:
            v = [s_["regret"][k] for s_ in dec_states if s_["regret"].get(k) is not None]
            if v:
                L.append(f"| {k.replace('_rec', '').replace('_sc', '')} | {'recorded commands (offline, privileged)' if k.endswith('_rec') else ('self-consistent commands (online)' if k.endswith('_sc') else ('simulator' if k == 'sim' else 'nominal commands (online)'))} | {np.mean(v):.2f} | {np.median(v):.2f} | {np.mean(np.array(v) < 1.0):.2f} | {len(v)} |")
        for pair in (("dit5", "ens5"), ("dit5_rec", "ens5_rec"), ("dit5", "dit5_rec"), ("ens5", "ens5_rec"), ("dit5_sc", "ens5_sc"), ("dit5_sc", "dit5"), ("ens5_sc", "ens5"), ("dit5_sc", "dit5_rec")):
            v = [(s_["regret"][pair[0]], s_["regret"][pair[1]]) for s_ in dec_states if s_["regret"].get(pair[0]) is not None and s_["regret"].get(pair[1]) is not None]
            if len(v) >= 8:
                x = np.array(v); dlt = x[:, 0] - x[:, 1]
                try:
                    p = float(wilcoxon(dlt).pvalue) if np.any(dlt != 0) else 1.0
                except Exception:
                    p = None
                L.append(f"\nPaired regret {pair[0]} − {pair[1]}: mean {dlt.mean():+.2f} over {len(v)} states (Wilcoxon p = {p:.3f})." if p is not None else f"\nPaired regret {pair[0]} − {pair[1]}: mean {dlt.mean():+.2f} over {len(v)} states.")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--track", default="B", choices=["B", "H"]); ap.add_argument("--arm", default="dit5", choices=ARMS); ap.add_argument("--roots", default="0-15"); ap.add_argument("--out", required=True); ap.add_argument("--seed", type=int, default=5290)
    ap.add_argument("--ens", default=None); ap.add_argument("--dit", default=None); ap.add_argument("--k", type=int, default=8); ap.add_argument("--decisions", type=int, default=6); ap.add_argument("--cap", type=int, default=900); ap.add_argument("--rank-all", action="store_true"); ap.add_argument("--samples", type=int, default=8); ap.add_argument("--steps", type=int, default=10)
    ap.add_argument("--log", action="store_true", help="save per-tick logs of the executed primitives and the hold (root_<r>_log.npz: robot qpos, object / tool / TCP poses, contact tokens, forces, phase, decision, family) for rendering")
    ap.add_argument("--reseed-per-root", action="store_true", help="reseed the DiT sampling generator per root (seed x 1000 + root) so that a root can be re-run alone and reproduced; the panels before 2026-11-24 16:00 used one generator per unit")
    ap.add_argument("--contract", default="frozen", choices=["frozen", "selfcons"], help="deployable command contract: frozen-object nominal dry run (pre-registered) | self-consistent (second dry run against the model's predicted object trajectory)")
    ap.add_argument("--proposals", default="lib", choices=["lib", "goal"], help="candidate pool: goal-agnostic library (pre-registered) | goal-aware parameters of the same families (5.29 repair variant)")
    ap.add_argument("--table", nargs="*", default=None, help="aggregate the given arms under --out"); a = ap.parse_args()
    out_root = Path(a.out)
    if a.table is not None:
        t = table(out_root, a.table or list(ARMS)); (out_root / "table.md").write_text(t); print(t); return
    split = json.loads(P38.P31.split_file().read_text()); sysd = P5.ASSETS["systems"][a.track]; grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]
    ns = argparse.Namespace(asset=sysd["asset"], tool=P5.ASSETS["tool"], seed=a.seed, pool=30, k=a.k, decisions=a.decisions, settle=14, scene_limit=900, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = P5.Collector5(ns, split, grasp, a.track); models = {}
    F = C312.feature_builder(); oid = F.add_object(C.spec.get("name"), ObjectModel.from_spec(C.spec)); F._stack(); models["F"] = F; models["oid"] = oid                      # COM offset exactly as the chunk loader computes it
    if a.ens:
        models["ens5"] = Predictor("ens", a.ens, "cpu", seed=a.seed)
    if a.dit:
        models["dit5"] = Predictor("dit", a.dit, "cpu", n_samp=a.samples, steps=a.steps, seed=a.seed)
    assert a.arm in ("random", "sim") or a.arm in models, f"arm {a.arm} needs its checkpoint"
    out_dir = out_root / a.arm; out_dir.mkdir(parents=True, exist_ok=True); atomic(dict(args=vars(a), mpc5=MPC5_SHA, commit=commit(), goal=GOAL, cost=COST, stop=STOP, success=SUCCESS, hold=HOLD_TICKS, assets5=P5.ASSETS.get("created"), system=sysd, com_b=np.asarray(F.O["com"][oid], float).round(6).tolist()), out_dir / "manifest.json")
    for r in parse_roots(a.roots):
        run_root(a, C, models, r, out_dir)
    print("done", flush=True)


if __name__ == "__main__":
    from opportunistic_play.envs.cube_scene import object_collision_mode
    assert object_collision_mode() == "decomp", "Phase 5 MPC uses decomposed object collision"
    main()
