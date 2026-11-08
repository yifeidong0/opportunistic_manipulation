"""Generic contact-screw primitive (Phase 2.2): ONE parametrised primitive instead of named families.

theta (all in the object body frame, so a record transfers across object poses and effectors):
  s      contact point on the object surface (any hull sample: top, sides, near edges)
  a      approach direction into the object (surface inward normal tilted by up to ~45 deg)
  v      post-contact linear motion direction (mix of "into the object" and a tangential direction, may have a vertical part)
  L      motion length (m), delta: contact depth along a (m), ms: speed cap (normalised command per tick)
  w, phi angular motion axis (body frame) and angle (rad) applied to the effector during the motion (0 = none)
  v2, L2 optional second leg (direction, length)   psi: effector roll about the approach axis   face: effector face name (hint only)
Pushes, presses, drags over edges, pivots, sweeps and fixture pushes are all points of this space; their EFFECT is measured, never
declared. Kinematic screening (workspace, table / fixture clearance) is the only filter. Expected outcomes for scoring come from the
effect library's kNN prediction (play) or from retrieved records (planning), not from hand templates."""
from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import wxyz_to_R
from opportunistic_play.envs.robot_controller import body_clearance, in_workspace, waypoint_actions
from opportunistic_play.play.candidate_generator import CandidateGenerator

STANDOFF = 0.025
TABLE_MARGIN = 0.003


def _perp(a, rng):
    t = np.cross(a, rng.normal(size=3)); n = np.linalg.norm(t)
    return t / n if n > 1e-9 else np.cross(a, [1.0, 0, 0]) / np.linalg.norm(np.cross(a, [1.0, 0, 0]))


