"""Phase 3.12 inference: the interaction DiT behind the frozen planner interfaces.

DiTWM   the tick-model (L1) interface the anchor's local planner MPC36 consumes (`set_object`, `ensure_effector`, `state_from_measure`,
        `rollout_core(st, core[K, H, 7], tp0, tR0)`, `n_members`, `freeze_rel`, `net.eval()`, `O`): for each candidate the DiT samples N
        futures under the future mask (8 anchors over the H-tick horizon) which are interpolated to the per-tick trajectories the frozen
        stage cost reads; the N samples play the role of the ensemble members (CVaR over the worst 40 %, spread term, edge risk unchanged).
        `observe(m)` is called once per simulator tick by the evaluator hook and keeps the recorded-contact history the tokens need.
DiTPlan the direct diffusion planner: MPC36 with its proposal step replaced by samples of the action-and-future mask conditioned on the goal;
        every sample is decoded to a pre-contact pose + 8 TCP waypoints, projected (table clearance, workspace) and passed through the frozen
        navigation legs, screening, fixture sweep and IK walk; the surviving candidates are scored by the frozen cost on DiT futures
        (future mask, as DiT-MPC). No historical proposal pool, no route step.
"""
from __future__ import annotations

import time
from collections import deque

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import wxyz_to_R
from opportunistic_play.models import so3
from opportunistic_play.phase312 import chunks312 as C, dit312 as M
from opportunistic_play.planning.mpc36 import MPC36
from opportunistic_play.envs.robot_controller import POS_STEP, REALIZE, in_workspace, waypoint_actions


def interp_tracks(com_d, R_d, comA, RA, tau, H):
    """Anchors (N, K, 8, 3) / (N, K, 8, 3, 3) at offsets tau (8,) from the context state -> per-tick (N, K, H, 3) / (N, K, H, 3, 3), linear in
    position and geodesic between consecutive anchors (ticks 1..H; tick h in (tau[k-1], tau[k]])."""
    N, K = comA.shape[:2]; dev = comA.device; t_ = np.concatenate([[0], tau]); P = torch.cat([com_d[None, :, None].expand(N, K, 1, 3), comA], 2); Rr = torch.cat([R_d[None, :, None].expand(N, K, 1, 3, 3), RA], 2)
    h = np.arange(1, H + 1); k = np.searchsorted(t_, h, side="left"); k = np.clip(k, 1, len(t_) - 1); f = (h - t_[k - 1]) / np.maximum(t_[k] - t_[k - 1], 1); f = torch.as_tensor(np.clip(f, 0, 1), dtype=torch.float32, device=dev)
    k = torch.as_tensor(k, device=dev); P0 = P[:, :, k - 1]; P1 = P[:, :, k]; R0 = Rr[:, :, k - 1]; R1 = Rr[:, :, k]
    pos = P0 + f[None, None, :, None] * (P1 - P0); dR = so3.log(R1 @ R0.transpose(-1, -2)); rot = so3.exp(dR * f[None, None, :, None]) @ R0
    return pos, rot


