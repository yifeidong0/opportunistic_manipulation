"""MANO hand as a physics body for oracle teacher demonstrations (SAPIEN, CPU PhysX, one scene per process).

The DexCanvas MANO URDF (hand_shape_01) with its six virtual root joints removed: the palm is a free root link pulled to a
target pose by a 6-DoF spring (force-limited, no Euler singularity), the 22 finger joints are force-limited PD drives, hand
links ignore gravity (the arm carries the hand) and do not collide with each other. The object, the table (z = 0) and the
fixture boxes are the same as in the robot scene (bdex.gct.env), so a demonstration is physically valid: the object moves
only through simulated contact with the hand and the scene.

Hand frame H: x = finger direction, y = thumb side, z = back of the hand (a right hand lying palm-down has H = identity).
"""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import sapien
from scipy.spatial.transform import Rotation as R

from bdex.gct.motion import wxyz_to_R
from bdex.gct.objects import REPO, load_object

HAND_SRC = Path("/home/yif/datasets/dexcanvas/assets/hands/hand_shape_01")
ASSETS = REPO / "results" / "crt" / "assets"
POSTURES = REPO / "configs" / "crt" / "postures.json"
R_PJ = R.from_euler("xyz", [1.5708, 0, 3.1416])        # palm link frame in H (URDF palm_joint rpy)
FINGERS = ("thumb", "index", "middle", "ring", "pinky")
TIP_LINK = dict(thumb="thumb_ip", index="index_dip", middle="middle_dip", ring="ring_dip", pinky="pinky_dip")
SIM_FREQ = 500
SKIN = [0.93, 0.74, 0.64, 1.0]


def free_urdf():
    """Write the free-root hand URDF (no virtual joints, no fingertip marker spheres); return its path and the fingertip
    offsets {link: xyz in the link frame} read from the markers."""
    ASSETS.mkdir(parents=True, exist_ok=True)
    out = ASSETS / "mano_free.urdf"; tips_f = ASSETS / "mano_tips.json"
    if out.exists() and tips_f.exists():
        return out, {k: np.asarray(v) for k, v in json.loads(tips_f.read_text()).items()}
    tree = ET.parse(HAND_SRC / "mano_hand.urdf"); root = tree.getroot()
    virt = {"base_link", "ARTx_link", "ARTy_link", "ARTz_link", "ARRx_link", "ARRy_link", "ARRz_link"}
    tips = {}
    for el in list(root):
        if el.tag == "link" and el.get("name") in virt:
            root.remove(el)
        elif el.tag == "joint" and (el.get("name").startswith("AR") or el.get("name") == "palm_joint"):
            root.remove(el)
        elif el.tag == "link":
            for v in list(el.findall("visual")):
                m = v.find("material")
                if m is not None and m.get("name") == "tip_marker_red":
                    o = v.find("origin"); tips[el.get("name")] = [float(x) for x in o.get("xyz").split()]
                    el.remove(v)
    for m in root.iter("mesh"):
        m.set("filename", str(HAND_SRC / m.get("filename")))
    for mat in root.iter("material"):
        c = mat.find("color")
        if c is not None:
            c.set("rgba", " ".join(str(x) for x in SKIN))
    tree.write(out); tips_f.write_text(json.dumps(tips))
    return out, {k: np.asarray(v) for k, v in tips.items()}


def load_postures():
    return json.loads(POSTURES.read_text())


