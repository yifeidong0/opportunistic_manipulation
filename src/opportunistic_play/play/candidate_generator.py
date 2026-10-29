"""Geometry-safe, goal-free candidate action sequences from generic contact-interaction families. The families are unlabeled
motion patterns usable with any effector geometry: approach a cube-surface patch, tangential push, radial push, twist,
lateral sweep, retract + recontact, perturbed archived snippet, bounded random. Candidates are screened kinematically for
workspace and table/step clearance using the effector's body points; no simulator lookahead.
"""
from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX, patch_center_normal
from opportunistic_play.envs.robot_controller import POS_STEP, ROT_STEP, body_clearance, in_workspace, predict_sequence, waypoint_actions

FAMILIES = ("approach", "tangential", "radial", "twist", "sweep", "retract", "snippet", "random")


class CandidateGenerator:
    def __init__(self, geometry, cube_edge: float, horizon: int = 6, step=None, rng=None):
        self.g = geometry; self.edge = cube_edge; self.H = horizon; self.step = step
        self.rng = rng or np.random.default_rng(0)
        self.jaw_fixed = geometry.fixed_aperture is not None
        self.recent_normal = None                     # last robot-contact normal (set by the collector, valid a few ticks)

    # ------------------------------------------------------------------ helpers
    def _jaw(self, prefer_closed=True):
        if self.jaw_fixed:
            return 0.0                                   # masked: the controller holds the fixed aperture
        return 1.0 if prefer_closed else float(self.rng.choice([1.0, -1.0], p=[0.8, 0.2]))

    def _screen(self, tcp_p, tcp_R, actions):
        traj = predict_sequence(tcp_p, tcp_R, actions)
        for p, Rr in traj:
            if not in_workspace(p) or body_clearance(self.g.body, p, Rr, self.step) < 0.0:
                return False, traj
        return True, traj

    def _finish(self, actions, family, tcp_p, tcp_R, target_patch=None, meta=None):
        actions = np.asarray(actions, np.float32).reshape(self.H, 7)
        if self.jaw_fixed:
            actions[:, 6] = 0.0
        ok, traj = self._screen(tcp_p, tcp_R, actions)
        if not ok:
            return None
        return dict(actions=actions, family=family, target_patch=target_patch, tcp_end=traj[-1][0], meta=meta or {})

    # ------------------------------------------------------------------ families
    def approach(self, m, archive=None, patch=None, face=None, standoff=0.025, push_depth=None, psi=None):
        Rc = wxyz_to_R(m["q"]); p_c = m["p"]
        if patch is None:
            w = archive.rare_patch_weights() if archive is not None else np.ones(54) / 54
            # exclude patches whose outward normal points down (the face on the table)
            ok = np.array([Rc.apply(patch_center_normal(i, self.edge)[1])[2] > -0.5 for i in range(54)], float)
            w = w * ok; w = w / w.sum()
            patch = int(self.rng.choice(54, p=w))
        c_b, n_b = patch_center_normal(patch, self.edge)
        x_w = Rc.apply(c_b) + p_c; n_w = Rc.apply(n_b)
        d_w = -n_w                                       # push direction: into the cube
        tcp_p, tcp_R = m["tcp_p"], wxyz_to_R(m["tcp_q"])
        # effector face: any face whose alignment keeps the approach axis near vertical (gripper body above the table);
        # psi: small rotation about the push direction. Geometry-only rule, identical for every effector.
        psi = float(self.rng.choice([0.0, 0.35, -0.35])) if psi is None else psi
        valid = []
        for f in ([face] if face is not None else self.g.faces):
            pre_p, Rt = self.g.tcp_from_face(f, x_w + standoff * n_w, d_w, psi)
            if Rt.apply([0, 0, 1.0])[2] > -0.6 or body_clearance(self.g.body, pre_p, Rt, self.step) < 0.0 or not in_workspace(pre_p):
                continue
            valid.append((float((Rt * tcp_R.inv()).magnitude()), f, pre_p, Rt))
        if not valid:
            return None
        valid.sort(key=lambda t: t[0])
        _, face, pre_p, Rt = valid[0] if (face is not None or self.rng.random() < 0.7) else valid[int(self.rng.integers(len(valid)))]
        push_depth = float(self.rng.uniform(0.015, 0.045)) if push_depth is None else push_depth
        con_p, _ = self.g.tcp_from_face(face, x_w - push_depth * n_w, d_w, psi)
        wps = []
        xy_far = np.linalg.norm(pre_p[:2] - tcp_p[:2]) > 0.02
        far = xy_far or np.linalg.norm(pre_p - tcp_p) > 0.06
        if xy_far:                                       # navigation: lift, travel above the pre-contact pose, descend
            z_safe = max(float(pre_p[2]) + 0.03, self.edge + 0.025 + self.g.protrusion)
            up = tcp_p.copy(); up[2] = max(z_safe, min(float(tcp_p[2]), z_safe + 0.05)); above = pre_p.copy(); above[2] = z_safe
            wps += [(up, tcp_R), (above, Rt)]
        wps += [(pre_p, Rt), (con_p, Rt)]
        acts = waypoint_actions(tcp_p, tcp_R, wps, self.H, self._jaw(), gain=1.0)
        return self._finish(acts, "approach", tcp_p, tcp_R, target_patch=patch,
                            meta=dict(face=face["name"], face_idx=self.g.faces.index(face), psi=psi, navigation=bool(far), dist=float(np.linalg.norm(pre_p - tcp_p))))

    def _contact_normal(self, agg):
        if agg is not None and agg["active"][PAIR_IDX["robot"]]:
            return agg["n_w"][PAIR_IDX["robot"]]
        return self.recent_normal

    def tangential(self, m, agg):
        n = self._contact_normal(agg)
        if n is None:
            return None
        tcp_p, tcp_R = m["tcp_p"], wxyz_to_R(m["tcp_q"])
        t = np.cross(n, self.rng.normal(size=3)); t /= max(np.linalg.norm(t), 1e-9)
        L = float(self.rng.uniform(0.03, 0.08)); press = 0.004
        goal = tcp_p + L * t - press * n                 # n points into the cube (contact normal INTO the cube): press = move along n
        acts = waypoint_actions(tcp_p, tcp_R, [(goal, tcp_R)], self.H, self._jaw(), gain=1.0)
        return self._finish(acts, "tangential", tcp_p, tcp_R)

    def radial(self, m, agg):
        n = self._contact_normal(agg)
        if n is None:
            return None
        tcp_p, tcp_R = m["tcp_p"], wxyz_to_R(m["tcp_q"])
        d = float(self.rng.uniform(0.01, 0.04))
        acts = waypoint_actions(tcp_p, tcp_R, [(tcp_p + d * n, tcp_R)], self.H, self._jaw(), gain=1.0)
        return self._finish(acts, "radial", tcp_p, tcp_R)

    def twist(self, m, agg):
        tcp_p, tcp_R = m["tcp_p"], wxyz_to_R(m["tcp_q"])
        n = self._contact_normal(agg)
        axis = np.array([0, 0, 1.0]) if n is None or self.rng.random() < 0.5 else n
        ang = float(self.rng.uniform(0.25, 0.6)) * self.rng.choice([-1, 1])
        goal_R = R.from_rotvec(ang * axis) * tcp_R
        goal_p = tcp_p + (0.004 * n if n is not None else 0.0)
        acts = waypoint_actions(tcp_p, tcp_R, [(goal_p, goal_R)], self.H, self._jaw(), gain=1.0)
        return self._finish(acts, "twist", tcp_p, tcp_R)

    def sweep(self, m, ang=None, z=None):
        """Horizontal pass through the cube's side at low height: start beside the cube, move across it."""
        tcp_p, tcp_R = m["tcp_p"], wxyz_to_R(m["tcp_q"])
        ang = float(self.rng.uniform(0, 2 * np.pi)) if ang is None else ang; d = np.array([np.cos(ang), np.sin(ang), 0.0])
        z = (self.edge * float(self.rng.uniform(0.3, 0.95)) + self.g.protrusion) if z is None else z
        start = m["p"] - d * (self.edge / 2 + 0.04 + self.g.protrusion * 0.0); start[2] = z
        goal = m["p"] + d * (self.edge / 2 + 0.04); goal[2] = z
        if np.linalg.norm(start[:2] - tcp_p[:2]) > 0.02:  # navigate first; the pass itself comes once the TCP is above the start
            up = tcp_p.copy(); up[2] = max(tcp_p[2], z + 0.05); above = start.copy(); above[2] = up[2]
            wps = [(up, tcp_R), (above, tcp_R), (start, tcp_R)]
        elif abs(start[2] - tcp_p[2]) > 0.015:
            wps = [(start, tcp_R), (goal, tcp_R)]
        else:
            wps = [(goal, tcp_R)]
        acts = waypoint_actions(tcp_p, tcp_R, wps, self.H, self._jaw(), gain=1.0)
        return self._finish(acts, "sweep", tcp_p, tcp_R, meta=dict(navigation=len(wps) > 1, ang=ang, z=z))

    def continue_intent(self, m, intent):
        """Re-plan the stored intention (an approach to a patch or a sweep) from the current TCP pose."""
        if intent["family"] == "approach":
            return self.approach(m, patch=intent["patch"], face=self.g.faces[intent["face_idx"]], psi=intent["psi"])
        return self.sweep(m, ang=intent["ang"], z=intent["z"])

    def retract(self, m):
        tcp_p, tcp_R = m["tcp_p"], wxyz_to_R(m["tcp_q"])
        up = tcp_p + np.array([0, 0, 0.04]); shift = up + np.concatenate([self.rng.uniform(-0.025, 0.025, 2), [0.0]])
        down = shift - np.array([0, 0, 0.045])
        acts = waypoint_actions(tcp_p, tcp_R, [(up, tcp_R), (shift, tcp_R), (down, tcp_R)], self.H, self._jaw(False), gain=1.0)
        return self._finish(acts, "retract", tcp_p, tcp_R)

    def snippet(self, m, archive, sigma=0.15):
        if archive is None or not archive.snippets:
            return None
        s = archive.snippets[int(self.rng.integers(len(archive.snippets)))]
        a = np.clip(s["actions"][: self.H] + self.rng.normal(0, sigma, (min(self.H, len(s["actions"])), 7)), -1, 1)
        if len(a) < self.H:
            a = np.concatenate([a, np.repeat(a[-1:], self.H - len(a), 0)])
        return self._finish(a, "snippet", m["tcp_p"], wxyz_to_R(m["tcp_q"]), meta=dict(src=s["family"]))

    def random(self, m, amp=0.7):
        base = self.rng.uniform(-amp, amp, 7); a = np.clip(base + self.rng.normal(0, 0.15, (self.H, 7)), -1, 1)
        a[:, 6] = self._jaw(False)
        return self._finish(a, "random", m["tcp_p"], wxyz_to_R(m["tcp_q"]))

    # ------------------------------------------------------------------ batch
    def propose(self, m, agg, archive, K: int, family_probs: dict) -> list:
        fams = list(family_probs); pr = np.array([family_probs[f] for f in fams], float); pr /= pr.sum()
        out = []; tries = 0
        while len(out) < K and tries < 4 * K:
            tries += 1
            f = fams[int(self.rng.choice(len(fams), p=pr))]
            if f == "approach":
                c = self.approach(m, archive)
            elif f == "tangential":
                c = self.tangential(m, agg)
            elif f == "radial":
                c = self.radial(m, agg)
            elif f == "twist":
                c = self.twist(m, agg)
            elif f == "sweep":
                c = self.sweep(m)
            elif f == "retract":
                c = self.retract(m)
            elif f == "snippet":
                c = self.snippet(m, archive)
            else:
                c = self.random(m)
            if c is not None:
                out.append(c)
        return out