class DiTWM:
    def __init__(self, path, dev="cpu", n_samples=8, steps=10, seed=0, edge_y=None, use_hist=True, use_ema=True):
        self.dit = M.load(path, dev, use_ema=use_ema); self.net = self.dit; self.F = C.feature_builder(); self.F.to(dev); self.dev = dev; self.n_members = int(n_samples); self.steps = int(steps)
        self.freeze_rel = True; self.gen = torch.Generator(device=dev); self.gen.manual_seed(seed); self.edge_y = edge_y; self.use_hist = use_hist; self.path = str(path)
        self.buf = deque(maxlen=64); self.prev_agg = None; self.n_tick = 0; self.lat = []; self.last = None

    # ---- L1 interface
    @property
    def O(self):
        return self.F.O

    @property
    def obj_ids(self):
        return self.F.obj_ids

    @property
    def tool_ids(self):
        return self.F.tool_ids

    @property
    def cur_obj(self):
        return self.F.cur_obj

    @property
    def cur_tool(self):
        return self.F.cur_tool

    def set_object(self, obj):
        self.F.set_object(obj); self.reset(); return self

    def ensure_effector(self, eid):
        return self.F.ensure_effector(eid)

    def to(self, dev):
        self.dev = dev; self.F.to(dev); self.dit.to(dev); return self

    def reset(self):
        self.buf.clear(); self.prev_agg = None; self.n_tick = 0

    def state_from_measure(self, m, step_geom, tid=None, oid=None):
        return self.F.state_from_measure(m, step_geom, tid, oid)

    # ---- per-tick observation (evaluator hook)
    def observe(self, m):
        from opportunistic_play.contacts.extract import aggregate_pairs, label_modes, contact_tokens
        from opportunistic_play.models.wm28 import DT
        if not self.F.O["com"] or "q" not in m:                                       # before the trial's object is registered (settling phase): nothing to record
            return
        agg = aggregate_pairs(m); modes, _ = label_modes(self.prev_agg, agg, m["w"], DT); self.prev_agg = agg; tok = contact_tokens(agg, modes)
        Rm = wxyz_to_R(m["q"]).as_matrix(); com = np.asarray(m["p"], float) + Rm @ np.asarray(self.F.O["com"][self.F.cur_obj], float)
        self.buf.append(dict(t=self.n_tick, com=com.astype(np.float32), R=Rm.astype(np.float32), v=np.asarray(m["v"], np.float32), w=np.asarray(m["w"], np.float32), tok=np.asarray(tok, np.float32))); self.n_tick += 1

    def _hist(self, K):
        if not self.use_hist or not self.buf:
            return None
        now = self.buf[-1]["t"]; rows = []; oks = []
        for k in range(1, C.N_HIST + 1):
            want = now - C.HIST_STEP * k; cand = [b for b in self.buf if b["t"] <= want]
            if cand:
                rows.append(cand[-1]); oks.append(1.0)
            else:
                rows.append(self.buf[-1]); oks.append(0.0)
        tt = lambda a: torch.as_tensor(np.stack(a), device=self.dev)[None].expand(K, *np.stack(a).shape).clone()
        return dict(com=tt([r["com"] for r in rows]), cR=tt([r["R"] for r in rows]), cv=tt([r["v"] for r in rows]), cw=tt([r["w"] for r in rows]), tok=tt([r["tok"] for r in rows]), ok=tt(np.array(oks, np.float32)), dt=tt(np.array([-C.HIST_STEP * k for k in range(1, C.N_HIST + 1)], np.float32)))

    def _expand(self, st0, K):
        st = {k: v[None].expand(K, *v.shape).clone() for k, v in st0.items()}
        fx = st["fix"]
        if fx.dim() == 2 and fx.shape[1] == 7:                                                  # single box without yaw -> (K, 1, 8)
            fx = torch.cat([fx, torch.zeros(K, 1, device=fx.device)], 1)[:, None]
        elif fx.dim() == 2:
            fx = fx[:, None]
        st["fix"] = fx[:, :1]; return st

    # ---- the local planner's rollout
    @torch.no_grad()
    def rollout_core(self, st0, core, tp0, tR0):
        t_ = time.time(); K, H, _ = core.shape; dev = self.dev; N = self.n_members; self.net.eval()
        st = self._expand(st0, K); st["tp"] = torch.as_tensor(np.asarray(tp0, np.float32), device=dev); st["tR"] = torch.as_tensor(np.asarray(tR0, np.float32), device=dev); st["tv"] = torch.zeros_like(st["tp"]); st["tw"] = torch.zeros_like(st["tp"])
        A = torch.as_tensor(np.asarray(core, np.float32), device=dev); Hc = np.full(K, H)
        tok = C.build_tokens(self.F, st, A, Hc, self._hist(K), np.full(K, self.edge_y if self.edge_y is not None else np.nan, float), dev)
        flags = M.make_flags(K, "future", tok["hist_ok"], dev); tp = M.prepare(tok, "future", None, dev)
        S = M.sample(self.dit, tp, flags, "future", n=N, steps=self.steps, gen=self.gen)["fut"]                            # (N, K, 8, 81)
        meta = tok["meta"]; comA = []; RA = []; tpA = []
        for i in range(N):
            c_, R_ = C.decode_future(S[i], meta); p_, _ = C.decode_tcp(S[i], meta); comA.append(c_); RA.append(R_); tpA.append(p_)
        comA = torch.stack(comA); RA = torch.stack(RA); tpA = torch.stack(tpA); tau = meta["tau"][0]
        cp, cR = interp_tracks(st["com"], st["cR"], comA, RA, tau, H); tpk, _ = interp_tracks(st["tp"], st["tR"], tpA, RA, tau, H)
        Rm = so3.mean_rotation(cR, 0); dis = so3.geodesic(cR, Rm[None].expand_as(cR)).mean(0)
        k_near = np.clip(np.searchsorted(np.concatenate([[0], tau]), np.arange(1, H + 1), side="left"), 1, len(tau)) - 1
        pc = ((S[..., C.FUT["tok"][0]] + 1) / 2).clamp(0, 1)[:, :, k_near].mean(0); pf = S[..., C.FUT["tok"][0] + 16][:, :, k_near].mean(0)
        lost = ((S[..., C.FUT["lost"][0]] > 0).float().mean(0)).max(-1).values
        out = dict(cube_R=Rm.cpu().numpy(), cube_p=cp.mean(0).cpu().numpy(), tcp_p=tpk.mean(0).cpu().numpy(), disagreement=dis.cpu().numpy(), contact_prob=pc.cpu().numpy(), force_proxy=pf.cpu().numpy(),
                   cube_R_members=cR.cpu().numpy(), cube_p_members=cp.cpu().numpy(), p_lost=lost.cpu().numpy(), tool_gt=np.tile(st0["gt"].cpu().numpy(), (K, H, 1)), tool_slip=np.zeros((K, H), np.float32))
        self.lat.append(time.time() - t_); self.last = out; return out


