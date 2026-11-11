"""Phase 3.6: the bare closed gripper as the effector (no held tool actor, no nest pedestal).

Scene: OPlayCubeEnv with effector='jaw' (table, optional fixture boxes, the object, the xArm7 + UFACTORY gripper with its real finger /
knuckle / palm collision meshes). The jaw is commanded closed at every control step (action[6] = +1 -> drive_joint 0.85 rad, the same closed
configuration the finger box FINGER_LO/HI was measured in), so the closed fingers act as a non-prehensile pusher. The object is only ever
moved by contact.

measure() returns the keys of the rigid-tool env (physical_tool.OPlayPhysToolEnv.measure + phase35.env35.OPlayRigidToolEnv.measure) so that the
Phase 3.5 evaluation code runs unchanged. Synthesized keys (there is no tool body): T_GT = identity, T_WG = T_WT = TCP pose, tool_p / tool_q =
TCP pose, tool_v / tool_w = TCP velocities, tool_contacts = contacts of the gripper links with cube / table / fixture (role in {cube, table,
fixture}, link = the gripper link), finger_links_on_tool = [], retained = True, frozen = False, jaw_cmd = 1, attachment = 'bare',
mount_drift_mm = mount_drift_deg = 0. Measured keys: everything of OPlayCubeEnv.measure (object pose / velocities, tcp pose / velocities, gap,
qpos, contacts: object contacts with pair 'robot' for the finger / palm links, 'table', 'step' for fixtures) and acc (per-substep impulse
accumulation of the object's contacts over the last control step, keyed 'cube|finger', 'cube|hand', 'cube|table', 'cube|fixture').
"""
from __future__ import annotations

import numpy as np
import torch
from mani_skill.utils.registration import register_env

from opportunistic_play.envs.cube_scene import OPlayCubeEnv
from opportunistic_play.envs.effectors import EffectorGeometry, FINGER_LO, FINGER_HI, _box_surface
from opportunistic_play.envs.physical_tool import T_of, FINGER_LINKS, KNUCKLE_LINKS

BARE_ID = "bare"
BARE_TOOL_INFO = dict(collision=None, visual=None, hull=None, V_mesh=None, handle_axis=np.array([0.0, 0.0, 1.0]), com=np.zeros(3), extents=(FINGER_HI - FINGER_LO).copy(), zmin=float(FINGER_LO[2]))


def _role(name):
    if name in FINGER_LINKS:
        return "finger"
    if name in KNUCKLE_LINKS or name.startswith("link") or name.startswith("xarm"):
        return "hand"
    if name == "step" or name.startswith("fx_"):
        return "fixture"
    return name


class OPlayBareEnv(OPlayCubeEnv):
    """OPlayCubeEnv with the closed bare jaw as the effector and the rigid-tool measurement interface (see the module docstring)."""

    def __init__(self, *args, **kw):
        kw.pop("effector", None)
        self.tool_id = BARE_ID; self.tool_asset = None; self.tool_mass = 0.0; self.attachment = BARE_ID; self.tool_info = dict(BARE_TOOL_INFO)
        self.jaw_cmd = 1.0; self.freeze_drive = None; self.T_GT_frozen = None; self.acc = {}; self._acc_on = False; self.grasp_width = 0.0
        super().__init__(*args, effector="jaw", **kw)

    def park_nest(self):
        return None

    def set_grasp(self, T_GT=None, grasp_width=None):
        return None

    def _initialize_episode(self, env_idx, options):
        super()._initialize_episode(env_idx, options)
        self.jaw_cmd = 1.0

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
        cube_names = {b.entity.name for b in self.cube._bodies}
        for ct in self.scene.px.get_contacts():
            n0, n1 = [b.entity.name for b in ct.bodies]
            if not ({n0, n1} & cube_names):
                continue
            s0 = n0.split("_", 1)[1] if n0.startswith("scene-") else n0; s1 = n1.split("_", 1)[1] if n1.startswith("scene-") else n1
            key = "|".join(sorted([_role(s0), _role(s1)])); J = sum(float(np.linalg.norm(np.asarray(cp.impulse, float))) for cp in ct.points)
            a = self.acc.setdefault(key, [0.0, 0.0]); a[0] += J; a[1] = max(a[1], J * self._sim_freq)

    def tool_state(self):
        tp = self.agent.tcp.pose; p = tp.p[0].cpu().numpy().astype(float); q = tp.q[0].cpu().numpy().astype(float); T_WG = T_of(p, q)
        try:
            v = self.agent.tcp.linear_velocity[0].cpu().numpy().astype(float); w = self.agent.tcp.angular_velocity[0].cpu().numpy().astype(float)
        except Exception:
            v, w = np.zeros(3), np.zeros(3)
        return dict(tool_p=p, tool_q=q, tool_v=v, tool_w=w, T_GT=np.eye(4), T_WT=T_WG.copy(), T_WG=T_WG)

    def tool_contacts(self):
        """Contacts of the gripper links (fingers, knuckles, hand) with the object / table / fixtures: role in {cube, table, fixture}, link = the gripper link."""
        grip = set(FINGER_LINKS) | set(KNUCKLE_LINKS) | {"xarm_gripper_base_link", "link_tcp", "link_eef", "link7"}; out = []
        for ct in self.scene.px.get_contacts():
            names = [b.entity.name for b in ct.bodies]; short = [n.split("_", 1)[1] if n.startswith("scene-") else n for n in names]
            gi = [i for i in range(2) if short[i] in grip]
            if len(gi) != 1:
                continue
            oi = 1 - gi[0]; sgn = 1.0 if gi[0] == 0 else -1.0; role = _role(short[oi])
            if role not in ("cube", "table", "fixture"):
                continue
            for cp in ct.points:
                imp = sgn * np.asarray(cp.impulse, float); J = float(np.linalg.norm(imp))
                if J < 1e-7:
                    continue
                out.append(dict(role=role, link=short[gi[0]], x=np.asarray(cp.position, float), n=sgn * np.asarray(cp.normal, float), J=J, sep=float(cp.separation)))
        return out

    def gripper_tool_contacts(self):
        return []

    def measure(self):
        m = super().measure(); m.update(self.tool_state()); m["tool_contacts"] = self.tool_contacts(); m["finger_links_on_tool"] = []
        m["retained"] = True; m["jaw_cmd"] = float(self.jaw_cmd); m["acc"] = {k: dict(J_sum=v[0], F_mean=v[0] * self._control_freq, F_peak=v[1]) for k, v in self.acc.items()}
        m["frozen"] = False; m["attachment"] = BARE_ID; m["mount_drift_mm"] = 0.0; m["mount_drift_deg"] = 0.0
        return m