class HandKin:
    """Forward kinematics of the hand in H (palm fixed), for placing fingertips: tip positions and pad normals per posture."""

    def __init__(self):
        path, self.tip_off = free_urdf()
        sc = sapien.Scene(); ld = sc.create_urdf_loader(); ld.fix_root_link = True; self.sc = sc
        self.art = ld.load(str(path)); self.pin = self.art.create_pinocchio_model()
        self.names = [j.name for j in self.art.get_active_joints()]
        self.lim = np.array([j.get_limits()[0] for j in self.art.get_active_joints()])
        self.links = [l.name for l in self.art.get_links()]

    def q_of(self, posture: dict):
        return np.array([posture.get(n, 0.0) for n in self.names])

    def frames(self, q):
        """Link poses in H for finger joint vector q (active-joint order)."""
        self.pin.compute_forward_kinematics(np.asarray(q, float))
        out = {}
        for i, n in enumerate(self.links):
            P = self.pin.get_link_pose(i)
            Rl = R_PJ * R.from_quat([P.q[1], P.q[2], P.q[3], P.q[0]])
            out[n] = (R_PJ.apply(P.p), Rl)
        return out

    def tips(self, q):
        """Fingertip points in H: {finger: xyz}."""
        F = self.frames(q)
        return {f: F[TIP_LINK[f]][1].apply(self.tip_off[TIP_LINK[f]]) + F[TIP_LINK[f]][0] for f in FINGERS}

    def solid_links(self):
        """Links with collision geometry (palm + phalanges), parent before child."""
        return [l.name for l in self.art.get_links() if len(l.collision_shapes)]

    def world_tracks(self, palm_p, palm_q, qf, links=None):
        """World pose tracks {link: (p (T, 3), q (T, 4) wxyz)} of a recorded hand: palm_p / palm_q = the hand frame H as
        logged by HandSim.measure, qf = finger joints (as HandSim.art.get_qpos(), the active-joint order of this model)."""
        from bdex.gct.motion import R_to_wxyz
        links = links or self.solid_links(); n = len(qf)
        P = {l: np.zeros((n, 3)) for l in links}; Q = {l: np.zeros((n, 4)) for l in links}
        for i in range(n):
            RH = wxyz_to_R(np.asarray(palm_q[i], float)); F = self.frames(qf[i])
            for l in links:
                ph, Rl = F[l]
                P[l][i] = np.asarray(palm_p[i], float) + RH.apply(ph); Q[l][i] = R_to_wxyz(RH * Rl)
        return {l: (P[l], Q[l]) for l in links}


def _mat(sc, mu):
    return sc.create_physical_material(mu, 0.9 * mu, 0.0)


