"""Phase 3.6 baseline B2: a kPAM 2.0-inspired contact-frame feedback controller for non-prehensile pushing / pivoting with a rigidly held tool.

Reference: Gao and Tedrake, "kPAM 2.0: Feedback Control for Category-Level Robotic Manipulation", 2021 (https://arxiv.org/abs/2102.06279).
Kept from kPAM 2.0: (1) oriented keypoints on the object as the task representation, (2) an object-centric motion command computed from the
keypoint error to the goal (a desired planar twist of the object), (3) local feedback: the command and the contact frame are re-derived from
the measured state every K ticks, with a force limit, and no learned lookahead of any kind.
Adapted here, and to be labelled as such: the keypoints are GEOMETRY-DERIVED and PRIVILEGED (hull centre of mass, support face, hull extents and
the goal pose, read from the simulator's measured object state; no perception network, no category training); the task is pushing / pivoting
with the working point (tip) of a held tool instead of insertion / wiping with a grasped object; the grasp transform is compensated through the
measured tool-in-gripper transform T_GT (the tool tip must land on the chosen contact point); the approach uses the same inverse-kinematics
walk as our method (MPC28._kin_ok) so that feasibility is shared. Everything is deterministic; tunables are in CFG.

Interface (what scripts/v35/eval35.py uses): set_goal(GoalSpec), reset(), plan(m, agg, modes, R_plan, eff_id) -> (acts, info) with acts a short
list of 7-D per-tick delta-pose actions; attributes intent (dict with meta.source = 'kpam' and J), stats (ints), p_keep, R_keep, dpm, gen.cfg,
tool_name, cf, traj. stats['applicable'] = 1 when the goal is a translation, a yaw or a single-axis tipping (what the controller implements),
0 for compound rotations (tipping plus a large residual yaw); safe actions are returned either way.
Object-centric command -> contact frame: translation = push through the centre of mass along the goal direction from the far side, low on the
object (below the tipping height mu h = w); yaw = tangential push at a lateral torque arm; tipping (rotation axis mostly horizontal) = push at
0.8 H on the face opposite the fall direction. Stops (zero actions) when the pursued goal part is inside a fraction of its tolerance, so that
the evaluator's settle gate can fire."""
from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import wxyz_to_R
from opportunistic_play.envs.robot_controller import delta_action, POS_STEP, WORKSPACE, robot_force
from opportunistic_play.planning.mpc28 import MPC28, tilt_yaw

CFG = dict(E=3, K_resel=10, pre_off_m=0.03, above_m=0.08, step=0.3, lead_m=0.02, F_max_N=30.0, hold_frac=0.7, face_deg=25.0, compound_yaw_deg=45.0, tip_hfrac=0.8, slide_hfrac=0.4, mu=0.6,
           clear_m=0.012, table_clear_m=0.006, n_samples=600, betas=(35.0, 55.0, 20.0, 75.0, 0.0, 90.0), rolls=(0.0, 90.0, -90.0, 180.0), reach_m=0.015, approach_gain=1.0, z_lift_max=0.36, rot_first_rad=0.6, max_reorient_rad=2.0, stall_ticks=20, stall_m=0.003, max_push_ticks=120)


def _unit(v):
    v = np.asarray(v, float); n = float(np.linalg.norm(v)); return v / n if n > 1e-9 else np.zeros_like(v)


class _Gen:
    def __init__(self):
        self.cfg = {}


