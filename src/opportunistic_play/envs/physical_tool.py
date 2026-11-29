"""Phase 3.1: a held tool as an independent dynamic rigid body retained only by the gripper's finger contact (no weld, no attachment drive, no
pose following). The bare xArm7 + UFACTORY gripper agent (`xarm7_cr`) is loaded; the tool is a separate actor built from the YCB mesh in its own
body frame T (the YCB mesh frame; no TCP mount transform). The gripper closes with its mimic PD drive (force limit 4 N m at the knuckle), the
closing target stays active during transport and manipulation, and the realized finger positions / gap are read back every control step.

Conventions: T_AB maps coordinates of frame B into frame A. G = the gripper's `tcp` link frame (z = approach, out of the fingers; y = closing
axis; pad tips near z = 0, pads span z in [-0.064, 0.0025]); T = tool body frame; W = world. T_GT(t) = T_WG(t)^-1 T_WT(t). Simulator quaternions
are wxyz; SciPy is xyzw (opportunistic_play.common.wxyz_to_R converts).

Acquisition (physical): the tool rests on a kinematic nest (small pedestal) far from the work area; the arm is set (reset-time write, allowed) to
a pregrasp pose offset from the requested grasp along the approach axis, the gripper open; the TCP is then servoed to the grasp pose with the
delta-pose controller, the fingers close by drive target, the TCP lifts, settles. From closure on there are no pose or qpos writes.
Frozen attachment (ablation only, explicitly declared): after a physical acquisition, a SAPIEN drive between the tcp link and the tool locks all six
relative degrees of freedom at the realized T_GT_after_lift. The fingers keep their closing command. This is a constraint, not a contact.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

import numpy as np
import sapien
import torch
from mani_skill.utils.registration import register_env
from mani_skill.utils.structs.pose import Pose
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import wxyz_to_R
from opportunistic_play.envs.cube_scene import OPlayCubeEnv, START_QPOS

_ROLE_CACHE = {}
from opportunistic_play.envs.effectors import ROBOT_DIR, YCB_MODELS, ensure_registered, EFFECTORS
from opportunistic_play.envs.robot_controller import ROT_SIGN

FINGER_LINKS = ("left_finger", "right_finger"); KNUCKLE_LINKS = ("left_outer_knuckle", "right_outer_knuckle", "left_inner_knuckle", "right_inner_knuckle")
NEST_HALF = np.array([0.015, 0.0075, 0.030])                                    # pedestal half extents (across the tool, along the tool, height): top at 6 cm (3 cm was too low for rolled / axial approaches)
DEFAULT_NEST = dict(xy=[-0.14, 0.30], yaw=np.pi / 2)                            # tool long axis (body y) turned along world x


def tool_assets(asset: str, collision: str = "hull", coacd_threshold: float = 0.04):
    """Collision / visual files of a tool in its own body frame (built once): hull.obj (convex hull) or coacd.ply (convex decomposition)."""
    import trimesh
    src = YCB_MODELS / asset; d = ROBOT_DIR / f"phys_{asset}"; d.mkdir(exist_ok=True)
    m = trimesh.load(src / "collision.ply", force="mesh")
    if not (d / "hull.obj").exists():
        m.convex_hull.export(d / "hull.obj")
    if not (d / "mesh.obj").exists():
        m.export(d / "mesh.obj")
    if not (d / "visual.obj").exists():
        trimesh.load(src / "textured.obj", force="mesh").export(d / "visual.obj")
    col = str(d / "hull.obj")
    if collision == "coacd":
        from sapien.wrapper.coacd import do_coacd
        col = do_coacd(str(d / "mesh.obj"), threshold=float(coacd_threshold), max_convex_hull=16, preprocess_mode="auto", resolution=2000, seed=0)
    hull = m.convex_hull; Vs = np.asarray(trimesh.sample.sample_surface(m, 20000, seed=0)[0], float)   # dense, uniform surface samples: the slab geometry must not depend on the mesh's vertex placement
    V_mesh = np.concatenate([np.asarray(m.vertices, float), Vs], 0)
    from opportunistic_play.grasps31.geometry import handle_axis
    h_ax, _, _ = handle_axis(V_mesh)
    return dict(collision=col, visual=str(d / "visual.obj"), hull=hull, V_mesh=V_mesh, handle_axis=h_ax, com=np.asarray(hull.center_mass, float), extents=np.ptp(np.asarray(hull.vertices), 0), zmin=float(np.asarray(hull.vertices)[:, 2].min()))


def T_of(p, q_wxyz):
    T = np.eye(4); T[:3, :3] = wxyz_to_R(q_wxyz).as_matrix(); T[:3, 3] = np.asarray(p, float); return T


def pose_of(T):
    q = R.from_matrix(T[:3, :3]).as_quat(); return sapien.Pose(p=T[:3, 3].tolist(), q=[float(q[3]), float(q[0]), float(q[1]), float(q[2])])


@register_env("OPlayPhysTool-v0", max_episode_steps=10 ** 6)
class OPlayPhysToolEnv(OPlayCubeEnv):
    """OPlayCubeEnv with a dynamic tool actor. attachment: 'physical' (finger contact only) | 'frozen' (locked drive after acquisition)."""

    def __init__(self, *args, tool="ycb:040_large_marker", attachment="physical", tool_collision="hull", tool_mu=0.6, nest=None, coacd_threshold=0.04, **kw):
        ensure_registered(tool); self.tool_id = tool; self.tool_asset = EFFECTORS[tool]["asset"]; self.tool_mass = float(EFFECTORS[tool]["mass"]); self.attachment = attachment; self.tool_collision = tool_collision; self.tool_mu = float(tool_mu)
        self.nest = dict(DEFAULT_NEST, **(nest or {})); self.coacd_threshold = float(coacd_threshold); self.jaw_cmd = -1.0; self.freeze_drive = None; self.T_GT_frozen = None; self.acc = {}; self._acc_on = False
        super().__init__(*args, effector="jaw", **kw)

    # ------------------------------------------------------------------ scene
    def _load_scene(self, options):
        super()._load_scene(options)
        A = tool_assets(self.tool_asset, self.tool_collision, self.coacd_threshold); self.tool_info = A
        mat = sapien.pysapien.physx.PhysxMaterial(self.tool_mu, 0.9 * self.tool_mu, 0.0)
        b = self.scene.create_actor_builder()
        if self.tool_collision == "coacd":
            b.add_multiple_convex_collisions_from_file(A["collision"], material=mat)
        else:
            b.add_convex_collision_from_file(A["collision"], material=mat)
        b.add_visual_from_file(A["visual"])
        H = A["hull"]; m = self.tool_mass; I = (m * np.diag(H.moment_inertia) / max(H.volume * H.density, 1e-12)).tolist()
        b.set_mass_and_inertia(m, sapien.Pose(p=A["com"].tolist()), I)
        b.initial_pose = sapien.Pose(p=[0.3, 0.3, 0.3]); self.tool = b.build(name="tool")
        for body in self.tool._bodies:
            body.max_depenetration_velocity = 0.5
        self.n_collision_pieces = sum(len(c.get_collision_shapes()) for c in self.tool._bodies)
        b = self.scene.create_actor_builder(); b.add_box_collision(half_size=NEST_HALF.tolist(), material=sapien.pysapien.physx.PhysxMaterial(0.8, 0.7, 0.0))
        b.add_box_visual(half_size=NEST_HALF.tolist(), material=sapien.render.RenderMaterial(base_color=[0.35, 0.35, 0.4, 1])); b.initial_pose = sapien.Pose(p=[0.5, 0.5, NEST_HALF[2]]); self.nest_actor = b.build_kinematic(name="nest")

    def nest_pose(self):
        """Nest position and the yaw that turns the tool's handle end toward the robot (world -x), so axial grasps approach from the robot side."""
        x, y = self.nest["xy"]; h = self.tool_info["handle_axis"]; yaw = float(np.arctan2(-h[1], -h[0]) - np.arctan2(h[1], h[0]) + np.arctan2(h[1], h[0]))   # rotate h to (-1, 0)
        yaw = float(np.arctan2(0.0, -1.0) - np.arctan2(h[1], h[0])); return np.array([x, y]), yaw

    def park_nest(self):
        """Remove the acquisition support from the manipulation scene.

        The nest is setup geometry, not a task fixture.  Once acquisition has
        finished it must not remain as an extra visible/collidable object in a
        nominally fixture-free episode.
        """
        self.nest_actor.set_pose(Pose.create_from_pq(
            torch.tensor([[0.8, 0.8, -1.0]], dtype=torch.float32),
            torch.tensor([[1.0, 0.0, 0.0, 0.0]], dtype=torch.float32),
        ))

    def _initialize_episode(self, env_idx, options):
        super()._initialize_episode(env_idx, options)
        with torch.device(self.device):
            xy, yaw = self.nest_pose(); qz = [float(np.cos(yaw / 2)), 0.0, 0.0, float(np.sin(yaw / 2))]
            self.nest_actor.set_pose(Pose.create_from_pq(torch.tensor([[xy[0], xy[1], NEST_HALF[2]]], dtype=torch.float32), torch.tensor([qz], dtype=torch.float32)))
            com = self.tool_info["com"]; Rz = R.from_quat([qz[1], qz[2], qz[3], qz[0]]); off = Rz.apply(com)
            z = 2 * NEST_HALF[2] - self.tool_info["zmin"] + 0.0008                # tool resting on the pedestal top, its COM above the pedestal centre
            self.tool.set_pose(Pose.create_from_pq(torch.tensor([[xy[0] - off[0], xy[1] - off[1], z]], dtype=torch.float32), torch.tensor([qz], dtype=torch.float32)))
            self.tool.set_linear_velocity(torch.zeros(1, 3)); self.tool.set_angular_velocity(torch.zeros(1, 3))
            q = torch.tensor([list(START_QPOS) + [0.0] * 6], dtype=torch.float32); self.agent.reset(q); self.agent.robot.set_qvel(torch.zeros_like(q))
        self.jaw_cmd = -1.0; self.T_GT_frozen = None
        if self.freeze_drive is not None:
            for d in (getattr(self.freeze_drive, "_objs", None) or [self.freeze_drive]):
                try:
                    d.disable() if hasattr(d, "disable") else d.set_drive_property_x(0, 0, 0)
                except Exception:
                    pass
            self.freeze_drive = None

    # ------------------------------------------------------------------ actions: the jaw command is owned by the acquisition state machine
    def step(self, action):
        if action is not None and not isinstance(action, dict):
            a = torch.as_tensor(action, dtype=torch.float32).clone()
            if a.shape[-1] == 7:
                a[..., 6] = float(self.jaw_cmd)
            action = a
        self.acc = {}; self._acc_on = True
        out = super().step(action); self._acc_on = False; return out

    def _after_simulation_step(self):
        super()._after_simulation_step()
        if not self._acc_on:
            return
        # Phase 6.1 (DECISIONS_61 D27): same accumulation as before, about 2x faster -- tool / object name set and contact roles cached, filter
        # before parsing names, plain-float impulse norms (equivalence test: identical acc over 92 050 substeps, max |diff| 0.0).
        tc = self.__dict__.get("_tc_names")
        if tc is None:
            tc = self._tc_names = frozenset({b.entity.name for b in self.tool._bodies} | {b.entity.name for b in self.cube._bodies})
        acc = self.acc; sf = self._sim_freq; RC = _ROLE_CACHE; role = self._role
        for ct in self.scene.px.get_contacts():
            b0, b1 = ct.bodies; n0 = b0.entity.name; n1 = b1.entity.name
            if n0 not in tc and n1 not in tc:
                continue
            r0 = RC.get(n0)
            if r0 is None:
                r0 = RC[n0] = role(n0.split("_", 1)[1] if n0.startswith("scene-") else n0)
            r1 = RC.get(n1)
            if r1 is None:
                r1 = RC[n1] = role(n1.split("_", 1)[1] if n1.startswith("scene-") else n1)
            key = (r0 + "|" + r1) if r0 <= r1 else (r1 + "|" + r0); J = 0.0
            for cp in ct.points:
                i = cp.impulse; J += math.sqrt(float(i[0]) * float(i[0]) + float(i[1]) * float(i[1]) + float(i[2]) * float(i[2]))
            a = acc.get(key)
            if a is None:
                a = acc[key] = [0.0, 0.0]
            a[0] += J; jj = J * sf
            if jj > a[1]:
                a[1] = jj

    @staticmethod
    def _role(name):
        if name in FINGER_LINKS:
            return "finger"
        if name in KNUCKLE_LINKS or name.startswith("link") or name.startswith("xarm"):
            return "hand"
        if name in ("tool", "cube", "table", "nest", "step") or name.startswith("fx_"):
            return "fixture" if (name == "step" or name.startswith("fx_")) else name
        return name

    # ------------------------------------------------------------------ state
    def tool_state(self):
        p = self.tool.pose.p[0].cpu().numpy().astype(float); q = self.tool.pose.q[0].cpu().numpy().astype(float)
        v = self.tool.linear_velocity[0].cpu().numpy().astype(float); w = self.tool.angular_velocity[0].cpu().numpy().astype(float)
        tp = self.agent.tcp.pose; T_WG = T_of(tp.p[0].cpu().numpy(), tp.q[0].cpu().numpy()); T_WT = T_of(p, q); T_GT = np.linalg.inv(T_WG) @ T_WT
        return dict(tool_p=p, tool_q=q, tool_v=v, tool_w=w, T_GT=T_GT, T_WT=T_WT, T_WG=T_WG)

    def tool_contacts(self):
        """Contacts involving the tool, classified: finger, hand, cube, table, nest, fixture; normal impulse (N s) at this substep and world point."""
        tool_names = {b.entity.name for b in self.tool._bodies}; out = []
        for ct in self.scene.px.get_contacts():
            names = [b.entity.name for b in ct.bodies]
            if names[0] in tool_names:
                oi, sgn = 1, 1.0
            elif names[1] in tool_names:
                oi, sgn = 0, -1.0
            else:
                continue
            other = names[oi]; other = other.split("_", 1)[1] if other.startswith("scene-") else other
            for cp in ct.points:
                imp = sgn * np.asarray(cp.impulse, float); J = float(np.linalg.norm(imp))
                if J < 1e-7:
                    continue
                out.append(dict(role=self._role(other), link=other, x=np.asarray(cp.position, float), n=sgn * np.asarray(cp.normal, float), J=J, sep=float(cp.separation)))
        return out

    def measure(self):
        m = super().measure()
        for c in m["contacts"]:                                                   # cube contacts made through the tool count as robot (tool) contacts for the existing pipelines
            if c["link"] == "tool":
                c["pair"] = "robot"
            elif c["link"] == "nest":
                c["pair"] = "table"; c["link"] = "table"                             # the nest is support geometry like the table for the object pipelines (contact_key parses fixture links as fx_<i>)
        ts = self.tool_state(); tc = self.tool_contacts(); fingers = {c["link"] for c in tc if c["role"] == "finger"}
        m.update(ts); m["tool_contacts"] = tc; m["finger_links_on_tool"] = sorted(fingers); m["retained"] = len(fingers) == 2
        m["jaw_cmd"] = float(self.jaw_cmd); m["acc"] = {k: dict(J_sum=v[0], F_mean=v[0] * self._control_freq, F_peak=v[1]) for k, v in self.acc.items()}
        m["frozen"] = self.T_GT_frozen is not None
        return m

    # ------------------------------------------------------------------ kinematics helpers
    def ik_arm(self, T_WG, q_init=None):
        art = self.agent.robot._objs[0]; pin = art.create_pinocchio_model(); tcp_idx = [l for l in art.links].index(self.agent.tcp._objs[0])
        q0 = np.array((list(START_QPOS) if q_init is None else list(q_init)[:7]) + [0.0] * 6, np.float64); mask = np.array([1] * 7 + [0] * (len(q0) - 7), dtype=np.int32)
        rp = self.agent.robot.pose; T_WB = T_of(rp.p[0].cpu().numpy(), rp.q[0].cpu().numpy()); T_BG = np.linalg.inv(T_WB) @ np.asarray(T_WG, float)   # the kinematic model works in the robot base frame
        lim = np.asarray(art.get_qlimits())[:7]; rng = np.random.default_rng(0); inits = [q0] + [np.r_[rng.uniform(lim[:, 0] * 0.6, lim[:, 1] * 0.6), np.zeros(6)] for _ in range(6)]
        for qi in inits:                                                          # the solver reports success for solutions outside the joint limits (clamped in the simulator): reject them and restart
            sol, ok, err = pin.compute_inverse_kinematics(tcp_idx, pose_of(T_BG), initial_qpos=qi, active_qmask=mask, max_iterations=800); q = np.asarray(sol)[:7].astype(float)
            if ok and np.all(q >= lim[:, 0] + 0.02) and np.all(q <= lim[:, 1] - 0.02):
                return q, True
        return None, False

    def set_arm(self, q_arm, jaw=0.0):
        """Reset-time write of the arm configuration (pregrasp initializer only; never after closure)."""
        assert self.jaw_cmd < 0, "set_arm after closure is forbidden"
        q = torch.tensor([list(map(float, q_arm)) + [float(jaw)] * 6], dtype=torch.float32); self.agent.reset(q); self.agent.robot.set_qvel(torch.zeros_like(q)); self.agent.controller.reset()

    def action_toward(self, T_WG, pos_step=0.02, rot_step=0.08, gain=1.0):
        tp = self.agent.tcp.pose; p = tp.p[0].cpu().numpy(); Rt = wxyz_to_R(tp.q[0].cpu().numpy()); dp = T_WG[:3, 3] - p; rv = (R.from_matrix(T_WG[:3, :3]) * Rt.inv()).as_rotvec()
        a = np.zeros(7, np.float32); a[:3] = np.clip(gain * dp / pos_step, -1, 1); a[3:6] = ROT_SIGN * np.clip(gain * rv / rot_step, -1, 1); return a, float(np.linalg.norm(dp)), float(np.degrees(np.linalg.norm(rv)))

    def servo(self, T_WG, max_ticks=30, tol_mm=3.0, tol_deg=3.0, log=None, gain=1.0):
        for k in range(max_ticks):
            a, d, ang = self.action_toward(T_WG, gain=gain)
            if d * 1000 < tol_mm and ang < tol_deg:
                return True, k
            self.step(torch.as_tensor(a)[None])
            if log is not None:
                log.append(self.measure())
        a, d, ang = self.action_toward(T_WG); return (d * 1000 < tol_mm and ang < tol_deg), max_ticks

    # ------------------------------------------------------------------ acquisition
    def acquire(self, T_GT_req, approach_dist=0.06, close_ticks=15, lift_dz=0.08, lift_ticks=10, settle_ticks=10, log=None, approach_tol=(3.0, 3.0), approach_ticks=30):
        """Physical acquisition of the requested grasp T_GT (tool in TCP frame). Returns a record with realized poses and the outcome."""
        rec = dict(T_GT_requested=np.asarray(T_GT_req, float).tolist(), ok=False, reason=None, ticks=0)
        ts = self.tool_state(); T_WT = ts["T_WT"]; T_WG = T_WT @ np.linalg.inv(np.asarray(T_GT_req, float))
        T_pre = T_WG.copy(); T_pre[:3, 3] = T_WG[:3, 3] - approach_dist * T_WG[:3, 2]   # back off along the approach axis (TCP z points toward the tool)
        q_pre, ok = self.ik_arm(T_pre)
        if not ok:
            rec["reason"] = "ik_pregrasp"; return rec
        self.jaw_cmd = -1.0; self.set_arm(q_pre, jaw=0.0)
        for _ in range(3):
            self.step(torch.zeros(1, 7)); rec["ticks"] += 1
        ok, n = self.servo(T_WG, max_ticks=approach_ticks, tol_mm=approach_tol[0], tol_deg=approach_tol[1], log=log); rec["ticks"] += n; rec["approach_ticks"] = n; rec["reached"] = bool(ok)
        m = self.measure(); rec["T_WG_at_close"] = m["T_WG"].tolist(); rec["tcp_err_mm"] = 1000 * float(np.linalg.norm(T_WG[:3, 3] - m["T_WG"][:3, 3]))
        if not ok:
            rec["reason"] = "approach"; return rec
        self.jaw_cmd = 1.0
        for _ in range(close_ticks):
            self.step(torch.zeros(1, 7)); rec["ticks"] += 1
            if log is not None:
                log.append(self.measure())
        m = self.measure(); rec["T_GT_after_close"] = m["T_GT"].tolist(); rec["fingers_after_close"] = m["finger_links_on_tool"]; rec["gap_after_close"] = m["gap"]
        if not m["retained"]:
            rec["reason"] = "no_two_finger_contact_after_close"; return rec
        T_lift = m["T_WG"].copy(); T_lift[:3, 3] = T_lift[:3, 3] + np.array([0, 0, lift_dz])
        for k in range(lift_ticks + settle_ticks):
            a, d, ang = self.action_toward(T_lift) if k < lift_ticks else (np.zeros(7, np.float32), 0.0, 0.0)
            self.step(torch.as_tensor(a)[None]); rec["ticks"] += 1
            if log is not None:
                log.append(self.measure())
        m = self.measure(); rec["T_GT_after_lift"] = m["T_GT"].tolist(); rec["fingers_after_lift"] = m["finger_links_on_tool"]; rec["gap_after_lift"] = m["gap"]; rec["tool_z_after_lift"] = float(m["tool_p"][2])
        rec["tool_on_support"] = any(c["role"] in ("nest", "table") for c in m["tool_contacts"])
        dT = np.linalg.inv(np.asarray(rec["T_GT_after_close"])) @ m["T_GT"]; rec["slip_close_to_lift_mm"] = 1000 * float(np.linalg.norm(dT[:3, 3])); rec["slip_close_to_lift_deg"] = float(np.degrees(np.linalg.norm(R.from_matrix(dT[:3, :3]).as_rotvec())))
        rec["ok"] = bool(m["retained"] and not rec["tool_on_support"] and m["tool_p"][2] > 2 * NEST_HALF[2] + 0.02); rec["reason"] = None if rec["ok"] else ("dropped_or_not_lifted" if not m["retained"] else "still_on_support")
        return rec

    def go_ready(self, max_ticks=40, log=None, gain=0.5):
        # gain 0.5 (half-speed transport, twice the tick budget) since 02:00 2026-11-08: full-speed transport dropped the held-out wrench grasp :012 in 9/9 trials; play (collected before) used gain 1.0
        """Transport the held tool from the nest to the work area: the top-down ready pose of START_QPOS (TCP ≈ (-0.22, -0.10, 0.22), z down), via the
        delta-pose controller (charged ticks). Returns (reached, ticks, retained)."""
        art = self.agent.robot._objs[0]; pin = art.create_pinocchio_model(); tcp_idx = [l for l in art.links].index(self.agent.tcp._objs[0]); q0 = np.array(list(START_QPOS) + [0.0] * 6, np.float64); pin.compute_forward_kinematics(q0); P = pin.get_link_pose(tcp_idx)
        rp = self.agent.robot.pose; T_WB = T_of(rp.p[0].cpu().numpy(), rp.q[0].cpu().numpy()); T_ready = T_WB @ T_of(P.p, P.q)
        m = self.measure(); T_up = m["T_WG"].copy(); T_up[:3, 3][2] = max(T_up[:3, 3][2], 0.20)      # lift first, then travel: the tool must not sweep the nest or the table
        ok1, n1 = self.servo(T_up, max_ticks=int(12 / gain), tol_mm=10.0, tol_deg=10.0, log=log, gain=gain); ok2, n2 = self.servo(T_ready, max_ticks=int(max_ticks / gain), tol_mm=8.0, tol_deg=6.0, log=log, gain=gain)
        for _ in range(3):
            self.step(torch.zeros(1, 7))
        m = self.measure(); retained = bool(m["retained"])
        self.park_nest()
        return bool(ok2), n1 + n2 + 3, retained

    def release(self, ticks=15, log=None):
        self.jaw_cmd = -1.0
        for _ in range(ticks):
            self.step(torch.zeros(1, 7))
            if log is not None:
                log.append(self.measure())
        return self.measure()

    # ------------------------------------------------------------------ frozen attachment (ablation)
    def freeze_tool(self):
        """Lock the current realized relative pose with a SAPIEN drive (all six DoF limited to zero). Declared rigid attachment; not a contact."""
        ts = self.tool_state(); T_GT = ts["T_GT"]
        dw = self.scene.create_drive(self.agent.tcp, pose_of(T_GT), self.tool, sapien.Pose())              # ManiSkill wrapper (as the gripper's own loop-closure drives); limits on the underlying SAPIEN drive(s)
        for d in (getattr(dw, "_objs", None) or [dw]):
            d.set_limit_x(0, 0); d.set_limit_y(0, 0); d.set_limit_z(0, 0); d.set_limit_twist(0, 0); d.set_limit_cone(0, 0)
            for f in (d.set_drive_property_x, d.set_drive_property_y, d.set_drive_property_z, d.set_drive_property_twist, d.set_drive_property_swing):
                f(2e4, 2e2, 1e5)
        self.freeze_drive = dw; self.T_GT_frozen = T_GT.copy(); return T_GT

    def apply_tool_force(self, F_world, point_world):
        """Diagnostic external force on the tool (N, applied for the next substeps); never used in manipulation rollouts."""
        for body in self.tool._bodies:
            body.add_force_at_point(np.asarray(F_world, np.float32), np.asarray(point_world, np.float32), mode="force")


