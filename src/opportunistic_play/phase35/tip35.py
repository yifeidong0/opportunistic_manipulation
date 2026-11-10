"""Phase 3.5 contact-closed tipping skill (teacher / executor) with measured mode estimation.

Finite-state skill: NAVIGATE -> SEEK_TOOL_CONTACT -> [DRIVE_TO_SUPPORT -> VERIFY_PIVOT] -> ROTATE_WITH_CONTACT -> RELEASE -> SETTLE -> VERIFY_OUTCOME,
with RECOVER_CONTACT / REESTABLISH_SUPPORT (bounded) and ABORT (hand back to the MPC). All thresholds live in CFG (one frozen configuration).

Geometry (world frame, z up). Goal needs a face change when the body vector that must point down at the goal, d_g = R_now (R_goal^-1 [0,0,-1]),
makes more than CFG.face_deg with -z. The object must rotate about the horizontal axis a = normalize(z x d_g); its top moves along
u = normalize(horizontal(d_g)) ("fall direction"). The tool pushes the near face (outward normal -u) high on the object toward u. Support:
a fixture whose nearest point lies within CFG.support_cone_deg of u and within CFG.support_dist_m is a blocker (pivot = lowest measured
object-fixture contact); otherwise the pivot is the object's bottom edge farthest along u (table-edge tipping; sliding is the expected failure).

Observations (privileged simulator measurements, declared): object pose / velocity, TCP pose, fixed T_GT, contact pairs with points / normals /
normal impulses (tool-object, object-fixture, object-table) from m["contacts"] and the per-substep accumulated forces m["acc"]. No tangential
forces are used. Mode estimate: tool contact persistence, object angular progress about a, object COM velocity along u (support sliding), pivot
material-point drift, with dwell guards. Tool-in-gripper slip does not exist here (rigid attachment).
"""
from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import wxyz_to_R
from opportunistic_play.envs.robot_controller import delta_action, POS_STEP, WORKSPACE

CFG = dict(face_deg=25.0, support_cone_deg=45.0, support_dist_m=0.30, contact_hfrac=0.80, pre_offset_m=0.030, above_m=0.10, seek_step=0.15, seek_max_ticks=45, seek_max_m=0.10,
           F_target_N=5.0, F_max_N=25.0, F_step_N=2.0, F_band_N=(2.0, 12.0), F_abort_N=60.0, drive_step=0.25, drive_max_ticks=80, drive_max_m=0.30, support_dwell=3, lead_deg=8.0, rot_step=0.25, rot_max_ticks=200, lag_ticks=8, lag_deg=0.4, stall_ticks=25,
           delta_gain_m_per_N=0.0008, delta_min=-0.006, delta_max=0.035, loss_ticks=4, max_recover=2, release_margin_m=0.0, balance_stuck_ticks=20, release_ticks=8, settle_ticks=18, nav_max_ticks=70, max_attempts=2, min_ticks_left=150, skill_budget_ticks=260, pivot_slip_warn_m=0.01, slide_abort_m=0.05)


def _unit(v):
    n = float(np.linalg.norm(v)); return np.asarray(v, float) / n if n > 1e-9 else np.zeros_like(np.asarray(v, float))


def rot_about(a, th):
    return R.from_rotvec(np.asarray(a, float) * float(th))