class KPAM36:
    def __init__(self, env, u, g, obj, goal=None, cfg=None):
        import trimesh
        self.env, self.u, self.g, self.obj = env, u, g, obj; self.c = dict(CFG, **(cfg or {})); self.goal = goal
        self.com_b = np.asarray(obj.hull.center_mass, float); self.V_b = np.asarray(obj.hull.vertices, float)
        S, fid = trimesh.sample.sample_surface(obj.hull, int(self.c["n_samples"]), seed=0); self.S_b = np.asarray(S, float); self.N_b = np.asarray(obj.hull.face_normals, float)[np.asarray(fid)]
        self.p_keep = None; self.R_keep = None; self.dpm = None; self.gen = _Gen(); self.tool_name = getattr(g, "eid", None); self.cf = None; self.traj = None; self.n_decisions = 0
        self.reset()

    def set_goal(self, goal):
        self.goal = goal; self.sel = None; self.stage = "IDLE"

    def reset(self):
        self.intent = None; self.stats = dict(applicable=-1, selections=0, approach_fail=0, push_ticks=0, backoff=0, hold_ticks=0, stalls=0, no_contact_point=0); self.sel = None; self.stage = "IDLE"; self.t = 0; self.t_push = 0; self.t_fail = -10 ** 6; self.trail = []; self.cand_i = 0; self.part = None

    # ------------------------------------------------------------------ keypoints (geometry-derived, privileged)
    def _keys(self, m):
        Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); com = p + Rc.apply(self.com_b); Vw = p + Rc.apply(self.V_b); z0 = float(Vw[:, 2].min()); H = max(float(Vw[:, 2].max() - z0), 1e-3)
        bottom = Vw[Vw[:, 2] < z0 + 0.006]; ext = max(float(np.ptp(Vw[:, 0])), float(np.ptp(Vw[:, 1])), 1e-3)
        return dict(Rc=Rc, p=p, com=com, Vw=Vw, S=p + Rc.apply(self.S_b), z0=z0, H=H, bottom=bottom, ext=ext)

    def _tcp(self, m):
        return np.asarray(m["tcp_p"], float), wxyz_to_R(m["tcp_q"])

    def _tip_tcp(self):
        return np.asarray(self.g.faces[0]["p"], float)

    # ------------------------------------------------------------------ object-centric command
    def _command(self, m, k):
        """Which goal part is pursued and the desired object motion: ('p', d) translation direction, ('yaw', s) turn sign, ('tip', d) fall direction, or (None, None) = hold."""
        goal = self.goal; eR, ep = goal.errors(k["com"], k["Rc"]); hf = float(self.c["hold_frac"])
        if goal.mask_R and eR > hf * goal.tol_deg:
            ti, ya, rv = tilt_yaw(k["Rc"], goal.R); rvw = (goal.R * k["Rc"].inv()).as_rotvec()
            if float(ti[0]) > float(self.c["face_deg"]):
                ax = _unit(rv[0]); d = _unit(np.cross(ax, [0, 0, 1.0]) * np.array([1, 1, 0.0]))
                if np.linalg.norm(d) < 1e-6:
                    return None, None, eR, ep
                return "tip", d, eR, ep
            return "yaw", float(np.sign(rvw[2]) or 1.0), eR, ep
        if goal.mask_p and ep > hf * goal.tol_m:
            return "p", _unit(np.r_[np.asarray(goal.p, float)[:2] - k["com"][:2], 0.0]), eR, ep
        return None, None, eR, ep

    def _applicable(self, m, k):
        goal = self.goal
        if not goal.mask_R:
            return 1
        ti, ya, _ = tilt_yaw(k["Rc"], goal.R)
        return int(not (float(ti[0]) > float(self.c["face_deg"]) and float(ya[0]) > float(self.c["compound_yaw_deg"])))

    # ------------------------------------------------------------------ contact frame selection
    def _contact(self, m, k, part, cmd):
        """Contact point (body frame), outward normal and the world push direction that produces the commanded object motion."""
        S = k["p"] + k["Rc"].apply(self.S_b); N = k["Rc"].apply(self.N_b); r = S - k["com"]; r[:, 2] = 0.0; z = (S[:, 2] - k["z0"]) / k["H"]
        if part == "p":
            d = np.repeat(cmd[None], len(S), 0); w = float(((k["bottom"] - k["com"]) @ cmd).max()) if len(k["bottom"]) else 0.3 * k["ext"]
            h_t = min(float(self.c["slide_hfrac"]), 0.8 * w / float(self.c["mu"]) / k["H"]); score = 2 * np.abs(z - h_t) + 2 * np.abs(np.cross(r, cmd)[:, 2]) / k["ext"]
        elif part == "tip":
            d = np.repeat(cmd[None], len(S), 0); score = 3 * np.abs(z - float(self.c["tip_hfrac"])) + np.abs(np.cross(r, cmd)[:, 2]) / k["ext"]
        else:
            t = cmd * np.cross(np.array([0, 0, 1.0])[None], r); n_xy = N * np.array([1, 1, 0.0]); d = np.stack([_unit(t[i] - 0.5 * n_xy[i]) for i in range(len(S))]); arm = cmd * np.cross(r, d)[:, 2]
            score = -arm / k["ext"] + 1.5 * np.abs(z - 0.5)
        ok = (np.einsum("ij,ij->i", N, d) < -0.4) & (z > 0.08) & (z < 0.95) & (np.linalg.norm(d[:, :2], axis=1) > 0.5)
        if not ok.any():
            return None
        i = int(np.argmin(np.where(ok, score, np.inf))); return dict(c_b=self.S_b[i].copy(), n_w=N[i].copy(), d=_unit(d[i] * np.array([1, 1, 0.0])), x=S[i].copy(), part=part)

    # ------------------------------------------------------------------ approach feasibility (shared IK walk)
    def _clear(self, x_tcp, Rh, k):
        P = x_tcp + Rh.apply(np.asarray(self.g.body, float)); dmin = float(np.min(np.linalg.norm(P[:, None, :] - k["S"][None, :, :], axis=-1)))
        return float(P[:, 2].min()) >= float(self.c["table_clear_m"]) and dmin >= float(self.c["clear_m"])

    def _path_clear(self, a, b, Rh, k):
        """Straight TCP path a -> b under orientation Rh keeps the tool body clear of the object surface (sampled poses along the segment)."""
        return all(self._clear(a + (b - a) * s_, Rh, k) for s_ in np.linspace(0.0, 1.0, 8))

    def _kin(self, wps, m):
        u = self.u; ctrl = u.agent.controller.controllers["arm"]; rob = u.agent.robot; q0 = rob.get_qpos().clone(); lim = rob.get_qlimits()[0, :7].cpu().numpy(); p0, R0 = self._tcp(m)
        return MPC28._kin_ok(None, dict(wps=wps), ctrl, q0, lim, p0, R0)

    def _clamp(self, x, mg=0.025):
        x = np.array(x, float); x[0] = np.clip(x[0], WORKSPACE["x"][0] + mg, WORKSPACE["x"][1] - mg); x[1] = np.clip(x[1], WORKSPACE["y"][0] + mg, WORKSPACE["y"][1] - mg); x[2] = min(max(x[2], 0.0), WORKSPACE["z"][1] - mg); return x

    def _select(self, m, k, part, cmd):
        """Contact frame + held tool orientation + pre-contact waypoints that pass the IK walk; None when nothing is feasible."""
        ct = self._contact(m, k, part, cmd)
        if ct is None:
            self.stats["no_contact_point"] += 1; return None
        tp, tR = self._tcp(m); tip = self._tip_tcp(); t_tcp = _unit(tip); x_pre = ct["x"] - ct["d"] * float(self.c["pre_off_m"]); cands = []
        for beta_deg in self.c["betas"]:
            for roll_deg in self.c["rolls"]:
                beta = np.radians(beta_deg); d_w = _unit(np.sin(beta) * ct["d"] + np.array([0, 0, -np.cos(beta)])); cur = tR.apply(t_tcp); ax = np.cross(cur, d_w); sn = float(np.linalg.norm(ax)); cs = float(np.clip(cur @ d_w, -1, 1))
                Rh = R.from_rotvec(d_w * np.radians(roll_deg)) * ((R.from_rotvec(ax / sn * np.arctan2(sn, cs)) if sn > 1e-6 else R.identity()) * tR); x_tcp = x_pre - Rh.apply(tip)
                if self._clear(x_tcp, Rh, k):
                    cands.append((x_tcp, Rh, beta_deg, roll_deg))
        if self.sel is not None and self.sel["part"] == part:
            cands.sort(key=lambda c_: (c_[1] * self.sel["Rh"].inv()).magnitude())
        else:
            far = [(c_[1] * tR.inv()).magnitude() > float(self.c["max_reorient_rad"]) for c_ in cands]; cands = [c_ for c_, f_ in zip(cands, far) if not f_] + [c_ for c_, f_ in zip(cands, far) if f_]
        for j in range(len(cands)):
            x_tcp, Rh, beta_deg, roll_deg = cands[(j + self.cand_i) % len(cands)]; direct = (Rh * tR.inv()).magnitude() < 0.5 and self._path_clear(tp, x_tcp, Rh, k)
            above = np.array([x_tcp[0], x_tcp[1], min(max(x_tcp[2], tp[2]) + float(self.c["above_m"]), float(self.c["z_lift_max"]))]); wps = [(x_tcp, Rh)] if direct else [(np.array([tp[0], tp[1], above[2]]), tR), (above, Rh), (x_tcp, Rh)]
            wps = [(self._clamp(w[0]), w[1]) for w in wps]
            if self._kin(wps, m):
                self.cand_i = (j + self.cand_i) % len(cands); self.stats["selections"] += 1; self.n_decisions += 1
                return dict(ct, Rh=Rh, wps=wps, k_wp=0, beta=beta_deg, roll=roll_deg, t_sel=self.t)
        self.stats["approach_fail"] += 1; self.t_fail = self.t; return None

    # ------------------------------------------------------------------ per-tick actions
    def _tool_pt(self, m, Rh):
        tp, tR = self._tcp(m); return tp + tR.apply(self._tip_tcp())

    def _toward(self, m, x_tool, Rh, step):
        tp, tR = self._tcp(m); d = np.asarray(x_tool, float) - self._tool_pt(m, Rh); n = float(np.linalg.norm(d)); d = d / n * min(n, step * POS_STEP) if n > 1e-9 else d
        return delta_action(tp, tR, self._clamp(tp + d), Rh, float(getattr(self.u, "jaw_cmd", 0.0)), gain=1.0)

    def _zero(self):
        return np.array([0, 0, 0, 0, 0, 0, float(getattr(self.u, "jaw_cmd", 0.0))], np.float32)

    def plan(self, m, agg, modes, R_plan=None, eff_id=0):
        E = int(self.c["E"]); acts = []
        for _ in range(E):
            acts.append(self._tick(m)); self.t += 1
        info = dict(J=0.0, th_pred=None, disagreement=0.0, family="kpam", stage=self.stage, part=self.part)
        return [np.asarray(a, np.float32) for a in acts], info

    def _tick(self, m):
        k = self._keys(m)
        if self.stats["applicable"] < 0:
            self.stats["applicable"] = self._applicable(m, k)
        part, cmd, eR, ep = self._command(m, k); self.part = part
        if part is None:
            self.stage = "HOLD"; self.stats["hold_ticks"] += 1; self.sel = None; return self._zero()
        s = self.sel; need_new = s is None or s["part"] != part
        if s is not None and self.stage == "PUSH":
            self.trail.append(self._tool_pt(m, s["Rh"]).copy()); nb = int(self.c["stall_ticks"])
            if self.t_push % int(self.c["K_resel"]) == 0:
                need_new = True
            if len(self.trail) > nb and np.linalg.norm(self.trail[-1] - self.trail[-1 - nb]) < float(self.c["stall_m"]):
                self.stats["stalls"] += 1; self.cand_i += 1; self.trail = []; need_new = True
            if self.t_push >= int(self.c["max_push_ticks"]):
                self.cand_i += 1; need_new = True
        if need_new:
            if s is None and self.t - self.t_fail < int(self.c["K_resel"]):
                return self._zero()
            s = self._select(m, k, part, cmd)
            if s is None:
                self.sel = None; self.stage = "INFEASIBLE"; return self._zero()
            keep_push = self.sel is not None and self.stage == "PUSH" and self.sel["part"] == part and np.linalg.norm(s["x"] - self.sel["x"]) < 0.05 and (s["Rh"] * self.sel["Rh"].inv()).magnitude() < 0.4
            if keep_push:
                s["Rh"] = self.sel["Rh"]; s["wps"] = []; s["k_wp"] = 0
            else:
                self.stage = "APPROACH"; self.t_push = 0; self.trail = []
            self.sel = s; self.intent = dict(meta=dict(source="kpam", part=part, beta=s["beta"], roll=s["roll"]), J=float(eR + self.goal.deg_per_m * ep))
        s = self.sel
        if self.stage == "APPROACH":
            tp, tR = self._tcp(m)
            while s["k_wp"] < len(s["wps"]) and np.linalg.norm(s["wps"][s["k_wp"]][0] - tp) < float(self.c["reach_m"]) * (1.0 if s["k_wp"] == len(s["wps"]) - 1 else 1.5) and (s["wps"][s["k_wp"]][1] * tR.inv()).magnitude() < 0.15:
                s["k_wp"] += 1
            if s["k_wp"] < len(s["wps"]):
                gp, gR = s["wps"][s["k_wp"]]; a = delta_action(tp, tR, gp, gR, float(getattr(self.u, "jaw_cmd", 0.0)), gain=float(self.c["approach_gain"]))
                if (gR * tR.inv()).magnitude() > float(self.c["rot_first_rad"]):
                    a[:3] = 0.0
                return a
            self.stage = "PUSH"; self.t_push = 0; self.trail = []
        self.stats["push_ticks"] += 1; self.t_push += 1
        x_c = k["p"] + k["Rc"].apply(s["c_b"])
        if robot_force(m) > float(self.c["F_max_N"]):
            self.stats["backoff"] += 1; return self._toward(m, self._tool_pt(m, s["Rh"]) - s["d"] * 0.01, s["Rh"], float(self.c["step"]))
        return self._toward(m, x_c + s["d"] * float(self.c["lead_m"]), s["Rh"], float(self.c["step"]))
