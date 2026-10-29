"""Geometry-safe, goal-free candidate action sequences from generic contact-interaction families usable with any effector geometry:
approach a cube-surface patch and push, press-and-drag over a top edge (the motion that tips a cube), tangential push, radial push,
twist, lateral sweep, retract + recontact, perturbed archived snippet, bounded random.

Every candidate carries its world-frame waypoints (so an intention can be continued from the current pose), a completion rule
(`until`: "contact" or "done") and an EXPECTED qualitative outcome for the cube (kind: none / push / yaw / flip with the expected
down face), used only to score novelty of object poses before a world model exists. Candidates are screened kinematically for
workspace and table/step clearance using the effector's body points; no simulator lookahead.
"""
from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX, cube_pose_bin, patch_center_normal
from opportunistic_play.envs.robot_controller import body_clearance, in_workspace, predict_sequence, waypoint_actions

DRAG_STEP = 0.33                 # normalized command limit along the drag path (1 cm/tick commanded: flips without exceeding ~70 N)
FAMILIES = ("approach", "press_drag", "env_push", "tangential", "radial", "twist", "sweep", "retract", "snippet", "random")
FACE_AXES_BODY = [np.array(v, float) for v in ([1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1])]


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

    def _finish(self, actions, family, tcp_p, tcp_R, target_patch=None, meta=None, wps=None, until="contact", expected=None):
        actions = np.asarray(actions, np.float32).reshape(self.H, 7)
        if self.jaw_fixed:
            actions[:, 6] = 0.0
        ok, traj = self._screen(tcp_p, tcp_R, actions)
        if not ok:
            return None
        return dict(actions=actions, family=family, target_patch=target_patch, tcp_end=traj[-1][0], meta=meta or {}, wps=wps, until=until,
                    expected=expected or dict(kind="none"), jaw=float(actions[0, 6]))

    def _pose_tcp(self, face, x_w, d_w, psi, tcp_R, require_upright=True):
        """TCP pose placing `face` at x_w with its outward normal along d_w; None if the body would hit the table / leave the workspace."""
        p, Rt = self.g.tcp_from_face(face, x_w, d_w, psi)
        if require_upright and Rt.apply([0, 0, 1.0])[2] > -0.6:
            return None
        if body_clearance(self.g.body, p, Rt, self.step) < 0.0 or not in_workspace(p):
            return None
        return p, Rt

    def _navigate(self, tcp_p, tcp_R, pre_p, Rt):
        """Lift / travel / descend waypoints to reach a pre-contact pose from far away (empty list when already close)."""
        if np.linalg.norm(pre_p[:2] - tcp_p[:2]) <= 0.02:
            return []
        z_safe = max(float(pre_p[2]) + 0.03, self.edge + 0.025 + self.g.protrusion)
        up = tcp_p.copy(); up[2] = max(z_safe, min(float(tcp_p[2]), z_safe + 0.05)); above = pre_p.copy(); above[2] = z_safe
        return [(up, tcp_R), (above, Rt)]

    def from_waypoints(self, m, wps, jaw, family, expected, until, target_patch=None, meta=None):
        """Continue an intention: actions toward the remaining world waypoints from the current TCP pose."""
        tcp_p, tcp_R = m["tcp_p"], wxyz_to_R(m["tcp_q"])
        acts = waypoint_actions(tcp_p, tcp_R, wps, self.H, jaw, gain=1.0)
        return self._finish(acts, family, tcp_p, tcp_R, target_patch=target_patch, meta=meta, wps=wps, until=until, expected=expected)

    # ------------------------------------------------------------------ families
    def approach(self, m, archive=None, patch=None, face=None, standoff=0.025, push_depth=None, psi=None):
        """Approach a cube patch with an effector face and push into it (side patches: a push, top patches: a press)."""
        Rc = wxyz_to_R(m["q"]); p_c = m["p"]
        if patch is None:
            w = archive.rare_patch_weights() if archive is not None else np.ones(54) / 54
            ok = np.array([Rc.apply(patch_center_normal(i, self.edge)[1])[2] > -0.5 for i in range(54)], float)
            w = w * ok; w = w / w.sum()
            patch = int(self.rng.choice(54, p=w))
        c_b, n_b = patch_center_normal(patch, self.edge)
        x_w = Rc.apply(c_b) + p_c; n_w = Rc.apply(n_b); d_w = -n_w
        tcp_p, tcp_R = m["tcp_p"], wxyz_to_R(m["tcp_q"])
        psi = float(self.rng.choice([0.0, 0.35, -0.35])) if psi is None else psi
        valid = []
        for f in ([face] if face is not None else self.g.faces):
            r = self._pose_tcp(f, x_w + standoff * n_w, d_w, psi, tcp_R)
            if r is not None:
                valid.append((float((r[1] * tcp_R.inv()).magnitude()), f, r[0], r[1]))
        if not valid:
            return None
        valid.sort(key=lambda t: t[0])
        _, face, pre_p, Rt = valid[0] if (face is not None or self.rng.random() < 0.7) else valid[int(self.rng.integers(len(valid)))]
        push_depth = float(self.rng.uniform(0.015, 0.045)) if push_depth is None else push_depth
        if n_w[2] > 0.7:                                 # a top-face press: shallow (a deep press only loads the arm)
            push_depth = min(push_depth, 0.006)
        con_p, _ = self.g.tcp_from_face(face, x_w - push_depth * n_w, d_w, psi)
        wps = self._navigate(tcp_p, tcp_R, pre_p, Rt) + [(pre_p, Rt), (con_p, Rt, (0.6, 0.6, 0.2) if n_w[2] > 0.7 else 0.6)]
        far = len(wps) > 2 or np.linalg.norm(pre_p - tcp_p) > 0.06
        # expected outcome: a side push through the patch yaws the cube when off-centre, otherwise translates it
        off = float(np.linalg.norm(np.cross(x_w - p_c, d_w))) if n_w[2] < 0.7 else 0.0
        expected = dict(kind="yaw" if off > 0.012 else ("press" if n_w[2] > 0.7 else "push"))
        sd, sdist = self._step_dir(p_c)
        if sd is not None and n_w[2] < 0.7 and float(d_w[:2] @ sd[:2]) > 0.8 and sdist < push_depth + 0.03:
            expected = dict(kind="env_contact")
        acts = waypoint_actions(tcp_p, tcp_R, wps, self.H, self._jaw(), gain=1.0)
        return self._finish(acts, "approach", tcp_p, tcp_R, target_patch=patch, wps=wps, until="contact", expected=expected,
                            meta=dict(face=face["name"], psi=psi, navigation=bool(far), dist=float(np.linalg.norm(pre_p - tcp_p))))

    def press_drag(self, m, archive=None, edge_dir=None, face=None, press=None, descent=None, drag=None):
        """Press the effector's end face onto the top face of the cube near one of its four top edges and drag outward over that edge
        while descending: the cube tips 90 deg about the opposite... no: about the bottom edge under the drag direction. Expected
        outcome: flip with the face in the drag direction going down."""
        Rc = wxyz_to_R(m["q"]); p_c = m["p"]; h = self.edge / 2
        down, _, tilt = cube_pose_bin(Rc)
        if tilt != 0:
            return None
        up_axis = down ^ 1                               # body face index pointing up
        cands = [k for k in range(6) if k // 2 != down // 2]           # the four side faces
        if edge_dir is None:
            w = np.array([(archive.novelty_flip(down, k) if archive is not None else 1.0) + 0.2 for k in cands])
            sd, sdist = self._step_dir(p_c)
            if sd is not None and sdist < 0.03:            # adjacent to the step: tipping onto it creates new tilted / raised poses
                w = w + 2.0 * np.array([max(0.0, float(Rc.apply(FACE_AXES_BODY[k])[:2] @ sd[:2])) for k in cands])
            w /= w.sum(); edge_dir = int(self.rng.choice(cands, p=w))
        d_w = Rc.apply(FACE_AXES_BODY[edge_dir]); d_w[2] = 0.0; d_w /= max(np.linalg.norm(d_w), 1e-9)
        top_w = Rc.apply(FACE_AXES_BODY[up_axis]) * h + p_c
        inset = float(self.rng.uniform(0.008, 0.016)); press = float(self.rng.uniform(0.0035, 0.005)) if press is None else press
        descent = float(self.rng.uniform(0.55, 0.8)) if descent is None else descent
        drag = float(self.rng.uniform(0.05, 0.075)) if drag is None else drag
        x_w = top_w + (h - inset) * d_w                   # press point: top face, `inset` inside the edge toward which we drag
        tcp_p, tcp_R = m["tcp_p"], wxyz_to_R(m["tcp_q"])
        faces = [face] if face is not None else [f for f in self.g.faces if f["n"][2] > 0.9] or self.g.faces[:1]   # end / tip faces
        r = None
        for f in faces:
            for psi in (0.0, np.pi / 2, -np.pi / 2, np.pi):
                r = self._pose_tcp(f, x_w + 0.03 * np.array([0, 0, 1.0]), np.array([0, 0, -1.0]), psi, tcp_R)
                if r is not None:
                    face = f; break
            if r is not None:
                break
        if r is None:
            return None
        pre_p, Rt = r
        con_p, _ = self.g.tcp_from_face(face, x_w - np.array([0, 0, press]), np.array([0, 0, -1.0]), psi)
        end_p = con_p + drag * d_w - np.array([0, 0, descent * drag])
        end_p[2] = max(end_p[2], 0.010 + self.g.protrusion)
        # gentle press (<= 3.6 mm vertical command per tick ~ 20 N) and drag with a slow descent; the press waypoint counts as
        # reached as soon as the effector touches the cube (collector: touch_k)
        nav = self._navigate(tcp_p, tcp_R, pre_p, Rt)
        wps = nav + [(pre_p, Rt), (con_p, Rt, (0.5, 0.5, 0.12)), (end_p, Rt, DRAG_STEP)]     # no intermediate drag waypoint: it stalls the press
        touch_k = len(nav) + 1
        acts = waypoint_actions(tcp_p, tcp_R, wps, self.H, self._jaw(), gain=1.0)
        # patch index of the press point (top face, near the edge) for contact-coverage novelty
        patch = __import__("opportunistic_play.contacts.extract", fromlist=["patch_index"]).patch_index(Rc.inv().apply(x_w - p_c), self.edge)
        return self._finish(acts, "press_drag", tcp_p, tcp_R, target_patch=patch, wps=wps, until="done",
                            expected=dict(kind="flip", down_from=down, down_to=edge_dir),
                            meta=dict(face=face["name"], psi=psi, press=press, descent=descent, drag=drag, navigation=len(nav) > 0, touch_k=touch_k))

    def _step_dir(self, p_c):
        """Horizontal unit vector from the cube centre to the nearest point of the step box and the distance (None without a step)."""
        if self.step is None:
            return None, None
        c, hf = np.asarray(self.step["center"]), np.asarray(self.step["half"])
        q = np.clip(p_c, c - hf, c + hf); v = q - p_c; v[2] = 0.0; d = float(np.linalg.norm(v))
        return (v / d if d > 1e-6 else None), d

    def env_push(self, m, archive=None):
        """Push the cube toward the step so that it touches / climbs the fixture (expected: environment contact, tilted poses)."""
        d, dist = self._step_dir(m["p"])
        if d is None or dist > 0.20:
            return None
        tcp_p, tcp_R = m["tcp_p"], wxyz_to_R(m["tcp_q"])
        z = self.edge * float(self.rng.uniform(0.3, 0.8)) + self.g.protrusion
        start = m["p"] - d * (self.edge / 2 + 0.04); start[2] = z
        goal = m["p"] + d * (dist + 0.02); goal[2] = z
        wps = self._navigate(tcp_p, tcp_R, start, tcp_R) + [(start, tcp_R), (goal, tcp_R, 0.5)]
        acts = waypoint_actions(tcp_p, tcp_R, wps, self.H, self._jaw(), gain=1.0)
        return self._finish(acts, "env_push", tcp_p, tcp_R, wps=wps, until="done", expected=dict(kind="env_contact"), meta=dict(navigation=len(wps) > 2, dist_step=dist))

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
        goal = tcp_p + L * t - press * n
        acts = waypoint_actions(tcp_p, tcp_R, [(goal, tcp_R)], self.H, self._jaw(), gain=1.0)
        return self._finish(acts, "tangential", tcp_p, tcp_R, wps=[(goal, tcp_R)], until="done", expected=dict(kind="push"))

    def radial(self, m, agg):
        n = self._contact_normal(agg)
        if n is None:
            return None
        tcp_p, tcp_R = m["tcp_p"], wxyz_to_R(m["tcp_q"])
        d = float(self.rng.uniform(0.01, 0.04))
        acts = waypoint_actions(tcp_p, tcp_R, [(tcp_p + d * n, tcp_R)], self.H, self._jaw(), gain=1.0)
        return self._finish(acts, "radial", tcp_p, tcp_R, wps=[(tcp_p + d * n, tcp_R)], until="done", expected=dict(kind="push"))

    def twist(self, m, agg):
        tcp_p, tcp_R = m["tcp_p"], wxyz_to_R(m["tcp_q"])
        n = self._contact_normal(agg)
        axis = np.array([0, 0, 1.0]) if n is None or self.rng.random() < 0.5 else n
        ang = float(self.rng.uniform(0.25, 0.6)) * self.rng.choice([-1, 1])
        goal_R = R.from_rotvec(ang * axis) * tcp_R
        goal_p = tcp_p + (0.004 * n if n is not None else 0.0)
        acts = waypoint_actions(tcp_p, tcp_R, [(goal_p, goal_R)], self.H, self._jaw(), gain=1.0)
        return self._finish(acts, "twist", tcp_p, tcp_R, wps=[(goal_p, goal_R)], until="done", expected=dict(kind="yaw"))

    def sweep(self, m, ang=None, z=None):
        """Horizontal pass through the cube's side at low height: start beside the cube, move across it."""
        tcp_p, tcp_R = m["tcp_p"], wxyz_to_R(m["tcp_q"])
        ang = float(self.rng.uniform(0, 2 * np.pi)) if ang is None else ang; d = np.array([np.cos(ang), np.sin(ang), 0.0])
        z = (self.edge * float(self.rng.uniform(0.3, 0.95)) + self.g.protrusion) if z is None else z
        start = m["p"] - d * (self.edge / 2 + 0.04); start[2] = z
        goal = m["p"] + d * (self.edge / 2 + 0.04); goal[2] = z
        wps = self._navigate(tcp_p, tcp_R, start, tcp_R) + [(start, tcp_R), (goal, tcp_R)]
        acts = waypoint_actions(tcp_p, tcp_R, wps, self.H, self._jaw(), gain=1.0)
        sd, sdist = self._step_dir(m["p"]); exp = dict(kind="env_contact") if (sd is not None and float(d[:2] @ sd[:2]) > 0.8 and sdist < 0.10) else dict(kind="push")
        return self._finish(acts, "sweep", tcp_p, tcp_R, wps=wps, until="done", expected=exp, meta=dict(navigation=len(wps) > 2, ang=ang, z=z))

    def retract(self, m):
        tcp_p, tcp_R = m["tcp_p"], wxyz_to_R(m["tcp_q"])
        up = tcp_p + np.array([0, 0, 0.04]); shift = up + np.concatenate([self.rng.uniform(-0.025, 0.025, 2), [0.0]])
        down = shift - np.array([0, 0, 0.045])
        wps = [(up, tcp_R), (shift, tcp_R), (down, tcp_R)]
        acts = waypoint_actions(tcp_p, tcp_R, wps, self.H, self._jaw(False), gain=1.0)
        return self._finish(acts, "retract", tcp_p, tcp_R, wps=wps, until="done")

    def snippet(self, m, archive, sigma=0.15):
        if archive is None or not archive.snippets:
            return None
        s = archive.snippets[int(self.rng.integers(len(archive.snippets)))]
        a = np.clip(s["actions"][: self.H] + self.rng.normal(0, sigma, (min(self.H, len(s["actions"])), 7)), -1, 1)
        if len(a) < self.H:
            a = np.concatenate([a, np.repeat(a[-1:], self.H - len(a), 0)])
        return self._finish(a, "snippet", m["tcp_p"], wxyz_to_R(m["tcp_q"]), meta=dict(src=s["family"]), until="done", expected=dict(kind=s.get("expected", "none")))

    def random(self, m, amp=0.7):
        base = self.rng.uniform(-amp, amp, 7); a = np.clip(base + self.rng.normal(0, 0.15, (self.H, 7)), -1, 1)
        a[:, 6] = self._jaw(False)
        return self._finish(a, "random", m["tcp_p"], wxyz_to_R(m["tcp_q"]), until="done")

    # ------------------------------------------------------------------ batch
    def propose(self, m, agg, archive, K: int, family_probs: dict) -> list:
        fams = list(family_probs); pr = np.array([family_probs[f] for f in fams], float); pr /= pr.sum()
        out = []; tries = 0
        while len(out) < K and tries < 4 * K:
            tries += 1
            f = fams[int(self.rng.choice(len(fams), p=pr))]
            if f == "approach":
                c = self.approach(m, archive)
            elif f == "press_drag":
                c = self.press_drag(m, archive)
            elif f == "env_push":
                c = self.env_push(m, archive)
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