class DiTPlan(MPC36):
    """MPC36 whose proposals are decoded samples of the DiT's action-and-future mask (no historical pool); scoring and execution unchanged."""

    def _goal_tokens(self, m, R_goal, tok):
        meta = tok["meta"]; RF = meta["RF"]; com_d = meta["com_d"]; R_d = meta["R_d"]; dev = RF.device; B = com_d.shape[0]; W = lambda v: (v[..., None, :] @ RF)[..., 0, :]
        pos = self.p_goal is not None; rot = bool(getattr(self, "mask_R", True)) and R_goal is not None
        pg = torch.zeros(B, 3, device=dev)
        if pos:
            pg = torch.as_tensor(np.array([self.p_goal[0], self.p_goal[1], 0.0], np.float32), device=dev)[None].expand(B, 3).clone(); pg[:, 2] = com_d[:, 2]
        dp = W(pg - com_d) / 0.1 if pos else torch.zeros(B, 3, device=dev)
        r6 = so3.rot6d(RF.transpose(1, 2) @ (torch.as_tensor(R_goal.as_matrix(), dtype=torch.float32, device=dev)[None] @ R_d.transpose(1, 2)) @ RF) if rot else torch.zeros(B, 6, device=dev)
        return torch.cat([dp, r6, torch.ones(B, 3, device=dev)], -1), ("both" if (pos and rot) else ("pos" if pos else "rot"))

    def _propose28(self, m, agg, R_goal, Rc, n_cand):
        st_ = self.stats
        if self.t < getattr(self, "_dit_holdoff", -1):                                              # the last round produced no feasible sample: hold still, resample after dit_holdoff ticks
            st_["dit_held"] = st_.get("dit_held", 0) + 1; return []
        out = self._dit_propose(m, agg, R_goal, Rc)
        if not out:
            self._dit_holdoff = self.t + int(self.c.get("dit_holdoff", 10)); st_["dit_empty_rounds"] = st_.get("dit_empty_rounds", 0) + 1
        return out

    def _dit_propose(self, m, agg, R_goal, Rc):
        wm = self.wm; dev = wm.dev; n = int(self.c.get("dit_samples", 24)); st0 = wm.state_from_measure(m, self.step_geom); st = wm._expand(st0, n)
        st["tv"] = torch.zeros_like(st["tp"]); st["tw"] = torch.zeros_like(st["tp"]); H = int(self.gen.H); A = torch.zeros(n, H, 7, device=dev)
        tok = C.build_tokens(wm.F, st, A, np.full(n, H), wm._hist(n), np.full(n, wm.edge_y if wm.edge_y is not None else np.nan, float), dev)
        tok["goal"], mode = self._goal_tokens(m, R_goal, tok); tok["fut"] = torch.zeros(n, C.N_ANCH, C.DIMS["fut"], device=dev)
        flags = M.make_flags(n, "action", tok["hist_ok"], dev, goal_present=True); tp = M.prepare(tok, "action", None, dev, goal_mode=mode)
        S = M.sample(wm.dit, tp, flags, "action", n=1, steps=int(self.c.get("dit_steps", 10)), gen=wm.gen)
        pre_p, pre_R, P, Rw = C.decode_action(S["appr"][0][:, 0], S["act"][0], tok["meta"]); pre_p = pre_p.cpu().numpy(); pre_R = pre_R.cpu().numpy(); P = P.cpu().numpy(); Rw = Rw.cpu().numpy(); tau = tok["meta"]["tau"][0]
        fut_c, fut_R = C.decode_future(S["fut"][0], tok["meta"]); fut_c = fut_c.cpu().numpy(); fut_R = fut_R.cpu().numpy()
        g = self.gen; p_c = np.asarray(m["p"], float); tcp_p, tcp_R = np.asarray(m["tcp_p"], float), wxyz_to_R(m["tcp_q"]); out = []; st_ = self.stats
        if hasattr(g.obj, "world_vertices"):
            g._z_top = float(g.obj.world_vertices(Rc, p_c)[:, 2].max())
            if g.cfg.get("direct_nav", False):
                g._obj_pose = (Rc, p_c)
        rej = dict(ws=0, screen=0)
        for i in range(n):
            Rp = R.from_matrix(pre_R[i]); pp = pre_p[i].copy(); pp[2] = max(pp[2], g._z_floor(Rp))
            if not in_workspace(pp):
                rej["ws"] += 1; continue
            wps = g._navigate(tcp_p, tcp_R, pp, Rp) + [(pp, Rp)]; prev = pp; ok = True
            for k in range(C.N_ANCH):
                Rk = R.from_matrix(Rw[i, k]); pk = P[i, k].copy(); pk[2] = max(pk[2], g._z_floor(Rk))
                if not in_workspace(pk):
                    ok = False; break
                dt = max(int(tau[k] - (tau[k - 1] if k else 0)), 1); ms = float(np.clip(np.linalg.norm(pk - prev) / (dt * POS_STEP * REALIZE), 0.15, 1.0)); wps.append((pk, Rk, ms)); prev = pk
            if not ok:
                rej["ws"] += 1; continue
            n_nav = len(wps) - 1 - C.N_ANCH; acts = waypoint_actions(tcp_p, tcp_R, wps, g.H, g._jaw(), gain=1.0)
            c = g._finish(acts, "dit", tcp_p, tcp_R, target_patch=None, wps=wps, until="done", expected=dict(kind="none"), meta=dict(theta=None, source="dit", navigation=n_nav > 0, n_nav=n_nav, touch_k=n_nav + 1, dist=float(np.linalg.norm(pp - tcp_p)), leg2="none", sample=i, fut_pair=dict(com=fut_c[i, -1].round(4).tolist(), R=fut_R[i, -1].round(4).tolist())), tol=0.004)
            if c is None:
                rej["screen"] += 1; continue
            out.append(c)
        st_["dit_sampled"] = st_.get("dit_sampled", 0) + n; st_["dit_feasible"] = st_.get("dit_feasible", 0) + len(out); st_["dit_rej_ws"] = st_.get("dit_rej_ws", 0) + rej["ws"]; st_["dit_rej_screen"] = st_.get("dit_rej_screen", 0) + rej["screen"]
        return out