def make_phys_env(tool="ycb:040_large_marker", attachment="physical", tool_collision="hull", render=False, render_size=(640, 480), cam=None, object_spec=None, fixtures=None, nest=None, coacd_threshold=0.04, **kw):
    import gymnasium as gym
    from opportunistic_play.envs.cube_scene import robust_ik
    env = gym.make("OPlayPhysTool-v0", tool=tool, attachment=attachment, tool_collision=tool_collision, object_spec=object_spec, fixtures=fixtures, nest=nest, coacd_threshold=coacd_threshold, num_envs=1, obs_mode="state",
                   control_mode="pd_ee_delta_pose", sim_backend="physx_cpu", render_mode="rgb_array" if render else None, render_backend="sapien_cpu" if render else "none", render_size=render_size, cam=cam, **kw)
    robust_ik(env); return env


# ---------------------------------------------------------------------------------------------------------------------------------------------
class PhysicalToolGeometry:
    """Effector-geometry descriptor for a physically held tool: the bare gripper's finger geometry (EffectorGeometry('jaw')) plus the tool's surface
    samples transformed by the CURRENT measured relative pose T_GT into the TCP frame. `update(T_GT)` refreshes the tool part; the finger part never
    moves with the tool. Exposes the attributes the proposal generator and the world model read (surface_p/n, body, faces, protrusion, bbox, eid,
    fixed_aperture=None, mass, spec, meta, descriptor(), curvature(), tcp_from_face()). Working faces come from the tool's working region
    (geometric prior): 'tip' = the far end along the handle axis, 'side+'/'side-' = the working region's lateral extremes."""

    # tip rule: "prior" (Phase 3.1: the working end is the thick end of the geometric handle axis, region from the prior's fractions) or "far_end"
    # (Phase 3.2: the working end is whichever end of the tool axis lies farther from the TCP in the realized grasp, region = the 30 % of the length at
    # that end; measured geometry, so head / reversed grasps expose their handle end as the working part). Set by the caller's pipeline.
    DEFAULT_TIP_RULE = "prior"
    SURFACE_FACES = 0   # collection v3 (DECISIONS_61 DW4): extra tool contact points sampled from the tool surface (farthest-point, from the lowest point in the TCP frame, >= 1.5 cm from the fingers); 0 = the 3 working faces only

    def __init__(self, tool_id, tool_info, T_GT, n_surface=96, seed=0, working=(0.0, 0.3), tip_rule=None):
        from opportunistic_play.envs.effectors import EffectorGeometry, EFFECTORS, ensure_registered
        ensure_registered(tool_id); self.eid = tool_id; self.spec = dict(EFFECTORS[tool_id], label=f"{tool_id} physically held"); self.mass = float(EFFECTORS[tool_id]["mass"]); self.fixed_aperture = None; self.meta = dict(attachment="physical")
        self.jaw = EffectorGeometry("jaw", n_surface=n_surface // 3, seed=seed); rng = np.random.default_rng(seed)
        V = np.asarray(tool_info["V_mesh"], float); H = tool_info["hull"]; self.h_ax = np.asarray(tool_info["handle_axis"], float); c = V.mean(0); t = (V - c) @ self.h_ax; lo, hi = float(t.min()), float(t.max()); L = hi - lo
        self.tip_rule = tip_rule or self.DEFAULT_TIP_RULE
        if self.tip_rule == "far_end":
            T0 = np.asarray(T_GT, float); d_lo = np.linalg.norm(T0[:3, :3] @ V[int(np.argmin(t))] + T0[:3, 3]); d_hi = np.linalg.norm(T0[:3, :3] @ V[int(np.argmax(t))] + T0[:3, 3])
            if d_hi > d_lo:                                                         # the + end is exposed: flip the axis so that 'tip' (min t) is that end
                self.h_ax = -self.h_ax; t = -t; lo, hi = float(t.min()), float(t.max())
            working = (0.0, 0.3); self.meta["working_end"] = "far end of the realized grasp"
        wlo, whi = lo + working[0] * L, lo + working[1] * L; self.working_mask = (t >= wlo) & (t <= whi)
        self.P_body = V; self.N_body = self._normals(V, H); idx = rng.choice(len(V), size=n_surface - len(self.jaw.surface_p), replace=False); self.surf_idx = idx
        self.body_idx = rng.choice(len(V), size=min(400, len(V)), replace=False)
        self.tip_body = V[int(np.argmin(t))]; W = V[self.working_mask]; side = np.cross(self.h_ax, [0, 0, 1.0]); side /= max(np.linalg.norm(side), 1e-9)
        self.side_body = [W[int(np.argmax(W @ side))], W[int(np.argmin(W @ side))]]; self.side_n = [side, -side]
        self.update(T_GT)

    @staticmethod
    def _normals(V, H):
        """Outward normals from the hull's nearest face (good enough for the planner's contact sampling on these tools)."""
        import trimesh
        _, _, fid = trimesh.proximity.closest_point(H, V); return np.asarray(H.face_normals)[fid]

    def update(self, T_GT):
        T = np.asarray(T_GT, float); Rm, t = T[:3, :3], T[:3, 3]; self.T_GT = T.copy()
        Pt = (Rm @ self.P_body.T).T + t; Nt = (Rm @ self.N_body.T).T
        self.surface_p = np.concatenate([self.jaw.surface_p, Pt[self.surf_idx]], 0); self.surface_n = np.concatenate([self.jaw.surface_n, Nt[self.surf_idx]], 0)
        self.body = np.concatenate([self.jaw.body, Pt[self.body_idx]], 0); self.bbox = np.stack([self.body.min(0), self.body.max(0)]); self.protrusion = float(max(self.body[:, 2].max(), 0.0))
        tip = Rm @ self.tip_body + t; n_tip = -(Rm @ self.h_ax)
        self.faces = [dict(name="tip", p=tip, n=n_tip / max(np.linalg.norm(n_tip), 1e-9))] + [dict(name=f"side{'+-'[i]}", p=Rm @ self.side_body[i] + t, n=Rm @ self.side_n[i]) for i in range(2)]
        if self.SURFACE_FACES > 0:
            self.faces += self._surface_faces(Pt, Nt, self.SURFACE_FACES)
        self.tool_points_tcp = Pt

    def _surface_faces(self, Pt, Nt, k, clear=0.015):
        """k tool surface points (TCP frame) as extra contact faces: points >= `clear` from every finger point, farthest-point sampling started at the
        lowest point (max TCP z = farthest along the approach axis), normals from the hull."""
        from scipy.spatial import cKDTree
        far = cKDTree(np.asarray(self.jaw.body, float)).query(Pt)[0] >= clear; idx = np.where(far)[0]
        if not len(idx):
            return []
        P = Pt[idx]; sel = [int(np.argmax(P[:, 2]))]; d = np.linalg.norm(P - P[sel[0]], axis=1)
        while len(sel) < min(k, len(P)):
            j = int(np.argmax(d)); sel.append(j); d = np.minimum(d, np.linalg.norm(P - P[j], axis=1))
        return [dict(name=f"s{q}", p=P[j].copy(), n=Nt[idx[j]] / max(np.linalg.norm(Nt[idx[j]]), 1e-9)) for q, j in enumerate(sel)]

    def descriptor(self):
        return np.concatenate([self.surface_p, self.surface_n], 1).astype(np.float32)

    def curvature(self, k=8):
        P, N = self.surface_p, self.surface_n; d = np.linalg.norm(P[:, None] - P[None], axis=-1); idx = np.argsort(d, 1)[:, 1:k + 1]; cos = np.einsum("ij,ikj->ik", N, N[idx]); return np.clip(1.0 - cos.mean(1), 0, 2).astype(np.float32)

    def tcp_from_face(self, face, p_w, d_w, psi=0.0, prefer=np.array([0, 0, -1.0])):
        return self.jaw.tcp_from_face(face, p_w, d_w, psi, prefer)

    def summary(self):
        return dict(effector=self.eid, label=self.spec["label"], mass_kg=self.mass, bbox_tcp=self.bbox.tolist(), protrusion_m=self.protrusion, n_surface=len(self.surface_p), faces=[f["name"] for f in self.faces], fixed_aperture_qpos=None, attachment="physical", T_GT=self.T_GT.tolist())