class GenericContactGenerator(CandidateGenerator):
    FAMILY = "screw"

    def __init__(self, geometry, obj, horizon=6, step=None, rng=None, lib=None, cfg=None):
        super().__init__(geometry, obj, horizon=horizon, step=step, rng=rng)
        self.lib = lib; self.cfg = dict(dict(p_elite=0.25, p_transfer=0.25, perturb=0.25, p_fixture=0.0), **(cfg or {})); self._fix_bias = None
        self.effector = geometry.eid
        self.shape = (float(geometry.protrusion), float(np.linalg.norm(geometry.body[:, :2], axis=1).max()) if len(geometry.body) else 0.02)
        self.goal_mode = False
        self.env_contact_normal = None                      # measured object->environment contact normal (set by the collector / planner each tick)

    # ------------------------------------------------------------------ theta sampling
    def sample_theta(self, m, rng=None) -> dict:
        rng = rng or self.rng; Rc = wxyz_to_R(m["q"])
        if self.step is not None and float(self.cfg.get("p_wedge", 0.0)) > 0 and rng.random() < float(self.cfg["p_wedge"]):   # Phase 2.15: environment-constraint tipping family (opt-in)
            from opportunistic_play.play.wedge215 import wedge_theta
            th = wedge_theta(self, m, rng)
            if th is not None:
                return th
        P, N = self.obj.surface_p, self.obj.surface_n
        up = (Rc.apply(N))[:, 2]
        ok = np.where(up > -0.5)[0]                                   # faces reachable from above / the sides
        i = int(rng.choice(ok)) if len(ok) else int(rng.integers(len(P)))
        # fixture-aware proposal bias (Phase 2.3 gate 1b): when a fixture is within reach, part of the samples use the measured
        # constraint direction: contact points on the side of the object facing AWAY from the fixture or on the top, with the
        # post-contact motion into / along the fixture direction (pushes the object against or along the constraint). Reads scene geometry only.
        fix_d, fix_dist = self._step_dir(np.asarray(m["p"], float)) if self.step is not None else (None, None)
        self._fix_bias = None
        if fix_d is not None and fix_dist is not None and fix_dist < 0.12 and rng.random() < self.cfg.get("p_fixture", 0.0):
            Nw = Rc.apply(N); away = (Nw @ fix_d) < -0.6; top = Nw[:, 2] > 0.7
            cand = np.where((away | top) & (up > -0.5))[0]
            if len(cand):
                i = int(rng.choice(cand)); self._fix_bias = fix_d
        s_b, n_b = P[i], N[i]
        beta = float(rng.uniform(0.0, 0.8)) if rng.random() < 0.7 else 0.0
        a_b = R.from_rotvec(beta * _perp(n_b, rng)).apply(-n_b)
        alpha = float(rng.uniform(0.0, 1.0)); t_b = _perp(a_b, rng)
        u = rng.random()
        if self._fix_bias is not None:                                # motion toward the fixture (into the constraint) or along its face
            d = np.asarray(self._fix_bias, float); side = np.cross(d, [0, 0, 1.0]) * rng.choice([-1, 1])
            t_w = d if rng.random() < 0.7 else side; t_w = t_w + np.array([0, 0, float(rng.uniform(-0.6, 0.0))]) * (rng.random() < 0.5); t_b = Rc.inv().apply(t_w / np.linalg.norm(t_w)); u = 2.0
        if u < 0.4:                                                   # lateral motion (world-horizontal) -> pushes, sweeps, pivots
            t_w = Rc.apply(t_b); t_w[2] = 0.0
            if np.linalg.norm(t_w) > 1e-6:
                t_b = Rc.inv().apply(t_w / np.linalg.norm(t_w))
        elif u < 0.7:                                                 # downward component -> drags over an edge, presses that tip
            t_w = Rc.apply(t_b); t_w[2] = -abs(t_w[2]) - float(rng.uniform(0.3, 1.0)); t_b = Rc.inv().apply(t_w / np.linalg.norm(t_w))
        v_b = alpha * a_b + (1.0 - alpha) * t_b; v_b /= max(np.linalg.norm(v_b), 1e-9)
        L = float(rng.uniform(0.02, self._L_max())); delta = float(rng.uniform(0.003, 0.03)); ms = float(rng.choice(self.cfg.get("ms_choices", [0.3, 0.6, 1.0])))
        if rng.random() < 0.4:
            w_b = Rc.inv().apply([0, 0, 1.0]) if rng.random() < 0.5 else _perp(a_b, rng); phi = float(rng.uniform(0.15, 0.6) * rng.choice([-1, 1]))
        else:
            w_b = np.array([0, 0, 1.0]); phi = 0.0
        v2 = None; L2 = 0.0; leg2 = "none"
        r2 = rng.random()
        if r2 < 0.2:                                                  # continue with a bent direction
            t2 = _perp(a_b, rng); v2 = (0.5 * v_b + 0.5 * t2); v2 /= np.linalg.norm(v2); L2 = float(rng.uniform(0.02, 0.08)); leg2 = "continue"
        elif r2 < 0.35:                                               # maintain: keep moving along the environment-contact normal measured at planning time (filled in instantiate)
            leg2 = "maintain"; L2 = float(rng.uniform(0.02, 0.06))
        elif r2 < 0.5:                                                # release and re-contact at another surface point (filled in instantiate)
            leg2 = "recontact"; L2 = float(rng.uniform(0.02, 0.08))
        return dict(s=s_b, a=a_b, v=v_b, L=L, delta=delta, ms=ms, w=w_b, phi=phi, v2=v2, L2=L2, leg2=leg2, s2=None, psi=float(rng.uniform(-np.pi, np.pi)), face=None)

    def _L_max(self):
        """Push length range follows the object's size (a long lever needs a long push to pass its tipping point); the cube-sized default stays 12 cm."""
        return float(np.clip(self.cfg["L_rel"] * self.obj.size, 0.12, 0.26)) if self.cfg.get("L_rel") else 0.12

    def perturb_theta(self, th: dict, scale: float, rng=None) -> dict:
        rng = rng or self.rng; out = dict(th)
        def unit(x):
            x = np.asarray(x, float); return x / max(np.linalg.norm(x), 1e-9)
        out["s"] = np.asarray(th["s"], float) + rng.normal(0, 0.15 * scale * self.obj.size, 3)
        # snap back onto the surface
        j = int(np.argmin(np.linalg.norm(self.obj.surface_p - out["s"], axis=1))); out["s"] = self.obj.surface_p[j]
        out["a"] = unit(np.asarray(th["a"], float) + rng.normal(0, 0.5 * scale, 3)); out["v"] = unit(np.asarray(th["v"], float) + rng.normal(0, 0.5 * scale, 3))
        out["L"] = float(np.clip(th["L"] * np.exp(rng.normal(0, 0.4 * scale)), 0.01, max(0.15, self._L_max()))); out["delta"] = float(np.clip(th["delta"] * np.exp(rng.normal(0, 0.4 * scale)), 0.002, 0.04))
        out["phi"] = float(np.clip(th["phi"] + rng.normal(0, 0.3 * scale), -0.8, 0.8)); out["w"] = unit(np.asarray(th["w"], float) + rng.normal(0, 0.3 * scale, 3))
        out["psi"] = float(th.get("psi", 0.0) + rng.normal(0, 0.6 * scale))
        if th.get("v2") is not None:
            out["v2"] = unit(np.asarray(th["v2"], float) + rng.normal(0, 0.5 * scale, 3)); out["L2"] = float(np.clip(th["L2"] * np.exp(rng.normal(0, 0.4 * scale)), 0.01, 0.12))
        return out

    # ------------------------------------------------------------------ instantiation at the current pose with this effector
    def _z_floor(self, Rt):
        return TABLE_MARGIN - float(Rt.apply(self.g.body)[:, 2].min()) + 0.0

    def instantiate(self, m, th: dict, source: str = "random", pred=None, meta_extra=None):
        Rc = wxyz_to_R(m["q"]); p_c = np.asarray(m["p"], float)
        if th.get("wedge"):
            source = "wedge_" + str(th["wedge"])                               # Phase 2.15: the family label follows the theta, whoever drew it
        if hasattr(self.obj, "world_vertices"):
            self._z_top = float(self.obj.world_vertices(Rc, p_c)[:, 2].max())
            if self.cfg.get("direct_nav", False):
                self._obj_pose = (Rc, p_c)
        s_w = Rc.apply(np.asarray(th["s"], float)) + p_c; a_w = Rc.apply(np.asarray(th["a"], float)); v_w = Rc.apply(np.asarray(th["v"], float))
        if a_w[2] > 0.45:
            return None                                                   # approaching upward from below the object is not reachable
        tcp_p, tcp_R = m["tcp_p"], wxyz_to_R(m["tcp_q"])
        faces = list(self.g.faces); self.rng.shuffle(faces)
        if th.get("face"):
            faces.sort(key=lambda f: f["name"] != th["face"])
        pre = None
        least = bool(self.cfg.get("min_turn", False)) and not th.get("face")   # the roll about the approach axis does not change the contact point: take the one the tool reaches with the least turning
        for f in faces:
            opts = []
            for psi in ([th["psi"] + 2 * np.pi * i / 12 for i in range(12)] if least else (th["psi"], th["psi"] + np.pi / 2, th["psi"] - np.pi / 2, th["psi"] + np.pi)):
                p0, R0 = self.g.tcp_from_face(f, s_w - STANDOFF * a_w, a_w, psi)
                if R0.apply([0, 0, 1.0])[2] > -0.7:
                    continue                                              # the held tool points downward within ~45 deg: orientations the arm reaches (diagnostic: side faces at 55-60 deg tilt never reached)
                zf = self._z_floor(R0)
                if p0[2] < zf - 0.004 or not in_workspace(p0):
                    continue
                if body_clearance(self.g.body, p0, R0, self.step) < -0.002:
                    continue
                opts.append((p0, R0, f, psi))
                if not least:
                    break
            if opts:
                pre = min(opts, key=lambda o: (o[1] * tcp_R.inv()).magnitude()); break
        if pre is None:
            return None
        pre_p, Rt, face, psi = pre
        zf = self._z_floor(Rt)
        delta = (min(th["delta"], 0.008) if a_w[2] < -0.7 else th["delta"]) * float(self.cfg.get("delta_scale", 1.0))   # pressing down into a supported object only loads the arm
        ms_scale = float(self.cfg.get("speed_scale", 1.0))
        con_p = pre_p + (STANDOFF + delta) * a_w; con_p[2] = max(con_p[2], zf)
        R1 = R.from_rotvec(th["phi"] * Rc.apply(np.asarray(th["w"], float))) * Rt if th["phi"] else Rt
        end1 = con_p + th["L"] * v_w; end1[2] = max(end1[2], self._z_floor(R1))
        wps = self._navigate(tcp_p, tcp_R, pre_p, Rt) + [(pre_p, Rt), (con_p, Rt, (0.5, 0.5, 0.25)), (end1, R1, min(1.0, th["ms"] * ms_scale))]
        leg2 = th.get("leg2", "continue" if th.get("v2") is not None else "none"); n_core = 3
        if th.get("arc"):                                                     # rotation-following contact: replace the straight leg by the rigid arc of the contact point
            from opportunistic_play.play.arc import arc_points
            q_w = Rc.apply(np.asarray(th["arc"]["q"], float)) + p_c; u_w = Rc.apply(np.asarray(th["arc"]["u"], float)); Phi = float(th["arc"]["Phi"])
            wps = wps[:-1]
            if self.cfg.get("arc_tip", False):                                 # Phase 3.3 fix (flag): rotate the tool's CONTACT point about the pivot, not the TCP (they differ by the tool offset, 10-20 cm for a held tool)
                d_ = Rt.apply(np.asarray(face["p"], float)); pts = [np.asarray(x, float) - d_ for x in arc_points(con_p + d_, q_w, u_w, Phi)]
            else:
                pts = arc_points(con_p, q_w, u_w, Phi)
            for pt in pts:
                pt = np.array(pt, float); pt[2] = max(pt[2], zf); wps.append((pt, Rt, min(1.0, th["ms"] * ms_scale)))
            n_core = 2 + len(pts); leg2 = "none"
        if leg2 == "continue" and th.get("v2") is not None and th.get("L2", 0) > 0:
            v2_w = Rc.apply(np.asarray(th["v2"], float)); end2 = end1 + th["L2"] * v2_w; end2[2] = max(end2[2], self._z_floor(R1))
            wps.append((end2, R1, th["ms"])); n_core = 4
        elif leg2 == "maintain" and th.get("L2", 0) > 0:
            # keep the object pressed against whatever environment it touches: push along the measured object->environment contact normal
            # (from the current contact measurement if available, else along the first leg); reads contacts, never fixture geometry
            n_env = self.env_contact_normal
            d2 = -np.asarray(n_env, float) if n_env is not None else v_w
            d2 = d2 - np.array([0, 0, min(0.0, d2[2])]) * 0.5; d2 /= max(np.linalg.norm(d2), 1e-9)
            end2 = end1 + th["L2"] * d2; end2[2] = max(end2[2], self._z_floor(R1)); wps.append((end2, R1, min(th["ms"], 0.5))); n_core = 4
            th = dict(th, v2=Rc.inv().apply(d2))
        elif leg2 == "recontact" and th.get("L2", 0) > 0:
            # release and re-establish contact at another surface point, then push along the first leg's direction
            P, N = self.obj.surface_p, self.obj.surface_n
            if th.get("s2") is None:
                ok = np.where((Rc.apply(N))[:, 2] > -0.5)[0]; j = int(self.rng.choice(ok)) if len(ok) else 0; th = dict(th, s2=P[j])
            s2_w = Rc.apply(np.asarray(th["s2"], float)) + p_c; n2_w = Rc.apply(N[int(np.argmin(np.linalg.norm(P - np.asarray(th["s2"], float), axis=1)))])
            lift = end1.copy(); lift[2] = max(lift[2], s2_w[2]) + 0.04
            pre2 = s2_w + STANDOFF * n2_w; pre2[2] = max(pre2[2], self._z_floor(R1)); con2 = s2_w - min(th["delta"], 0.012) * n2_w; con2[2] = max(con2[2], self._z_floor(R1))
            end2 = con2 + th["L2"] * v_w; end2[2] = max(end2[2], self._z_floor(R1))
            above2 = pre2.copy(); above2[2] = lift[2]
            wps += [(lift, R1), (above2, R1), (pre2, R1), (con2, R1, (0.5, 0.5, 0.25)), (end2, R1, th["ms"])]; n_core = 8
        g_ = self._gentle(Rc, p_c)
        if g_ < 1.0:
            wps = [(w[0], w[1], (tuple(x * g_ for x in w[2]) if isinstance(w[2], tuple) else w[2] * g_)) if len(w) > 2 else w for w in wps]
        for wp in wps:
            if not in_workspace(wp[0]):
                return None
        n_nav = len(wps) - n_core
        acts = waypoint_actions(tcp_p, tcp_R, wps, self.H, self._jaw(), gain=1.0)
        th = dict(th, face=face["name"], psi=float(psi))
        expected = dict(kind="none")
        if pred is not None:
            expected = dict(kind="effect", rotvec_b=np.asarray(pred["rotvec_b"]).tolist(), dp_b=np.asarray(pred.get("dp_b", np.zeros(3))).tolist(), p_env=float(pred["p_env"]), p_flip=float(pred["p_flip"]), p_move=float(pred["p_move"]), novelty=float(pred["novelty"]), force=float(pred.get("force", 0.0)), p_unsafe=float(pred.get("p_unsafe", 0.0)))
        patch = self.obj.patch_index(np.asarray(th["s"], float))
        meta = dict(theta=th, source=source, navigation=n_nav > 0, n_nav=n_nav, touch_k=n_nav + 1, dist=float(np.linalg.norm(pre_p - tcp_p)), leg2=leg2, **(meta_extra or {}))
        return self._finish(acts, self.FAMILY, tcp_p, tcp_R, target_patch=patch, wps=wps, until="done", expected=expected, meta=meta, tol=0.004)

    def _gentle(self, Rc, p_c):
        """Speed factor for the contact legs. A body that can roll keeps the tool's speed after a touch, so it is touched slowly. Rolling test from the hull in the measured pose: tilt it 20 deg in eight directions; if the COM rises less than 15 % of the half height in some direction, little holds it there. 1 when every direction resists."""
        g = float(self.cfg.get("gentle", 1.0))
        if g >= 1.0:
            return 1.0
        key = tuple(np.round(Rc.as_quat(), 2))
        if getattr(self, "_roll_key", None) != key:
            W = self.obj.world_vertices(Rc, np.zeros(3)) - Rc.apply(np.asarray(self.obj.hull.center_mass, float)); h0 = -W[:, 2].min(); self._roll_key = key
            self._roll = min(-R.from_rotvec(np.radians(20.0) * np.array([np.cos(a), np.sin(a), 0.0])).apply(W)[:, 2].min() - h0 for a in np.arange(8) * np.pi / 4) / max(0.5 * float(np.ptp(W[:, 2])), 1e-6)
        return g if self._roll < 0.15 else 1.0

    # ------------------------------------------------------------------ batches
    def _g_b(self, m):
        return wxyz_to_R(m["q"]).inv().apply([0, 0, -1.0])

    def propose(self, m, agg, archive, K: int, family_probs: dict | None = None) -> list:
        """Play proposals: random theta, perturbed rare-effect records of this effector, records transferred from other effectors;
        a few retract / random-action candidates keep the mixture generic. family_probs is ignored (no families)."""
        out = []; tries = 0; lib = self.lib; g_b = self._g_b(m)
        pe, pt, pert = self.cfg["p_elite"], self.cfg["p_transfer"], self.cfg["perturb"]
        while len(out) < K and tries < 4 * K:
            tries += 1; u = self.rng.random(); c = None
            if u < 0.04:
                c = self.retract(m)
            elif u < 0.07:
                c = self.random(m)
            else:
                src = "random"; th = None
                if lib is not None and len(lib) >= 8:
                    r = self.rng.random()
                    if r < pe:
                        recs = lib.rare_records(self.effector, 1, self.rng, same_eff=True)
                        if recs:
                            th = self.perturb_theta(self._theta_from_record(recs[0]), pert); src = "elite"
                    elif r < pe + pt:
                        recs = lib.rare_records(self.effector, 1, self.rng, same_eff=False)
                        if recs:
                            th = self.perturb_theta(self._theta_from_record(recs[0]), pert); src = "transfer"
                if self.rng.random() < self.cfg.get("p_arc", 0.0):
                    th_a = self.arc_theta(m)
                    if th_a is not None:
                        th = th_a; src = "arc"
                if th is None:
                    th = self.sample_theta(m)
                pred = lib.predict(th, g_b, self.shape, self.effector) if lib is not None and src != "arc" else None
                c = self.instantiate(m, th, source=src, pred=pred)
            if c is not None:
                out.append(c)
        return out

    def arc_theta(self, m, rng=None):
        """A rotation-following contact for a random rotation (goal-free): half about the vertical, half about a random horizontal axis."""
        from opportunistic_play.play.arc import arc_theta, contacts, pivot_for, rising_push
        rng = rng or self.rng; Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); az = rng.uniform(-np.pi, np.pi)
        if rng.random() < self.cfg.get("p_rise", 0.0):                         # goal-free rising push along a random horizontal direction
            T = rising_push(self.obj, Rc, p, np.array([np.cos(az), np.sin(az), 0.0]), rng, n=1)
            if T:
                return T[0]
        u = np.array([0, 0, rng.choice([-1.0, 1.0])]) if rng.random() < 0.5 else np.array([np.cos(az), np.sin(az), 0.0]); q = pivot_for(self.obj, Rc, p, u, step=self.step)
        idx, Vh = contacts(self.obj, Rc, p, q, u, rng, n=1)
        return arc_theta(self.obj, Rc, p, q, u, float(np.radians(rng.uniform(20, 110))), idx[0], Vh, rng) if idx else None

    def propose_goal(self, m, agg, lib, K: int, R_goal: R, frac_retrieval=0.5, frac_random=0.3, exclude=(), env_now=None, frac_opt=0.0, n_pool=300, flip_boost=False, frac_moment=0.0, per_bin=0, fix_rel=None, brace_dir=None, frac_brace=0.0) -> list:
        """Planning proposals: goal-directed retrieval from the effect library (re-instantiated at the current pose, lightly perturbed
        copies), plus random theta for exploration. Every candidate carries the kNN-predicted effect as its expected outcome."""
        Rc = wxyz_to_R(m["q"]); g_b = self._g_b(m); out = []
        n_mom = 0
        if frac_moment > 0:                                               # geometry-derived lever-arm proposals when the goal needs a face change
            for th in self.moment_thetas(m, R_goal, int(round(K * frac_moment))):
                c = self.instantiate(m, th, source="moment", pred=(lib.predict(th, g_b, self.shape, self.effector) if (lib is not None and len(lib)) else None), meta_extra=dict(kind=th.get("kind")))
                if c is not None:
                    out.append(c); n_mom += 1
        n_br = 0
        if brace_dir is not None and frac_brace > 0 and lib is not None and len(lib):          # two-stage: first move the object toward the brace (sub-goal translation)
            for r in lib.retrieve_for_translation(Rc, g_b, self.effector, int(round(K * frac_brace)), brace_dir, exclude=exclude):
                th = self._theta_from_record(r); c = self.instantiate(m, th, source="brace_approach", pred=lib.predict(th, g_b, self.shape, self.effector), meta_extra=dict(rec_id=r.get("_id")))
                if c is not None:
                    out.append(c); n_br += 1
        n_ret = int(round(K * frac_retrieval)); n_rand = int(round(K * frac_random)); n_pert = max(0, K - n_ret - n_rand - n_mom - n_br - (int(round(K * frac_opt)) if (lib is not None and lib.model is not None) else 0))
        recs = lib.retrieve_for_goal(Rc, R_goal, g_b, self.effector, n_ret, self.rng, exclude=exclude, env_now=env_now, flip_boost=flip_boost, down_now=int(self.obj.pose_bin(Rc)[0]), per_bin=per_bin, fix_rel=fix_rel) if (lib is not None and len(lib)) else []
        for r in recs:
            th = self._theta_from_record(r); c = self.instantiate(m, th, source="retrieval", pred=lib.predict(th, g_b, self.shape, self.effector), meta_extra=dict(rec_gain=r.get("gain"), rec_id=r.get("_id")))
            if c is not None:
                out.append(c)
        for r in (recs[:n_pert] if recs else []):
            th = self.perturb_theta(self._theta_from_record(r), 0.2); c = self.instantiate(m, th, source="retrieval_perturbed", pred=lib.predict(th, g_b, self.shape, self.effector), meta_extra=dict(rec_id=r.get("_id")))
            if c is not None:
                out.append(c)
        # optimised: sample many parameter sets, score them with the learned effect model (predicted goal error, unsafe force, no-motion), keep the best
        n_opt = int(round(K * frac_opt)) if (lib is not None and lib.model is not None and frac_opt > 0) else 0
        if n_opt > 0:
            from opportunistic_play.common import geodesic_deg
            pool = [self.sample_theta(m) for _ in range(n_pool)]; preds = lib.predict_many(pool, g_b, self.shape, self.effector)
            sc = []
            for th, pr in zip(pool, preds):
                Re = lib.expected_R(pr, Rc); err = pr["p_move"] * geodesic_deg(Re, R_goal) + (1 - pr["p_move"]) * geodesic_deg(Rc, R_goal)
                sc.append(err + 40.0 * pr.get("p_unsafe", 0.0))
            for i in np.argsort(sc):
                if n_opt <= 0:
                    break
                c = self.instantiate(m, pool[i], source="optimised", pred=preds[i], meta_extra=dict(pred_err=float(sc[i])))
                if c is not None:
                    out.append(c); n_opt -= 1
        tries = 0
        while len(out) < K and tries < 4 * K:
            tries += 1; th = self.sample_theta(m)
            c = self.instantiate(m, th, source="random", pred=(lib.predict(th, g_b, self.shape, self.effector) if lib is not None else None))
            if c is not None:
                out.append(c)
        return out

    # ------------------------------------------------------------------ moment-directed proposals (generic geometry: lever arm about the pivot edge)
    def moment_thetas(self, m, R_goal: R, n: int, rng=None) -> list:
        """Goal-directed contact parameters from geometry alone, for goals that need a resting-face change. The required rotation's
        horizontal axis a gives the tipping direction t = a x z (the top of the object moves along t) and the pivot = the bottom edge on
        the t side. Contacts with a large lever arm about that edge: (i) high points of the side facing -t, pushed along t; (ii) top
        points near the pivot side, pressed and dragged along t while descending. If a fixture lies along t within reach the second leg
        keeps pushing so the pivot edge is blocked by the fixture before the torque is applied. Works for any convex object / effector."""
        rng = rng or self.rng; Rc = wxyz_to_R(m["q"]); p_c = np.asarray(m["p"], float)
        dr = (R_goal * Rc.inv()).as_rotvec(); ang = float(np.linalg.norm(dr))
        if ang < np.radians(40):
            return []
        a_h = dr / ang; a_h = np.array([a_h[0], a_h[1], 0.0])
        if np.linalg.norm(a_h) < 0.5:
            return []                                                     # mostly a yaw: no face change needed
        a_h /= np.linalg.norm(a_h); t = np.cross(a_h, [0, 0, 1.0]); t /= np.linalg.norm(t)
        P, N = self.obj.surface_p, self.obj.surface_n; Pw = Rc.apply(P) + p_c; Nw = Rc.apply(N); h = Pw[:, 2] - p_c[2]
        back = np.where(((Nw @ t) < -0.7) & (h > -0.1 * self.obj.size))[0]
        top = np.where((Nw[:, 2] > 0.7) & (((Pw - p_c) @ t) > 0.15 * self.obj.size))[0]
        sd, sdist = self._step_dir(p_c)
        fixture_ahead = sd is not None and float(sd @ t) > 0.7 and sdist < 0.15
        out = []
        for _ in range(n):
            if (rng.random() < 0.5 or len(top) == 0) and len(back):
                i = int(rng.choice(back)); n_w = Nw[i]
                a_w = -n_w + rng.normal(0, 0.15, 3); a_w[2] = min(a_w[2], 0.0); a_w /= np.linalg.norm(a_w)
                v_w = t + rng.normal(0, 0.1, 3); v_w[2] = float(rng.uniform(-0.2, 0.1)); v_w /= np.linalg.norm(v_w)
                L = float(rng.uniform(0.05, 0.11)); delta = float(rng.uniform(0.006, 0.025)); kind = "lever_push"
            elif len(top):
                i = int(rng.choice(top)); n_w = Nw[i]
                a_w = -n_w + 0.3 * t; a_w /= np.linalg.norm(a_w)
                beta = float(rng.uniform(0.35, 0.8)); v_w = np.cos(beta) * t - np.sin(beta) * np.array([0, 0, 1.0])
                L = float(rng.uniform(0.04, 0.09)); delta = float(rng.uniform(0.003, 0.008)); kind = "press_drag_geom"
            else:
                return out
            th = dict(s=P[i], a=Rc.inv().apply(a_w), v=Rc.inv().apply(v_w), L=L, delta=delta, ms=float(rng.choice([0.3, 0.5])), w=np.array([0, 0, 1.0]), phi=0.0,
                      v2=None, L2=0.0, leg2="none", s2=None, psi=float(rng.uniform(-np.pi, np.pi)), face=None, kind=kind)
            if fixture_ahead and rng.random() < 0.7:                       # use the fixture: keep pushing along t so the pivot edge is blocked
                th["leg2"] = "maintain"; th["L2"] = float(rng.uniform(0.03, 0.07))
            out.append(th)
        return out

    @staticmethod
    def _theta_from_record(r: dict) -> dict:
        th = dict(r["theta"]); th["face"] = r.get("face")
        for k in ("s", "a", "v", "w", "v2"):
            if th.get(k) is not None:
                th[k] = np.asarray(th[k], float)
        return th
