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
from opportunistic_play.contacts.extract import PAIR_IDX
from opportunistic_play.envs.robot_controller import body_clearance, in_workspace, predict_sequence, waypoint_actions

DRAG_STEP = 0.33                 # normalized command limit along the drag path (1 cm/tick commanded: flips without exceeding ~70 N)
FAMILIES = ("approach", "press_drag", "env_push", "step_climb", "tangential", "radial", "twist", "sweep", "retract", "snippet", "random")


TABLE_CLEARANCE_NAV = 0.002


class CandidateGenerator:
    def __init__(self, geometry, obj, horizon: int = 6, step=None, rng=None):
        """geometry: EffectorGeometry; obj: ObjectModel (or a cuboid edge length for older call sites); step: first box fixture or None."""
        from opportunistic_play.objects import BoxObject, ObjectModel
        self.obj = obj if isinstance(obj, ObjectModel) else BoxObject([float(obj)] * 3)
        self.g = geometry; self.edge = self.obj.size; self.H = horizon; self.step = step
        self.rng = rng or np.random.default_rng(0)
        self.jaw_fixed = geometry.fixed_aperture is not None
        self.recent_normal = None                     # last robot-contact normal (set by the collector, valid a few ticks)
        self.mpc_mode = False                         # planner use: side patches only (off-centre pushes that yaw), deeper pushes

    # ------------------------------------------------------------------ helpers
    def _jaw(self, prefer_closed=True):
        if self.jaw_fixed:
            return 0.0                                   # masked: the controller holds the fixed aperture
        return 1.0 if prefer_closed else float(self.rng.choice([1.0, -1.0], p=[0.8, 0.2]))

    def _screen(self, tcp_p, tcp_R, actions, tol=0.0):
        traj = predict_sequence(tcp_p, tcp_R, actions)
        for p, Rr in traj:
            if not in_workspace(p) or body_clearance(self.g.body, p, Rr, self.step) < -tol:
                return False, traj
        return True, traj

    def _finish(self, actions, family, tcp_p, tcp_R, target_patch=None, meta=None, wps=None, until="contact", expected=None, tol=0.0):
        actions = np.asarray(actions, np.float32).reshape(self.H, 7)
        if self.jaw_fixed:
            actions[:, 6] = 0.0
        ok, traj = self._screen(tcp_p, tcp_R, actions, tol)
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

    def _path_clear(self, tcp_p, tcp_R, pre_p, Rt, margin=0.012):
        """Tool and finger points along the straight TCP path stay outside the object's convex hull (k-DOP of its support planes) and above the table / fixture."""
        Rc, p = self._obj_pose; o = self.obj
        if not hasattr(o, "_dop"):
            i = np.arange(64) + 0.5; phi = np.arccos(1 - 2 * i / 64); th = np.pi * (1 + 5 ** 0.5) * i; A = np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], 1); V = np.asarray(o.hull.vertices, float); o._dop = (A, (V @ A.T).max(0))
        A, b = o._dop; B = self.g.body
        if len(B) > 80:
            B = B[np.linspace(0, len(B) - 1, 80).astype(int)]
        Rel = Rt * tcp_R.inv(); ang = Rel.as_rotvec()
        for f in (0.15, 0.4, 0.65, 0.9):
            Rf = R.from_rotvec(ang * f) * tcp_R; Pw = Rf.apply(B) + (tcp_p + f * (pre_p - tcp_p))
            if Pw[:, 2].min() < TABLE_CLEARANCE_NAV:
                return False
            for box in ([] if self.step is None else self.step if isinstance(self.step, (list, tuple)) else [self.step]):
                d = np.abs(Pw - box["center"]) - np.asarray(box["half"]) - margin
                if (d < 0).all(1).any():
                    return False
            Pb = Rc.inv().apply(Pw - p)
            if ((Pb @ A.T - b).max(1) < margin).any():
                return False
        return True

    def _navigate(self, tcp_p, tcp_R, pre_p, Rt):
        """Lift / travel / descend waypoints to reach a pre-contact pose from far away (empty list when already close)."""
        if np.linalg.norm(pre_p[:2] - tcp_p[:2]) <= 0.02:
            return []
        if getattr(self, "_obj_pose", None) is not None and self._path_clear(tcp_p, tcp_R, pre_p, Rt):
            return []                                                   # Phase 2.8: straight travel when the tool stays clear of the object (hull check), no climb over it
        top = self._z_top if getattr(self, "_z_top", None) is not None else self.edge        # object top in the current pose (set per decision), else its largest extent
        z_safe = max(float(pre_p[2]) + 0.03, top + 0.025 + self.g.protrusion)
        up = tcp_p.copy(); up[2] = max(z_safe, min(float(tcp_p[2]), z_safe + 0.05)); above = pre_p.copy(); above[2] = z_safe
        return [(up, Rt if getattr(self, "cfg", {}).get("nav_turn", False) else tcp_R), (above, Rt)]        # turning toward the target orientation while lifting keeps the arm out of poses where a straight lift has no IK solution

    def from_waypoints(self, m, wps, jaw, family, expected, until, target_patch=None, meta=None):
        """Continue an intention: actions toward the remaining world waypoints from the current TCP pose."""
        tcp_p, tcp_R = m["tcp_p"], wxyz_to_R(m["tcp_q"])
        acts = waypoint_actions(tcp_p, tcp_R, wps, self.H, jaw, gain=1.0)
        cur = body_clearance(self.g.body, tcp_p, tcp_R, self.step)                   # an intention already pressing may sit a few mm "inside" the table
        return self._finish(acts, family, tcp_p, tcp_R, target_patch=target_patch, meta=meta, wps=wps, until=until, expected=expected, tol=max(0.0, -cur) + 0.004)

    # ------------------------------------------------------------------ families
    def approach(self, m, archive=None, patch=None, face=None, standoff=0.025, push_depth=None, psi=None):
        """Approach a cube patch with an effector face and push into it (side patches: a push, top patches: a press)."""
        Rc = wxyz_to_R(m["q"]); p_c = m["p"]
        n_p = self.obj.n_patches
        if patch is None:
            w = archive.rare_patch_weights(n_p) if (archive is not None and not self.mpc_mode) else np.ones(n_p) / n_p
            ok = np.array([Rc.apply(self.obj.patch_center_normal(i)[1])[2] > -0.5 for i in range(n_p)], float)
            if self.mpc_mode:                            # side patches off the face centre: pushes that rotate the object about z
                side = np.array([abs(Rc.apply(self.obj.patch_center_normal(i)[1])[2]) < 0.5 for i in range(n_p)], float)
                offc = np.array([np.linalg.norm(np.cross(self.obj.patch_center_normal(i)[0], self.obj.patch_center_normal(i)[1])) > 0.01 for i in range(n_p)], float)
                ok = ok * np.where(side * offc > 0, 1.0, 0.15)
            w = w * ok; w = w / w.sum()
            patch = int(self.rng.choice(n_p, p=w))
        c_b, n_b = self.obj.patch_center_normal(patch)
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
        push_depth = float(self.rng.uniform(0.025, 0.065) if self.mpc_mode else self.rng.uniform(0.015, 0.045)) if push_depth is None else push_depth
        if n_w[2] > 0.7:                                 # a top-face press: shallow (a deep press only loads the arm)
            push_depth = min(push_depth, 0.006)
        con_p, _ = self.g.tcp_from_face(face, x_w - push_depth * n_w, d_w, psi)
        wps = self._navigate(tcp_p, tcp_R, pre_p, Rt) + [(pre_p, Rt), (con_p, Rt, (0.6, 0.6, 0.2) if n_w[2] > 0.7 else 0.6)]
        far = len(wps) > 2 or np.linalg.norm(pre_p - tcp_p) > 0.06
        # expected outcome: a side push through the patch yaws the cube when off-centre, otherwise translates it
        off = float(np.linalg.norm(np.cross(x_w - p_c, d_w))) if n_w[2] < 0.7 else 0.0
        yaw_sign = float(np.sign(np.cross(x_w - p_c, d_w)[2])) or 1.0                      # torque direction of the off-centre push about z
        expected = dict(kind="yaw", sign=yaw_sign, deg=float(np.clip(1500 * off, 15, 45))) if off > 0.012 else dict(kind="press" if n_w[2] > 0.7 else "push")
        sd, sdist = self._step_dir(p_c)
        if sd is not None and n_w[2] < 0.7 and float(d_w[:2] @ sd[:2]) > 0.8 and sdist < push_depth + 0.03:
            expected = dict(kind="env_contact")
        acts = waypoint_actions(tcp_p, tcp_R, wps, self.H, self._jaw(), gain=1.0)
        return self._finish(acts, "approach", tcp_p, tcp_R, target_patch=patch, wps=wps, until="contact", expected=expected,
                            meta=dict(face=face["name"], psi=psi, navigation=bool(far), n_nav=len(wps) - 2, dist=float(np.linalg.norm(pre_p - tcp_p))))

    def press_drag(self, m, archive=None, edge=None, face=None, press=None, descent=None, drag=None, tilt_beta=None):
        """Press the effector's end face onto the object's top face near one of its edges and drag outward over that edge while
        descending: the object rolls over the bottom edge under the drag direction. Edges and the expected new resting face come from
        the object's hull (ObjectModel.top_edges), so this works for any convex object with a flat top."""
        Rc = wxyz_to_R(m["q"]); p_c = m["p"]
        down, _, tilt = self.obj.pose_bin(Rc)
        if tilt != 0:
            return None
        inset = float(self.rng.uniform(0.12, 0.25)) * self.obj.size * 0.5          # 8-16 mm on the 57 mm cube, scaled with the object
        edges = self.obj.top_edges(Rc, inset)
        if not edges:
            return None
        if edge is None:
            w = np.array([(archive.novelty_flip(down, e["new_down"]) if archive is not None else 1.0) + 0.2 for e in edges])
            sd, sdist = self._step_dir(p_c)
            if sd is not None and sdist < 0.03:            # adjacent to a fixture: the riser blocks the bottom edge, so a drag toward it rolls the object
                w = w + (4.0 if sdist < 0.012 else 2.0) * np.array([max(0.0, float(Rc.apply(e["dir"])[:2] @ sd[:2])) for e in edges])
            w /= w.sum(); edge = edges[int(self.rng.choice(len(edges), p=w))]
        d_w = Rc.apply(edge["dir"]); d_w[2] = 0.0; d_w /= max(np.linalg.norm(d_w), 1e-9)
        x_w = Rc.apply(edge["press"]) + p_c                # press point on the top face, `inset` inside the edge
        press = float(self.rng.uniform(0.0035, 0.005)) if press is None else press
        descent = float(self.rng.uniform(0.55, 0.8)) if descent is None else descent
        drag = float(self.rng.uniform(0.9, 1.3)) * self.obj.size if drag is None else drag
        tcp_p, tcp_R = m["tcp_p"], wxyz_to_R(m["tcp_q"])
        faces = [face] if face is not None else [f for f in self.g.faces if f["n"][2] > 0.9] or self.g.faces[:1]   # end / tip faces
        # tilt: a large flat end face would also rest on the table; tilting the effector so that its LEADING edge (toward the drag) is the
        # lowest point makes the press local (an edge / corner press) for any effector size. beta = 0 keeps the flat press.
        beta = float(self.rng.choice([0.0, 0.35, 0.6], p=[0.4, 0.3, 0.3])) if tilt_beta is None else tilt_beta
        d_press = np.array([0, 0, -1.0]) + np.tan(beta) * d_w; d_press /= np.linalg.norm(d_press)
        r = None
        for f in faces:
            for psi in (0.0, np.pi / 2, -np.pi / 2, np.pi):
                p0, R0 = self.g.tcp_from_face(f, x_w, d_press, psi)
                Pw = R0.apply(self.g.body) + p0; low = int(np.argmin(Pw[:, 2]))
                p0 = p0 + (x_w - Pw[low])                              # the lowest effector point sits on the press point
                pre = p0 + np.array([0, 0, 0.03])
                if body_clearance(self.g.body, pre, R0, self.step) >= 0.0 and in_workspace(pre) and (beta > 0 or R0.apply([0, 0, 1.0])[2] < -0.6):
                    r = (pre, R0); face = f; break
            if r is not None:
                break
        if r is None:
            return None
        pre_p, Rt = r
        con_p = pre_p - np.array([0, 0, 0.03 + press])
        end_p = con_p + drag * d_w - np.array([0, 0, descent * drag])
        end_p[2] = max(end_p[2], 0.010 + self.g.protrusion)
        nav = self._navigate(tcp_p, tcp_R, pre_p, Rt)
        wps = nav + [(pre_p, Rt), (con_p, Rt, (0.5, 0.5, 0.2)), (end_p, Rt, DRAG_STEP)]     # gentle press, slow drag; the press waypoint
        touch_k = len(nav) + 1                                                                  # counts as reached when touching (collector)
        acts = waypoint_actions(tcp_p, tcp_R, wps, self.H, self._jaw(), gain=1.0)
        patch = self.obj.patch_index(Rc.inv().apply(x_w - p_c))
        return self._finish(acts, "press_drag", tcp_p, tcp_R, target_patch=patch, wps=wps, until="done",
                            expected=dict(kind="flip", down_from=down, down_to=edge["new_down"], edge=dict(dir=edge["dir"].tolist(), new_down=edge["new_down"])),
                            meta=dict(face=face["name"], psi=psi, press=press, descent=descent, drag=drag, tilt=beta, navigation=len(nav) > 0, n_nav=len(nav), touch_k=touch_k))

    def _step_dir(self, p_c):
        """Horizontal unit vector from the cube centre to the nearest point of the step box and the distance (None without a step)."""
        if not self.step:
            return None, None
        best = None
        for box in (self.step if isinstance(self.step, (list, tuple)) else [self.step]):
            c, hf = np.asarray(box["center"]), np.asarray(box["half"]); q = np.clip(p_c, c - hf, c + hf); v = q - p_c; v[2] = 0.0; d = float(np.linalg.norm(v))
            if best is None or d < best[1]:
                best = ((v / d if d > 1e-6 else None), d)
        return best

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
        return self._finish(acts, "env_push", tcp_p, tcp_R, wps=wps, until="done", expected=dict(kind="env_contact"), meta=dict(navigation=len(wps) > 2, n_nav=len(wps) - 2, dist_step=dist))

    def step_climb(self, m, archive=None, tip_height=None, overshoot=None, descent=None):
        """Push the object onto the fixture in two legs with the effector upright: (1) push toward the fixture until the leading bottom
        edge meets the riser, (2) keep pushing forward (and slightly down) so the object climbs onto the fixture. Measured outcome with
        the 15 mm step (Phase 2.1 primitive test): the cube CLIMBS (raised pose, step contact), it does not tip over -- the riser blocks the
        edge only until ~15 deg of tilt. Expected outcome is therefore declared as environment contact, not a flip; the step-assisted
        flip is press_drag toward the fixture (the riser stops the bottom edge from sliding during the drag)."""
        d, dist = self._step_dir(m["p"])
        if d is None or dist > 0.16:
            return None
        Rc = wxyz_to_R(m["q"]); down, _, tilt = self.obj.pose_bin(Rc)
        if tilt != 0:
            return None
        lead = int(np.argmax(self.obj.face_normals @ Rc.inv().apply(d)))                   # face that leads the push
        tip_height = float(self.rng.uniform(0.05, 0.35)) if tip_height is None else tip_height
        overshoot = float(self.rng.uniform(0.5, 0.8)) if overshoot is None else overshoot
        descent = float(self.rng.uniform(0.0, 0.25)) if descent is None else descent
        tcp_p, tcp_R = m["tcp_p"], wxyz_to_R(m["tcp_q"])
        r_lat = float(np.linalg.norm(self.g.body[:, :2], axis=1).max()) if len(self.g.body) else 0.02   # lateral radius of the effector body
        z = self.edge * tip_height + self.g.protrusion
        start = m["p"] - d * (self.edge / 2 + r_lat + 0.025); start[2] = z
        at_step = start + d * (dist - self.edge / 2 + 0.01 + 0.0)                          # leading face at the riser (centre moved by dist - e/2)
        at_step = m["p"] - d * (self.edge / 2 + r_lat) + d * max(0.0, dist - self.edge / 2 + 0.005); at_step[2] = z
        end = at_step + d * (overshoot * self.edge); end[2] = max(z - descent * self.edge, 0.004 + self.g.protrusion)
        nav = self._navigate(tcp_p, tcp_R, start, tcp_R)
        wps = nav + [(start, tcp_R), (at_step, tcp_R, 0.6), (end, tcp_R, 0.7)]
        acts = waypoint_actions(tcp_p, tcp_R, wps, self.H, self._jaw(), gain=1.0)
        patch = self.obj.patch_index(Rc.inv().apply(-d * self.edge / 2 + np.array([0, 0, self.edge * (0.5 + tip_height) / 2 - self.edge / 2])))
        return self._finish(acts, "step_climb", tcp_p, tcp_R, target_patch=patch, wps=wps, until="done",
                            expected=dict(kind="env_contact", lead=lead, env=True),
                            meta=dict(tip_height=tip_height, overshoot=overshoot, descent=descent, navigation=len(nav) > 0, n_nav=len(nav), dist_step=dist))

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
        return self._finish(acts, "sweep", tcp_p, tcp_R, wps=wps, until="done", expected=exp, meta=dict(navigation=len(wps) > 2, n_nav=len(wps) - 2, ang=ang, z=z))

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
            elif f == "step_climb":
                c = self.step_climb(m, archive)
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