class HandSim:
    """One scene: table, fixtures, object, hand. `step_to(palm_p, palm_R, q_fingers)` advances one control step (25 Hz)."""

    CTRL = 25

    def __init__(self, obj_name, fixtures=(), render=False, render_size=(640, 480), mu_hand=1.2, finger_kp=2.5, finger_max=0.9,
                 mu_obj=None, mass_scale=1.0):
        # mu_obj / mass_scale (opt-in, scripts/crt/teacher_perturb.py): simulated object material and mass x scale; the
        # program and its parameters stay nominal
        sapien.physx.set_body_config(solver_position_iterations=20, solver_velocity_iterations=2)
        self.obj = load_object(obj_name); self.fixture_specs = [dict(f) for f in fixtures]
        sc = sapien.Scene(); sc.set_timestep(1.0 / SIM_FREQ); self.sc = sc; self.px = sc.physx_system
        self.render_on = render
        if render:
            sc.set_ambient_light([0.42, 0.42, 0.44])
            sc.add_directional_light([0.3, -0.4, -1.0], [1.6, 1.6, 1.55], shadow=True)
            sc.add_directional_light([-0.5, 0.6, -0.6], [0.5, 0.5, 0.52])
        b = sc.create_actor_builder(); b.add_box_collision(half_size=[1.0, 1.0, 0.05], material=_mat(sc, 0.5))
        if render:
            b.add_box_visual(half_size=[1.0, 1.0, 0.05], material=sapien.render.RenderMaterial(base_color=[0.86, 0.86, 0.84, 1]))
        b.initial_pose = sapien.Pose(p=[0, 0, -0.05]); b.build_static(name="ground")
        for f in self.fixture_specs:
            b = sc.create_actor_builder(); b.add_box_collision(half_size=f["half"], material=_mat(sc, f.get("mu", 0.5)))
            if render:
                b.add_box_visual(half_size=f["half"], material=sapien.render.RenderMaterial(base_color=f.get("color", [0.55, 0.58, 0.62, 1])))
            q = f.get("q") or [np.cos(f.get("yaw", 0) / 2), 0, 0, np.sin(f.get("yaw", 0) / 2)]
            b.initial_pose = sapien.Pose(p=f["center"], q=q); b.build_static(name="fx_" + f["name"])
        o = self.obj; b = sc.create_actor_builder(); m = _mat(sc, o.mu if mu_obj is None else float(mu_obj))
        col = sapien.render.RenderMaterial(base_color=o.color); dark = sapien.render.RenderMaterial(base_color=[0.12, 0.12, 0.14, 1])
        if o.radius is not None:
            b.add_sphere_collision(radius=o.radius, material=m)
            if render:
                b.add_sphere_visual(radius=o.radius, material=col)
                for k, d in enumerate([[1, 0, 0], [0, 1, 0], [0, 0, 1], [-1, 0, 0]]):
                    b.add_sphere_visual(sapien.Pose(p=(np.asarray(d) * o.radius * 0.97).tolist()), radius=0.012 if k else 0.018, material=dark)
        else:
            import tempfile, hashlib, os, trimesh
            for V, F in o.parts:
                h = hashlib.md5(V.tobytes()).hexdigest()[:12]; p = os.path.join(tempfile.gettempdir(), f"gct_part_{h}.obj")
                if not os.path.exists(p):
                    trimesh.Trimesh(V, F).export(p)
                b.add_convex_collision_from_file(p, material=m)
            if render:
                b.add_visual_from_file(o.visual, material=col)
                ext = o.extents; top = float(max(V[:, 2].max() for V, _ in o.parts))
                b.add_box_visual(sapien.Pose(p=[0.3 * ext[0], 0, top + 0.0015]), half_size=[0.008, 0.008, 0.0015], material=dark)
        w, v = np.linalg.eigh(o.inertia)
        qa = R.from_matrix(v * np.sign(np.linalg.det(v))).as_quat()
        b.set_mass_and_inertia(o.mass * mass_scale, sapien.Pose(p=o.com.tolist(), q=[qa[3], qa[0], qa[1], qa[2]]), (np.maximum(w, 1e-7) * mass_scale).tolist())
        b.initial_pose = sapien.Pose(p=[0.5, 0.5, 0.2]); self.object = b.build(name="object")
        self.rb = self.object.find_component_by_type(sapien.physx.PhysxRigidDynamicComponent); self.rb.max_depenetration_velocity = 0.5
        if o.radius is not None:                    # rolling resistance (PhysX has none: a pushed ball would never stop)
            self.rb.linear_damping = 0.4; self.rb.angular_damping = 2.0
        path, self.tip_off = free_urdf()
        ld = sc.create_urdf_loader(); ld.fix_root_link = False; ld.set_material(mu_hand, 0.9 * mu_hand, 0.0)
        self.art = ld.load(str(path)); self.J = self.art.get_active_joints(); self.jn = [j.name for j in self.J]
        for l in self.art.get_links():
            l.disable_gravity = True; l.max_depenetration_velocity = 0.3
            for s in l.collision_shapes:
                g = list(s.get_collision_groups()); g[2] |= 1 << 1; s.set_collision_groups(g)
        for j in self.J:
            j.set_drive_properties(finger_kp, 0.024 * finger_kp, finger_max)   # default 2.5 N m/rad, 0.9 N m: fingertip forces up to ~10 N
        self.palm = self.art.find_link_by_name("palm")
        self.anchor = sc.create_actor_builder().build_kinematic(name="anchor")
        self.drive = sc.create_drive(self.anchor, sapien.Pose(), self.palm, sapien.Pose())
        # the D6 drive's force limit is not enforced (a target 7 cm inside the table gave 167 N), so set_targets clamps the
        # target to within F_MAX / k (T_MAX / k_rot) of the current palm pose: hand forces stay below ~25 N and 2.5 N m
        self.k_lin, self.k_rot = 3000.0, 60.0
        self.c_lin, self.c_rot = 50.0, 0.8
        for ax in ("x", "y", "z"):
            getattr(self.drive, f"set_drive_property_{ax}")(self.k_lin, self.c_lin)
        self.drive.set_drive_property_slerp(self.k_rot, self.c_rot)
        self.ff = False                         # opt-in velocity feed-forward (set_feedforward); off = the v1 / v2 hand
        self.link_by_name = {l.name: l for l in self.art.get_links()}
        self.cams = []
        if render:
            self.cam = sc.add_camera("cam", width=render_size[0], height=render_size[1], fovy=0.9, near=0.01, far=6)

    # ------------------------------------------------------------------ control
    @staticmethod
    def palm_link_pose(p, Rh):
        q = (Rh * R_PJ).as_quat()
        return sapien.Pose(p=[float(x) for x in p], q=[q[3], q[0], q[1], q[2]])

    def reset(self, obj_p, obj_q, palm_p, palm_R, q_fingers):
        Rq = wxyz_to_R(obj_q)
        z = -(Rq.apply(self.obj.hull_pts)[:, 2]).min() + 0.0005 if obj_p[2] is None else obj_p[2]
        self.object.set_pose(sapien.Pose(p=[float(obj_p[0]), float(obj_p[1]), float(z)], q=[float(x) for x in obj_q]))
        self.rb.set_linear_velocity([0, 0, 0]); self.rb.set_angular_velocity([0, 0, 0])
        self.art.set_root_pose(self.palm_link_pose(palm_p, palm_R))
        self.art.set_qpos(np.asarray(q_fingers, float)); self.art.set_qvel(np.zeros(len(self.J)))
        self.art.set_root_linear_velocity([0, 0, 0]); self.art.set_root_angular_velocity([0, 0, 0])
        self.set_targets(palm_p, palm_R, q_fingers, clamp=False)

    F_MAX, T_MAX = 25.0, 2.5
    FF_V, FF_W = 1.6, 10.0                      # feed-forward only for target motion slower than these (m/s, rad/s)

    def set_feedforward(self, on):
        """Opt-in (the human-speed teacher timing, bdex.crt.teacher.TIMINGS): the palm drive also gets a velocity target,
        the commanded target's velocity over the control step, and the pose target moves linearly (slerp) over the physics
        substeps instead of jumping once per control step, so the drive's damping no longer brakes a commanded motion (the
        default hand cannot exceed F_MAX / damping = 0.5 m/s). The spring offset is clamped as in the default hand, and the
        drive force as a whole, spring + damping, to F_MAX / T_MAX (the default clamps the spring part only), so the hand
        never pushes harder than the default one. Off (default): zero velocity target, as in v1 / v2."""
        self.ff = bool(on)
        if not self.ff:
            self.drive.set_drive_velocity_target(np.zeros(3, np.float32), np.zeros(3, np.float32))
        if not hasattr(self, "ff_force_max"):                 # largest clamped drive force / torque commanded (a check)
            self.ff_force_max = 0.0; self.ff_torque_max = 0.0

    def set_targets(self, palm_p, palm_R, q_fingers, clamp=True):
        """Desired palm pose and finger joints; the palm drive target is re-clamped every physics substep (step())."""
        if self.ff:                             # interpolation start: the previous target (a reset starts at rest)
            prev = (self._tp, self._tR) if (clamp and getattr(self, "_tp", None) is not None) else (np.asarray(palm_p, float), palm_R)
            # a target that jumps faster than FF_V / FF_W (a re-planned grasp, a switched hand frame) is not a trajectory:
            # no feed-forward and no interpolation for it, as the default hand (velocity limited by the damping)
            if np.linalg.norm(np.asarray(palm_p, float) - prev[0]) * self.CTRL > self.FF_V:
                prev = (np.asarray(palm_p, float), prev[1])
            if (palm_R * prev[1].inv()).magnitude() * self.CTRL > self.FF_W:
                prev = (prev[0], palm_R)
            self._fp0, self._fR0, self._fk = prev[0], prev[1], 0
        self._tp, self._tR, self._clamp = np.asarray(palm_p, float), palm_R, clamp
        if not clamp:
            self.drive.set_drive_target(self.palm_link_pose(palm_p, palm_R))
            if self.ff:
                self.drive.set_drive_velocity_target(np.zeros(3, np.float32), np.zeros(3, np.float32))
        for j, x in zip(self.J, q_fingers):
            j.set_drive_target(float(x))

    def _palm_velocity(self):
        """World linear velocity of the palm link origin (the drive's frame) and angular velocity."""
        w = np.asarray(self.palm.angular_velocity, float); v = np.asarray(self.palm.linear_velocity, float)   # at the COM
        P = self.palm.entity_pose; com = np.asarray((P * self.palm.cmass_local_pose).p, float)
        return v + np.cross(w, np.asarray(P.p, float) - com), w

    def _apply_clamp_ff(self):
        K = SIM_FREQ // self.CTRL; self._fk = min(self._fk + 1, K); s = self._fk / K
        rv01 = (self._tR * self._fR0.inv()).as_rotvec()
        p_t = self._fp0 + s * (self._tp - self._fp0); R_t = R.from_rotvec(s * rv01) * self._fR0
        v_ff = (self._tp - self._fp0) * self.CTRL; w_ff = rv01 * self.CTRL
        cp, cR = self.hand_pose(); v, w = self._palm_velocity()
        # the spring offset is clamped first, as in the default hand (so a target far from the hand is approached at the
        # damping-limited speed, never faster), then spring + damping together are scaled to F_MAX
        d = p_t - cp; L = float(np.linalg.norm(d)); lim = self.F_MAX / self.k_lin
        if L > lim:
            d = d * lim / L
        e = v_ff - v; F = self.k_lin * d + self.c_lin * e; nF = float(np.linalg.norm(F))
        a = min(1.0, self.F_MAX / nF) if nF > 1e-12 else 1.0
        rv = (R_t * cR.inv()).as_rotvec(); ra = float(np.linalg.norm(rv)); alim = self.T_MAX / self.k_rot
        if ra > alim:
            rv = rv * alim / ra
        er = w_ff - w; Tq = self.k_rot * rv + self.c_rot * er; nT = float(np.linalg.norm(Tq))
        b = min(1.0, self.T_MAX / nT) if nT > 1e-12 else 1.0
        self.ff_force_max = max(self.ff_force_max, a * nF); self.ff_torque_max = max(self.ff_torque_max, b * nT)
        self.drive.set_drive_target(self.palm_link_pose(cp + a * d, R.from_rotvec(b * rv) * cR))
        self.drive.set_drive_velocity_target((v + a * e).astype(np.float32), (w + b * er).astype(np.float32))

    def _apply_clamp(self):
        if self.ff:
            return self._apply_clamp_ff()
        cp, cR = self.hand_pose(); palm_p, palm_R = self._tp, self._tR
        d = palm_p - cp; L = float(np.linalg.norm(d)); lim = self.F_MAX / self.k_lin
        if L > lim:
            palm_p = cp + d * lim / L
        rv = (palm_R * cR.inv()).as_rotvec(); a = float(np.linalg.norm(rv)); alim = self.T_MAX / self.k_rot
        if a > alim:
            palm_R = R.from_rotvec(rv * alim / a) * cR
        self.drive.set_drive_target(self.palm_link_pose(palm_p, palm_R))

    def step(self, n=None):
        for _ in range(n or SIM_FREQ // self.CTRL):
            if getattr(self, "_clamp", False):
                self._apply_clamp()
            self.sc.step()

    # ------------------------------------------------------------------ measurement
    def hand_pose(self):
        P = self.palm.entity_pose
        return np.asarray(P.p, float), R.from_quat([P.q[1], P.q[2], P.q[3], P.q[0]]) * R_PJ.inv()

    def tips_world(self):
        out = {}
        for f in FINGERS:
            l = self.link_by_name[TIP_LINK[f]]; P = l.entity_pose
            out[f] = R.from_quat([P.q[1], P.q[2], P.q[3], P.q[0]]).apply(self.tip_off[TIP_LINK[f]]) + np.asarray(P.p)
        return out

    def measure(self):
        """Object state and every contact on the object: point, force on the object, unit normal into it, the other body's
        velocity at the point, its category (hand / table / fixture) and label (finger or fixture name)."""
        P = self.object.pose; p = np.asarray(P.p, float); q = np.asarray(P.q, float)
        v = np.asarray(self.rb.linear_velocity, float); w = np.asarray(self.rb.angular_velocity, float)
        com = wxyz_to_R(q).apply(self.obj.com) + p
        cts = []
        for ct in self.px.get_contacts():
            n0, n1 = ct.bodies[0].entity.name, ct.bodies[1].entity.name
            if n0 == "object":
                other, sgn, ob = n1, 1.0, ct.bodies[1]
            elif n1 == "object":
                other, sgn, ob = n0, -1.0, ct.bodies[0]
            else:
                continue
            if other == "ground":
                cat, lab = "table", "table"
            elif other.startswith("fx_"):
                cat, lab = "fixture", other[3:]
            else:
                cat = "hand"; lab = next((f for f in FINGERS if other.startswith(f)), "palm")
            for cp in ct.points:
                f = sgn * np.asarray(cp.impulse, float) * SIM_FREQ
                if np.linalg.norm(f) < 1e-4:
                    continue
                x = np.asarray(cp.position, float); nrm = sgn * np.asarray(cp.normal, float)
                if nrm @ f < 0:
                    nrm = -nrm
                vb = np.zeros(3)
                if cat == "hand":
                    vb = np.asarray(ob.linear_velocity, float) + np.cross(np.asarray(ob.angular_velocity, float), x - np.asarray(ob.entity_pose.p))
                cts.append(dict(cat=cat, label=lab, body=other, x=x, f=f, n=nrm / (np.linalg.norm(nrm) + 1e-12), vb=vb))
        hp, hR = self.hand_pose()
        return dict(p=p, q=q, v=v, w=w, com=com, contacts=cts, palm_p=hp, palm_q=hR.as_quat()[[3, 0, 1, 2]], qf=np.asarray(self.art.get_qpos(), float))

    # ------------------------------------------------------------------ rendering
    def look_at(self, eye, tgt):
        eye, tgt = np.asarray(eye, float), np.asarray(tgt, float)
        f = tgt - eye; f /= np.linalg.norm(f); l = np.cross([0, 0, 1.0], f); l /= np.linalg.norm(l); u = np.cross(f, l)
        M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = f, l, u, eye
        self.cam.set_entity_pose(sapien.Pose(M)); self.eye, self.tgt = eye, tgt

    def render(self):
        self.sc.update_render(); self.cam.take_picture()
        return (np.clip(self.cam.get_picture("Color")[..., :3], 0, 1) * 255).astype(np.uint8)