class Tip35:
    def __init__(self, env, u, g, goal, obj, rng, cfg=None, task=None):
        self.env, self.u, self.g, self.goal, self.obj, self.rng = env, u, g, goal, obj, rng; self.cfg = dict(CFG, **(cfg or {})); self.task = task
        self.V_b = np.asarray(obj.hull.vertices, float); self.com_b = np.asarray(obj.hull.center_mass, float); self.boxes = [dict(b) for b in (getattr(u, "fixture_specs", None) or [])]
        self.stage = "IDLE"; self.attempts = 0; self.events = []; self.trace = []; self.recover = 0; self.last_touch = -99; self.touch_run = 0; self.support_run = 0; self.tick = 0; self.done = False; self.outcome = None; self.stage_ticks = {}
        self.support = None; self.pivot_kind = None; self.beta_roll = None; self.cur_mode = "free"; self.tilt_peak = 0.0; self.piv_slip = 0.0; self.slide = 0.0; self.open_loop = bool(self.cfg.get("open_loop", False)); self.t_stage = 0

    # ------------------------------------------------------------------ measurements
    def _pose(self, m):
        Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); return Rc, p, p + Rc.apply(self.com_b)

    def _tool_force(self, m):
        a = m.get("acc", {}).get("cube|tool"); f = float(a["F_mean"]) if a else 0.0
        if f == 0.0:
            f = sum(c["J"] for c in m["contacts"] if c["pair"] == "robot" and c.get("link") == "tool") * 500.0
        return f

    def _fixture_contacts(self, m):
        return [c for c in m["contacts"] if c["pair"] == "step"]

    def _touching(self, m):
        a = m.get("acc", {}).get("cube|tool")
        return bool(a and float(a["F_mean"]) > 0.2) or any(c["pair"] == "robot" and c.get("link") == "tool" for c in m["contacts"])

    def _robot_env_contacts(self):
        """Robot links (not the tool) touching table / fixtures: names, for diagnostics."""
        out = set()
        try:
            for ct in self.u.scene.px.get_contacts():
                n = [b.entity.name for b in ct.bodies]; n = [x.split("_", 1)[1] if x.startswith("scene-") else x for x in n]
                if any(x in ("table", "step") or x.startswith("fx") for x in n) and any(x not in ("table", "step", "cube", "tool", "nest") and not x.startswith("fx") for x in n) and sum(float(np.linalg.norm(cp.impulse)) for cp in ct.points) > 1e-6:
                    out.add("|".join(sorted(n)))
        except Exception:
            pass
        return sorted(out)[:4]

    def _tcp(self, m):
        return np.asarray(m["tcp_p"], float), wxyz_to_R(m["tcp_q"])

    def needs_face_change(self, m):
        if self.goal.R is None:
            return None
        Rc, _, _ = self._pose(m); d_g = Rc.apply(self.goal.R.inv().apply([0, 0, -1.0])); ang = float(np.degrees(np.arccos(np.clip(-d_g[2], -1, 1))))
        return (ang, d_g) if ang > self.cfg["face_deg"] else None

    # ------------------------------------------------------------------ geometry
    def _setup(self, m, ang, d_g):
        Rc, p, com = self._pose(m); u_ = _unit([d_g[0], d_g[1], 0.0]); self.obj_top = float((p + Rc.apply(self.V_b))[:, 2].max()); self.tool_reach = getattr(self, "tool_reach", 0.2)
        if np.linalg.norm(u_) < 1e-6:
            return False
        self.u_dir = u_; self.axis = _unit(np.cross([0, 0, 1.0], u_)); Vw = p + Rc.apply(self.V_b); zmin, zmax = float(Vw[:, 2].min()), float(Vw[:, 2].max()); self.obj_h = zmax - zmin
        # contact point ON the near face (extreme along -u) directly in front of the COM: lateral = COM lateral, height = contact_hfrac of the
        # object height (bounded to the face's vertical extent), along -u = the face extreme. (Iteration 2: the previous rule picked a hull
        # VERTEX, i.e. a face corner, so the push grazed the object or yawed it instead of tipping it.)
        s = Vw @ (-u_); near = Vw[s >= s.max() - 0.012]; zc = zmin + self.cfg["contact_hfrac"] * (zmax - zmin); lat = _unit(np.cross(u_, [0, 0, 1.0]))
        zc = float(np.clip(zc, near[:, 2].min() + 0.004, near[:, 2].max() - 0.004)); s_face = float(np.median(s[s >= s.max() - 0.012]))
        pc = com + (-u_) * (s_face - float(com @ (-u_))); pc[2] = zc
        self.p_c0 = pc + (-u_) * 0.004; self.p_c_body = Rc.inv().apply(self.p_c0 - p)
        # support
        self.support = None; best = None
        for b in self.boxes:
            c = np.asarray(b["center"], float); h = np.asarray(b["half"], float); yaw = float(b.get("yaw", 0.0)); Rb = R.from_euler("z", yaw); d_l = Rb.inv().apply(com - c); q_l = np.clip(d_l, -h, h); near_pt = c + Rb.apply(q_l)
            dvec = near_pt - com; dvec[2] = 0.0; dist = float(np.linalg.norm(dvec))
            if dist < 1e-6:
                continue
            cosang = float(_unit(dvec) @ u_)
            if cosang >= np.cos(np.radians(self.cfg["support_cone_deg"])) and dist <= self.cfg["support_dist_m"] and (best is None or dist < best[0]):
                best = (dist, b, near_pt)
        if best is not None:
            self.support = dict(dist=best[0], box=best[1], near_pt=best[2].tolist(), kind=best[1].get("type", "box"))
        # table-edge pivot (used without a blocker; also the initial guess)
        bottom = Vw[Vw[:, 2] <= zmin + 0.006]; self.pivot = bottom[int(np.argmax(bottom @ u_))].copy(); self.pivot_body = Rc.inv().apply(self.pivot - p); self.pivot_kind = "table_edge"
        # tool contact point = the far end of the tool (farthest from the TCP origin). Held orientation: the TCP-to-far-end direction turned to
        # point down-forward (angle beta from vertical toward u, roll about that direction), by the minimal rotation from the current TCP
        # orientation; candidates are tried in a fixed order and the first one whose pre-pose waypoints solve the IK and whose tool / fingertips
        # keep >= clear_m from the object hull and the table is kept (geometry only).
        tp, tR = self._tcp(m); Pt = np.asarray(self.g.tool_points_tcp, float); i = int(np.argmax(np.linalg.norm(Pt, axis=1))); self.p_t_tcp = Pt[i].copy(); t_tcp = _unit(self.p_t_tcp); self.tool_reach = float(np.linalg.norm(self.p_t_tcp))
        self.theta0 = Rc; self.ang_needed = ang; self.com0 = com.copy(); self.R_hold = None; tried = []; self.cands = []; self.cand_i = 0; self.nav_hist = []
        sub = Pt[self.rng.choice(len(Pt), size=min(120, len(Pt)), replace=False)]; hull_pts = Vw[self.rng.choice(len(Vw), size=min(160, len(Vw)), replace=False)] if len(Vw) > 160 else Vw
        for beta_deg in self.cfg.get("beta_list", (35.0, 55.0, 20.0, 75.0, 90.0, 0.0, 10.0)):
            for roll_deg in (0.0, 45.0, -45.0, 90.0, 180.0):
                beta = np.radians(beta_deg); d_w = _unit(np.sin(beta) * u_ + np.array([0, 0, -np.cos(beta)])); cur = tR.apply(t_tcp); ax = np.cross(cur, d_w); sn = np.linalg.norm(ax); cs = float(np.clip(cur @ d_w, -1, 1))
                Rh = R.from_rotvec(d_w * np.radians(roll_deg)) * ((R.from_rotvec(ax / sn * np.arctan2(sn, cs)) if sn > 1e-6 else R.identity()) * tR)
                x_pre = self.p_c0 - u_ * self.cfg["pre_offset_m"]; x_tcp = x_pre - Rh.apply(self.p_t_tcp); Pw = x_tcp + Rh.apply(sub); pts = np.vstack([Pw, x_tcp[None]])
                dmin = float(np.min(np.linalg.norm(pts[:, None, :] - hull_pts[None, :, :], axis=-1))); zmin_t = float(pts[:, 2].min()); reason = None
                if zmin_t < self.cfg.get("table_clear_m", 0.006):
                    reason = "table"
                elif dmin < self.cfg.get("clear_m", 0.015):
                    reason = "object"
                elif not (self._ik_ok_R(x_tcp + [0, 0, self.cfg["above_m"]], Rh) and self._ik_ok_R(x_tcp, Rh)):
                    reason = "ik"
                tried.append([beta_deg, roll_deg, reason, round(dmin, 3)])
                if reason is None:
                    self.cands.append((beta_deg, roll_deg, Rh))
                    if self.R_hold is None:
                        self.R_hold = Rh; self.beta_roll = (beta_deg, roll_deg)
            if len(self.cands) >= 3:
                break
        self.events.append(dict(tick=self.tick, ev="orientation_search", tried=tried[:16], chosen=(getattr(self, "beta_roll", None))))
        if self.R_hold is None:
            self.R_hold = tR; self.beta_roll = None
        self.events.append(dict(tick=self.tick, ev="setup", needed_deg=round(ang, 1), u=u_.round(3).tolist(), support=(self.support["kind"] if self.support else None), support_dist=(round(self.support["dist"], 3) if self.support else None), contact_z=round(float(self.p_c0[2]), 3), obj_h=round(self.obj_h, 3)))
        return True

    def _clamp_ws(self, x, mg=0.025):
        x = np.array(x, float); x[0] = np.clip(x[0], WORKSPACE["x"][0] + mg, WORKSPACE["x"][1] - mg); x[1] = np.clip(x[1], WORKSPACE["y"][0] + mg, WORKSPACE["y"][1] - mg); x[2] = min(x[2], WORKSPACE["z"][1] - mg); return x

    def _tcp_for_tool_point(self, x_world):
        return np.asarray(x_world, float) - self.R_hold.apply(self.p_t_tcp)

    def _tilt(self, m):
        Rc, p, com = self._pose(m); rv = (Rc * self.theta0.inv()).as_rotvec(); return float(np.degrees(rv @ self.axis)), com

    def _act_toward(self, m, x_tcp, step):
        """Move so that the TOOL CONTACT POINT reaches the point that x_tcp would give it under the held orientation: the tool point's actual world
        position (actual TCP orientation) is servoed, so an orientation lag does not displace the contact point."""
        tp, tR = self._tcp(m); x_tool = np.asarray(x_tcp, float) + self.R_hold.apply(self.p_t_tcp); d = x_tool - (tp + tR.apply(self.p_t_tcp)); n = float(np.linalg.norm(d)); d = d / n * min(n, step * POS_STEP) if n > 1e-9 else d
        return delta_action(tp, tR, self._clamp_ws(tp + d), self.R_hold, float(self.u.jaw_cmd), gain=1.0)

    def _tool_pt(self, m):
        tp, tR = self._tcp(m); return tp + tR.apply(self.p_t_tcp)

    def _ik_ok_R(self, x_tcp, Rh):
        T = np.eye(4); T[:3, :3] = Rh.as_matrix(); T[:3, 3] = x_tcp
        try:
            _, ok = self.u.ik_arm(T); return bool(ok)
        except Exception:
            return False

    def _ik_ok(self, x_tcp):
        T = np.eye(4); T[:3, :3] = self.R_hold.as_matrix(); T[:3, 3] = x_tcp
        try:
            _, ok = self.u.ik_arm(T); return bool(ok)
        except Exception:
            return False

    def _set(self, stage):
        if stage != self.stage:
            self.events.append(dict(tick=self.tick, ev="stage", stage=stage)); self.stage = stage; self.t_stage = 0

    def _gate_ok(self, m):
        """Gate on whether to attempt the skill at all: None = always; 'geo' = a blocker lies in the fall direction or the object is easy to tip
        (tip_ease >= gate_ease); 'o35' = the frozen outcome model's P(face change) >= gate_p (features from the task record)."""
        g = self.cfg.get("gate")
        if not g:
            return True
        if g == "class":                                                             # geometry class of the task: push-tippable (0.8 H > d / mu) or blocker in the fall direction -> skill; else MPC only
            Rc, p, com = self._pose(m); Vw = p + Rc.apply(self.V_b); z0 = Vw[:, 2].min(); H = float(Vw[:, 2].max() - z0); bottom = Vw[Vw[:, 2] < z0 + 0.006]; d = float((bottom @ self.u_dir).max() - com @ self.u_dir)
            tippable = 0.8 * H > d / float(self.cfg.get("gate_mu", 0.6)); ok = tippable or (self.support is not None); self.events.append(dict(tick=self.tick, ev="gate", kind="class", tippable=bool(tippable), blocker=self.support is not None, ok=bool(ok))); return bool(ok)
        if g == "geo":
            from opportunistic_play.graph213.binning import support_and_tip_ease
            Rc, p, com = self._pose(m); ease, _ = support_and_tip_ease(p + Rc.apply(self.V_b), com); ok = (self.support is not None) or ease >= float(self.cfg.get("gate_ease", 1.0)); self.events.append(dict(tick=self.tick, ev="gate", kind="geo", ease=round(float(ease), 3), blocker=self.support is not None, ok=bool(ok))); return bool(ok)
        if g == "o35":
            import json as _j
            from opportunistic_play.phase35.feat35 import features
            O = _j.load(open(self.cfg.get("o35_path", "results/phase_3_5/models/o35.json"))); x = np.array(features(self.task, self.g.eid, self.cfg["grasp_id"])); z = (x - np.array(O["mu"])) / np.array(O["sd"])
            pf = float(np.mean([1 / (1 + np.exp(-(np.r_[z, 1.0] @ np.array(w)))) for w in O["heads"]["face"]["w"]])); ok = pf >= float(self.cfg.get("gate_p", 0.5)); self.events.append(dict(tick=self.tick, ev="gate", kind="o35", p_face=round(pf, 3), ok=bool(ok))); return bool(ok)
        return True

    def mode_label(self):
        return f"{self.stage}:{self.cur_mode}"

    # ------------------------------------------------------------------ main interface
    def observe(self, m, agg, modes, tick):
        """Called after every executed tick (also when the MPC acts): updates the mode estimate."""
        self.tick = tick
        if self.stage in ("IDLE", "DONE"):
            return
        touch = self._touching(m); self.touch_run = self.touch_run + 1 if touch else 0
        if touch:
            self.last_touch = tick
        fc = self._fixture_contacts(m); self.support_run = self.support_run + 1 if fc else 0
        th, com = self._tilt(m); self.tilt_peak = max(self.tilt_peak, th); F = self._tool_force(m)
        v = np.asarray(m["v"], float); slide_v = float(v @ self.u_dir); w = float(np.linalg.norm(m["w"]))
        if self.stage == "ROTATE":
            if fc and self.pivot_kind == "fixture":
                Rc, p, _ = self._pose(m); xb = Rc.inv().apply(np.mean([c["x"] for c in fc], 0) - p); self.piv_slip = max(self.piv_slip, float(np.linalg.norm(xb - self.pivot_body)))
            self.slide = float(self.u_dir @ (com - self.com_rot0)) - 0.0 if hasattr(self, "com_rot0") else 0.0
        if not touch:
            self.cur_mode = "no_contact"
        elif slide_v > 0.03 and w < 0.3:
            self.cur_mode = "sliding"
        elif w >= 0.3 and touch:
            self.cur_mode = "pivoting" if (fc or self.pivot_kind == "table_edge") else "rotating"
        elif F > self.cfg["F_band_N"][0]:
            self.cur_mode = "sticking"
        else:
            self.cur_mode = "light_contact"
        self.trace.append([tick, self.stage, round(F, 1), round(th, 1), round(slide_v, 3), int(touch), int(bool(fc)), self.cur_mode])

    def plan(self, m, agg, modes, tick, max_actions):
        """Returns (actions, source) or (None, None) to hand the tick to the MPC."""
        self.tick = tick; c = self.cfg
        if self.done or self.stage == "DONE":
            return None, None
        if self.stage == "IDLE":
            if getattr(self, "used_ticks", 0) >= c["skill_budget_ticks"]:
                return None, None
            if tick < int(c.get("start_after", 0)):                                 # fallback mode: the MPC runs first; the skill starts only after start_after ticks if a face change is still needed
                return None, None
            need = self.needs_face_change(m)
            if need is None or self.attempts >= c["max_attempts"] or max_actions - tick < c["min_ticks_left"]:
                return None, None
            if not self._setup(m, *need):
                return None, None
            if c.get("align") and self.support is None and self.boxes and self.attempts == 0 and not getattr(self, "aligned", False):
                Rc, p, com = self._pose(m); b = self.boxes[0]; cb = np.asarray(b["center"], float); h = np.asarray(b["half"], float); Rb = R.from_euler("z", float(b.get("yaw", 0.0))); d_l = Rb.inv().apply(com - cb); q_l = np.clip(d_l, -h, h); near_pt = cb + Rb.apply(q_l); dv = near_pt - com; dv[2] = 0.0
                if 0.02 < np.linalg.norm(dv) < c.get("align_dist_m", 0.35):
                    psi = float(np.arctan2(dv[1], dv[0]) - np.arctan2(self.u_dir[1], self.u_dir[0])); R_sub = R.from_euler("z", psi) * Rc; self.aligned = True; self.align_R = R_sub; self.align_t0 = tick
                    self.events.append(dict(tick=tick, ev="align_subgoal", yaw_deg=round(float(np.degrees(psi)), 1), fixture_dist=round(float(np.linalg.norm(dv)), 3))); self._set("ALIGN"); return None, ("subgoal", R_sub)
            if c.get("drive_only") and self.support is None:
                self.events.append(dict(tick=tick, ev="drive_only_no_blocker")); self.attempts = c["max_attempts"]; self._set("DONE"); return None, None
            if self.attempts == 0 and not self._gate_ok(m):
                self.events.append(dict(tick=tick, ev="gate_closed", gate=self.cfg.get("gate"))); self.attempts = c["max_attempts"]; self._set("DONE"); return None, None
            self.attempts += 1; self.recover = 0; self.tilt_peak = 0.0; self.piv_slip = 0.0; self.delta = 0.0; self.theta_des = 0.0; self.th_hist = []; self.stall = 0; self.rot_ticks = 0; self.turn_hold = None; self.nav_total = 0
            self._set("NAVIGATE"); self.nav_i = 0
            x_pre = self.p_c0 - self.u_dir * c["pre_offset_m"]; self.wps = [self._clamp_ws(self._tcp_for_tool_point(x_pre + [0, 0, c["above_m"]])), self._clamp_ws(self._tcp_for_tool_point(x_pre))]
            self.events.append(dict(tick=tick, ev="hold_orientation", rotvec_deg=np.degrees((self.R_hold * self._tcp(m)[1].inv()).as_rotvec()).round(1).tolist(), tool_reach=round(self.tool_reach, 3), wps=[w.round(3).tolist() for w in self.wps]))
            if self.beta_roll is None:
                return self._abort("unreachable_prepose")
        if self.stage == "ALIGN":                                                     # the MPC works on the yaw subgoal; re-enter the skill when aligned or after the bound
            Rc, p, com = self._pose(m); err = float(np.degrees(np.linalg.norm((self.align_R * Rc.inv()).as_rotvec()))); done_ = err < c.get("align_tol_deg", 20.0); timeout_ = tick - self.align_t0 > c.get("align_max_ticks", 150)
            if not (done_ or timeout_):
                return None, ("subgoal", self.align_R)
            self.events.append(dict(tick=tick, ev="align_end", err_deg=round(err, 1), reached=bool(done_))); self._set("IDLE")
            need = self.needs_face_change(m)
            if need is None or not self._setup(m, *need):
                return None, ("subgoal", None)
            if self.support is None:
                self.events.append(dict(tick=tick, ev="align_no_blocker")); self.attempts = c["max_attempts"]; self._set("DONE"); return None, ("subgoal", None)
            self.attempts += 1; self.recover = 0; self.tilt_peak = 0.0; self.piv_slip = 0.0; self.delta = 0.0; self.theta_des = 0.0; self.th_hist = []; self.stall = 0; self.rot_ticks = 0; self.nav_total = 0; self._set("NAVIGATE"); self.nav_i = 0
            x_pre = self.p_c0 - self.u_dir * c["pre_offset_m"]; self.wps = [self._tcp_for_tool_point(x_pre + [0, 0, c["above_m"]]), self._tcp_for_tool_point(x_pre)]
            if self.beta_roll is None:
                return self._abort("unreachable_prepose")
        self.used_ticks = getattr(self, "used_ticks", 0) + 1
        self.t_stage += 1; st = self.stage; tp, tR = self._tcp(m); F = self._tool_force(m); src = f"tip35:{st}"
        if st == "NAVIGATE":
            self.nav_total = getattr(self, "nav_total", 0) + 1
            if self.nav_total > c.get("nav_budget_ticks", 10**9):
                self.events.append(dict(tick=tick, ev="nav_budget", nav_total=self.nav_total, cand_i=self.cand_i)); return self._abort("navigate_timeout")
            rot_err = float(np.degrees(np.linalg.norm((self.R_hold * tR.inv()).as_rotvec())))
            if self.nav_i == 0 and rot_err > 8.0 and self.t_stage <= 60:
                Rc_, p_, _ = self._pose(m); Vw_ = p_ + Rc_.apply(self.V_b); dxy = float(np.min(np.linalg.norm((Vw_ - tp)[:, :2], axis=1)))
                z_safe = min(self.obj_top + self.tool_reach + 0.03, 0.36) if dxy < self.tool_reach + 0.02 else tp[2]   # phase 0: rise only when the turning tool could sweep the object (object within reach horizontally), capped at 0.36 m
                if tp[2] < z_safe - 0.01 and self.t_stage <= 30:
                    a = delta_action(tp, tR, np.array([tp[0], tp[1], z_safe]), tR, float(self.u.jaw_cmd), gain=1.0); a[3:6] = 0.0; self.turn_hold = None; return [a], src
                a = delta_action(tp, tR, tp, self.R_hold, float(self.u.jaw_cmd), gain=1.0); a[:3] = 0.0; return [a], src
            w = self.wps[self.nav_i]; tool_err = float(np.linalg.norm((w + self.R_hold.apply(self.p_t_tcp)) - self._tool_pt(m))); self.nav_hist.append(self._tool_pt(m))
            if len(self.nav_hist) > 10 and tool_err > 0.02 and np.linalg.norm(self.nav_hist[-1] - self.nav_hist[-11]) < 0.003:       # the delta-pose controller's IK holds still: locally unreachable orientation
                self.cand_i += 1; self.nav_hist = []
                if self.cand_i < len(self.cands):
                    b_, r_, Rh = self.cands[self.cand_i]; self.R_hold = Rh; self.beta_roll = (b_, r_); x_pre = self.p_c0 - self.u_dir * c["pre_offset_m"]; self.wps = [self._tcp_for_tool_point(x_pre + [0, 0, c["above_m"]]), self._tcp_for_tool_point(x_pre)]; self.nav_i = 0; self.t_stage = 0
                    self.events.append(dict(tick=tick, ev="nav_switch_orientation", to=[b_, r_], tool_err=round(tool_err, 3))); a = delta_action(tp, tR, tp, self.R_hold, float(self.u.jaw_cmd), gain=1.0); a[:3] = 0.0; return [a], src
                self.events.append(dict(tick=tick, ev="nav_miss", tool_err=round(tool_err, 3), rot_err=round(rot_err, 1), stalled=True)); return self._abort("navigate_stalled")
            if self.t_stage % 10 == 0:
                self.events.append(dict(tick=tick, ev="nav", i=self.nav_i, tool_err=round(tool_err, 3), rot_err=round(rot_err, 1), tool_pt=self._tool_pt(m).round(3).tolist()))
            if tool_err < 0.012 or self.t_stage > c["nav_max_ticks"] // 2 * (self.nav_i + 1) + 40:
                if tool_err > 0.03 and self.nav_i == len(self.wps) - 1:
                    self.events.append(dict(tick=tick, ev="nav_miss", tool_err=round(tool_err, 3), rot_err=round(rot_err, 1))); return self._abort("navigate_failed")
                self.nav_i += 1
                if self.nav_i >= len(self.wps):
                    self._set("SEEK"); self.seek_x0 = tp.copy(); return [self._act_toward(m, tp + self.u_dir * c["seek_step"] * POS_STEP, c["seek_step"])], src
            if self.t_stage > c["nav_max_ticks"] + 40:
                return self._abort("navigate_timeout")
            return [self._act_toward(m, self.wps[min(self.nav_i, len(self.wps) - 1)], 0.8 if self.nav_i == 0 else 0.5)], src
        if st == "SEEK":
            if self.touch_run >= 2 or (self.touch_run >= 1 and F >= 1.0):
                if self.support is not None:
                    self._set("DRIVE"); self.drive_x0 = tp.copy()
                else:
                    return self._start_rotate(m, src)
            elif self.t_stage > c["seek_max_ticks"] or np.linalg.norm(tp - self.seek_x0) > c["seek_max_m"]:
                Rc_, p_, _ = self._pose(m); Vw_ = p_ + Rc_.apply(self.V_b); x_t_ = self._tool_pt(m); d_ = np.linalg.norm(Vw_ - x_t_, axis=1)
                self.events.append(dict(tick=tick, ev="seek_miss", rot_err=round(float(np.degrees(np.linalg.norm((self.R_hold * tR.inv()).as_rotvec()))), 1), tool_pt=x_t_.round(3).tolist(), nearest_obj_vertex=Vw_[int(np.argmin(d_))].round(3).tolist(), dist=round(float(d_.min()), 3), travel=round(float(np.linalg.norm(tp - self.seek_x0)), 3), F=round(F, 2)))
                if self.recover < c["max_recover"]:
                    self.recover += 1; self.events.append(dict(tick=tick, ev="recover", kind="seek_lower")); self.p_c0 = self.p_c0 - [0, 0, 0.012]; self.wps = [self._tcp_for_tool_point(self.p_c0 - self.u_dir * c["pre_offset_m"])]; self.nav_i = 0; self._set("NAVIGATE"); return [self._act_toward(m, self.wps[0], 0.6)], src
                return self._abort("no_tool_contact")
            else:
                return [self._act_toward(m, tp + self.u_dir * POS_STEP, c["seek_step"])], src
        if st == "DRIVE":
            if self.support_run >= c["support_dwell"]:
                return self._verify_pivot(m, src)
            if F > c["F_abort_N"]:
                return self._abort("excessive_force_drive")
            if self.t_stage > c["drive_max_ticks"] or np.linalg.norm(tp - self.drive_x0) > c["drive_max_m"]:
                self.events.append(dict(tick=tick, ev="support_not_reached", travel=round(float(np.linalg.norm(tp - self.drive_x0)), 3))); self.support = None; self.pivot_kind = "table_edge"; return self._start_rotate(m, src)
            if self.touch_run == 0 and tick - self.last_touch > c["loss_ticks"]:
                return self._recover_contact(m, src)
            step = c["drive_step"] * float(np.clip(1.0 - (F - c["F_target_N"]) / c["F_target_N"], -0.5, 1.0)); return [self._act_toward(m, tp + self.u_dir * np.sign(step) * POS_STEP, abs(step) + 1e-6)], src
        if st == "ROTATE":
            return self._rotate(m, F, src)
        if st == "RECOVER":
            if self.touch_run >= 2 or (self.touch_run >= 1 and F >= 0.5):
                return self._start_rotate(m, src) if self.rec_to == "ROTATE" else self._set_and(self.rec_to, m, src)
            if self.t_stage > 30:
                return self._abort("recovery_failed")
            Rc, p, _ = self._pose(m); x_c = p + Rc.apply(self.p_c_body); x_t = self._tcp_for_tool_point(x_c - self.u_dir * 0.004)
            if np.linalg.norm(x_t - tp) < 0.008:
                x_t = tp + self.u_dir * 0.01
            return [self._act_toward(m, x_t, 0.3)], src
        if st == "RELEASE":
            if self.t_stage <= 3:
                return [self._act_toward(m, tp + self.u_dir * 0.02, 0.3)], src                  # push-over: follow the falling object 3 ticks (gently)
            tgt = self.release_x0 + (-self.u_dir) * 0.05 + [0, 0, 0.03]
            if self.t_stage >= c["release_ticks"]:
                self._set("SETTLE")
            return [self._act_toward(m, tgt, 0.5)], src
        if st == "SETTLE":
            if self.t_stage >= c["settle_ticks"] or (self.t_stage > 6 and float(np.linalg.norm(m["v"])) < 0.01 and float(np.linalg.norm(m["w"])) < 0.1):
                return self._finish(m, src)
            return [np.array([0, 0, 0, 0, 0, 0, float(self.u.jaw_cmd)], np.float32)], src
        return None, None

    def _set_and(self, stage, m, src):
        self._set(stage); tp, _ = self._tcp(m); return [self._act_toward(m, tp, 0.0)], src

    def _verify_pivot(self, m, src):
        fc = self._fixture_contacts(m); Rc, p, com = self._pose(m); xs = np.array([c["x"] for c in fc]); x_c = xs[int(np.argmin(xs[:, 2]))]; Vw = p + Rc.apply(self.V_b); zmin = float(Vw[:, 2].min())
        x_piv = np.array([x_c[0], x_c[1], zmin]); ok = (x_c[2] < self.p_c0[2] - 0.01) and (float(self.u_dir @ (x_c - com)) > 0.0)      # the blocker must act below the push point (torque arm >= 1 cm) and on the fall side
        self.events.append(dict(tick=self.tick, ev="verify_pivot", ok=bool(ok), pivot=x_piv.round(3).tolist(), contact=x_c.round(3).tolist(), com=com.round(3).tolist(), n_contacts=len(fc)))
        if not ok:
            self.support = None; self.pivot_kind = "table_edge"; return self._start_rotate(m, src)
        self.pivot = x_piv.copy(); self.pivot_body = Rc.inv().apply(x_piv - p); self.pivot_kind = "fixture"
        if self.cfg.get("drive_only"):
            self.outcome = dict(ok=True, support_established=True, reason="handback_after_support", tilt_peak=round(self.tilt_peak, 1), pivot_kind="fixture", ticks=self.tick); self.events.append(dict(tick=self.tick, ev="outcome", **self.outcome)); self._set("DONE"); return None, None
        return self._start_rotate(m, src)

    def _start_rotate(self, m, src):
        Rc, p, com = self._pose(m); self.theta0 = Rc; self.com_rot0 = com.copy(); self.p_c0 = p + Rc.apply(self.p_c_body); self.delta = 0.0; self.theta_des = 0.0; self.th_hist = []; self.stall = 0; self.rot_ticks = 0; self.F_star = float(self.cfg["F_target_N"])
        if self.pivot_kind == "table_edge":
            Vw = p + Rc.apply(self.V_b); zmin = Vw[:, 2].min(); bottom = Vw[Vw[:, 2] <= zmin + 0.006]; self.pivot = bottom[int(np.argmax(bottom @ self.u_dir))].copy(); self.pivot_body = Rc.inv().apply(self.pivot - p)
        self.events.append(dict(tick=self.tick, ev="rotate_start", pivot_kind=self.pivot_kind, pivot=self.pivot.round(3).tolist())); self._set("ROTATE"); return self._rotate(m, self._tool_force(m), src)

    def _rotate(self, m, F, src):
        c = self.cfg; th, com = self._tilt(m); self.rot_ticks += 1; self.th_hist.append(th); tp, tR = self._tcp(m)
        hcom = float(self.u_dir @ (com - self.pivot))
        near_bal = hcom > -0.008 and th > 25.0 and len(self.th_hist) > c["balance_stuck_ticks"] and (self.th_hist[-1] - self.th_hist[-1 - c["balance_stuck_ticks"]]) < 0.5
        if near_bal:
            self.events.append(dict(tick=self.tick, ev="release", tilt=round(th, 1), hcom=round(hcom, 4), by="stuck near balance: push-over")); self.release_x0 = tp.copy(); self._set("RELEASE"); return [self._act_toward(m, tp + self.u_dir * 0.02, 0.5)], src
        if hcom > c["release_margin_m"] and th > 5.0:
            self.events.append(dict(tick=self.tick, ev="release", tilt=round(th, 1), hcom=round(hcom, 4))); self.release_x0 = tp.copy(); self._set("RELEASE"); return [self._act_toward(m, tp + (-self.u_dir) * 0.02 + [0, 0, 0.01], 0.5)], src
        if F > c["F_abort_N"]:
            return self._abort("excessive_force_rotate")
        if self.touch_run == 0 and self.tick - self.last_touch > c["loss_ticks"]:
            if th >= c.get("fall_deg", 20.0):
                self.events.append(dict(tick=self.tick, ev="release", tilt=round(th, 1), hcom=round(hcom, 4), by="contact loss after tilt (object falling)")); self.release_x0 = tp.copy(); self._set("RELEASE"); return [self._act_toward(m, tp + (-self.u_dir) * 0.02 + [0, 0, 0.01], 0.5)], src
            return self._recover_contact(m, src)
        if abs(self.slide) > c["slide_abort_m"] and th < 10.0:
            return self._abort("support_sliding")
        if self.rot_ticks > c["rot_max_ticks"]:
            return self._abort("rotate_timeout")
        lagging = len(self.th_hist) > c["lag_ticks"] and (self.th_hist[-1] - self.th_hist[-1 - c["lag_ticks"]]) < c["lag_deg"]
        if self.open_loop:
            self.theta_des = min(self.theta_des + 0.8, self.ang_needed + 20.0)
        elif lagging and F > c["F_band_N"][0]:
            self.stall += 1
            if self.stall % 5 == 0:                                              # the object lags under the current force: raise the force target (bounded) before declaring a stall
                self.F_star = min(self.F_star + c["F_step_N"], c["F_max_N"]); self.events.append(dict(tick=self.tick, ev="force_up", F_star=self.F_star, tilt=round(th, 1), F=round(F, 1)))
            if self.stall > c["stall_ticks"] and self.F_star >= c["F_max_N"]:
                return self._recover_contact(m, src, kind="stall")
        else:
            self.stall = 0; self.theta_des = max(self.theta_des, min(th + c["lead_deg"], th + c["lead_deg"]))
        self.delta = float(np.clip(self.delta + c["delta_gain_m_per_N"] * (self.F_star - F), c["delta_min"], c["delta_max"]))
        Rt = rot_about(self.axis, np.radians(self.theta_des)); x_t = self.pivot + Rt.apply(self.p_c0 - self.pivot + self.u_dir * self.delta)
        x_tcp = self._tcp_for_tool_point(x_t); act = self._act_toward(m, x_tcp, c["rot_step"])
        tp_err = float(np.linalg.norm(x_t - self._tool_pt(m)))
        if self.trace and self.rot_ticks % 10 == 0:
            self.events.append(dict(tick=self.tick, ev="rot", tilt=round(th, 1), des=round(self.theta_des, 1), F=round(F, 1), delta=round(self.delta * 1000, 1), hcom=round(hcom, 4), mode=self.cur_mode, slide=round(self.slide, 3), tool_err=round(tp_err, 4), rot_err=round(float(np.degrees(np.linalg.norm((self.R_hold * tR.inv()).as_rotvec()))), 1), act=np.round(act[:6], 2).tolist(), robot_env=self._robot_env_contacts()))
        return [act], src

    def _recover_contact(self, m, src, kind="loss"):
        c = self.cfg
        if self.recover >= c["max_recover"]:
            return self._abort(f"contact_lost_unrecovered" if kind == "loss" else "stalled_unrecovered")
        self.recover += 1; self.events.append(dict(tick=self.tick, ev="recover", kind=kind, stage=self.stage)); self.rec_to = "ROTATE" if self.stage == "ROTATE" else "DRIVE"; self.stall = 0; self._set("RECOVER")
        tp, _ = self._tcp(m); return [self._act_toward(m, tp - self.u_dir * 0.015 + [0, 0, 0.005], 0.5)], src

    def _abort(self, reason):
        self.events.append(dict(tick=self.tick, ev="abort", reason=reason, stage=self.stage)); self.outcome = dict(ok=False, reason=reason, tilt_peak=round(self.tilt_peak, 1))
        final = self.attempts >= self.cfg["max_attempts"] or reason in ("rotate_timeout", "stalled_unrecovered") or (self.cfg.get("final_nav_abort") and reason in ("navigate_timeout", "navigate_failed", "navigate_stalled", "unreachable_prepose", "no_tool_contact")) or getattr(self, "used_ticks", 0) >= self.cfg["skill_budget_ticks"]   # no second attempt after a stall: hand the remaining budget to the MPC
        self._set("DONE" if final else "IDLE"); return None, None

    def _finish(self, m, src):
        Rc, p, com = self._pose(m); g0 = self.theta0.inv().apply([0, 0, -1.0]); g1 = Rc.inv().apply([0, 0, -1.0]); changed = float(np.degrees(np.arccos(np.clip(g0 @ g1, -1, 1)))) > 25.0
        need = self.needs_face_change(m); self.outcome = dict(ok=bool(changed), face_changed=bool(changed), goal_face_ok=need is None, tilt_peak=round(self.tilt_peak, 1), fell_back=bool(self.tilt_peak > 30.0 and not changed), pivot_kind=self.pivot_kind, pivot_slip_mm=round(1000 * self.piv_slip, 1), recoveries=self.recover, ticks=self.tick)
        self.events.append(dict(tick=self.tick, ev="outcome", **self.outcome)); self._set("DONE" if (changed or self.attempts >= self.cfg["max_attempts"]) else "IDLE"); return None, None

    def summary(self):
        return dict(attempts=self.attempts, outcome=self.outcome, events=self.events[-60:], n_trace=len(self.trace), trace=self.trace[::5][:200], support=self.support, pivot_kind=getattr(self, "pivot_kind", None))