register_env("OPlayBare-v0", max_episode_steps=10_000)(OPlayBareEnv)


def make_bare_env(render=False, render_size=(640, 480), cam=None, object_spec=None, fixtures=None, **kw):
    """The Phase 3.5 scene (table, 0/1 fixture box, object, xArm7) with the bare closed gripper and no tool / nest actors."""
    import gymnasium as gym
    from opportunistic_play.envs.cube_scene import robust_ik
    env = gym.make("OPlayBare-v0", object_spec=object_spec, fixtures=fixtures, num_envs=1, obs_mode="state", control_mode="pd_ee_delta_pose", sim_backend="physx_cpu",
                   render_mode="rgb_array" if render else None, render_backend="sapien_cpu" if render else "none", render_size=render_size, cam=cam, **kw)
    robust_ik(env); return env


class BareGeometry:
    """Effector-geometry descriptor of the closed bare gripper with the PhysicalToolGeometry attribute interface the generator / planners / world
    model read (eid, spec, mass, fixed_aperture=None, meta, jaw, surface_p / surface_n, body, bbox, protrusion, faces, T_GT, tool_points_tcp,
    P_body / N_body, working_mask, h_ax, tip_body, update(), descriptor(), curvature(), tcp_from_face(), summary()). The effector surface is the
    closed finger box FINGER_LO/HI in the TCP frame (EffectorGeometry('jaw')); 'tip' = the pad tips (+z), 'side+-x/y' = the finger box sides."""

    def __init__(self, tool_id=BARE_ID, tool_info=None, T_GT=None, n_surface=96, seed=0, working=(0.0, 0.3), tip_rule=None):
        self.eid = BARE_ID; self.tool_name = BARE_ID; self.spec = dict(label="bare closed gripper (xArm gripper, no tool)", asset=None, mass=0.0, grip_width=None); self.mass = 0.0; self.fixed_aperture = None
        self.meta = dict(attachment=BARE_ID); self.tool_info = dict(BARE_TOOL_INFO) if tool_info is None else tool_info; self.tip_rule = tip_rule or "bare"; self.working = tuple(working)
        self.jaw = EffectorGeometry("jaw", n_surface=n_surface, seed=seed); rng = np.random.default_rng(seed)
        P, N = _box_surface(FINGER_LO, FINGER_HI, 64, rng); self.P_body = np.asarray(P, float); self.N_body = np.asarray(N, float); self.h_ax = np.array([0.0, 0.0, 1.0])
        t = self.P_body @ self.h_ax; lo, hi = float(t.min()), float(t.max()); L = hi - lo; wlo, whi = hi - working[1] * L, hi - working[0] * L; self.working_mask = (t >= wlo) & (t <= whi)
        self.tip_body = np.array([0.0, 0.0, FINGER_HI[2]]); self.surf_idx = np.arange(len(self.jaw.surface_p)); self.body_idx = np.arange(len(self.P_body))
        self.update(np.eye(4) if T_GT is None else T_GT)

    def update(self, T_GT=None):
        self.T_GT = np.eye(4); self.surface_p = self.jaw.surface_p; self.surface_n = self.jaw.surface_n; self.body = self.jaw.body
        self.bbox = np.stack([FINGER_LO, FINGER_HI]); self.protrusion = float(FINGER_HI[2]); self.faces = list(self.jaw.faces); self.tool_points_tcp = self.P_body

    def descriptor(self):
        return np.concatenate([self.surface_p, self.surface_n], 1).astype(np.float32)

    def curvature(self, k=8):
        return self.jaw.curvature(k)

    def tcp_from_face(self, face, p_w, d_w, psi=0.0, prefer=np.array([0, 0, -1.0])):
        return self.jaw.tcp_from_face(face, p_w, d_w, psi, prefer)

    def summary(self):
        return dict(effector=self.eid, label=self.spec["label"], mass_kg=0.0, bbox_tcp=self.bbox.tolist(), protrusion_m=self.protrusion, n_surface=len(self.surface_p), faces=[f["name"] for f in self.faces], fixed_aperture_qpos=None, attachment=BARE_ID, T_GT=self.T_GT.tolist())
