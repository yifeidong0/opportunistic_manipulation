"""Joint (tool, functional patch, grasp, contact on B, approach corridor) candidate generation and geometric
feasibility screening, driven by an object-B-centric stage requirement (pure numpy).

Nothing here reads tool names or families. Inputs are box geometry (tools, B, fixtures), the gripper's collision
envelope, and the stage's required B motion. Outputs are candidates with a geometric pre-screen verdict, the reason
for any rejection, interpretable features, and a tool-pose path that the executor follows.

Model of the contact: a flat tool face pushes a flat B face (a contact can only push). For a required B motion
(SE(2) waypoints), a B face is usable when the push direction -n (n = outward face normal) agrees with the motion of
the contact point. The tool face is aligned anti-parallel to n; the TCP stays pointing down (xArm wrist
vertical) and only its yaw and the grasp change the tool orientation.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from bdex.assets.tools import Grasp, Tool, tool_grasps
from bdex.execution.controller import top_down
from bdex.geometry import Box, T, inv, quat_to_mat

Z_SAFE_MIN = 0.08       # free-space transit height of the tool's lowest point: max(this, tallest fixture + 3 cm)
STANDOFF = 0.012        # pre-contact back-off along the B face normal (m)
MIN_ENGAGE = 0.004      # vertical overlap between tool face and B face required for a usable contact (m)
MARGIN = 0.0015         # collision margin for screening (m)
FACE_TILT_MAX = 0.45     # |vertical component| of a pushing face normal (0.42 = sin 25 deg for tilted grasps)
CORRIDOR_CLEAR = 0.006  # clearance from B kept on transit segments of a corridor (m)

# xArm gripper envelope in the TCP frame when closed on a 2 cm handle (measured from the collision meshes):
GRIPPER_OBBS = [((0.0, 0.0, -0.033), (0.017, 0.040, 0.036)),      # fingers
                ((0.0, 0.0, -0.10), (0.017, 0.058, 0.035)),       # knuckles / linkage
                ((0.0, 0.0, -0.13), (0.038, 0.052, 0.05))]        # gripper body


# ----------------------------------------------------------------------------- oriented boxes
def obbs_of(boxes: list[Box], M: np.ndarray):
    """World OBBs (centre, R, half) of compound boxes under pose M."""
    out = []
    for b in boxes:
        R = M[:3, :3] @ quat_to_mat(b.quat)
        out.append((M[:3, :3] @ np.asarray(b.pos) + M[:3, 3], R, np.asarray(b.half)))
    return out


def obb_overlap(a, b, margin=MARGIN) -> bool:
    ca, Ra, ha = a
    cb, Rb, hb = b
    ha = ha + margin
    d = cb - ca
    axes = [Ra[:, i] for i in range(3)] + [Rb[:, i] for i in range(3)]
    for i in range(3):
        for j in range(3):
            c = np.cross(Ra[:, i], Rb[:, j])
            n = np.linalg.norm(c)
            if n > 1e-6:
                axes.append(c / n)
    for ax in axes:
        ra = np.sum(ha * np.abs(Ra.T @ ax))
        rb = np.sum(hb * np.abs(Rb.T @ ax))
        if abs(d @ ax) > ra + rb:
            return False
    return True


def _aabb(obbs):
    c = np.array([o[0] for o in obbs])
    e = np.array([np.abs(o[1]) @ o[2] for o in obbs])
    return c - e, c + e


def any_overlap(A, B, margin=MARGIN, B_aabb=None) -> bool:
    if not A or not B:
        return False
    alo, ahi = _aabb(A)
    blo, bhi = B_aabb if B_aabb is not None else _aabb(B)
    hit = np.all((alo[:, None, :] <= bhi[None, :, :] + margin) & (blo[None, :, :] <= ahi[:, None, :] + margin), axis=2)
    for i, j in zip(*np.nonzero(hit)):
        if obb_overlap(A[i], B[j], margin):
            return True
    return False


def lowest_z(obbs) -> float:
    return min(float(c[2] - np.sum(h * np.abs(R[2, :]))) for c, R, h in obbs)


# ----------------------------------------------------------------------------- patches
@dataclass
class Patch:
    owner: str            # "B" or tool id
    box: int
    axis: int             # 0, 1, 2 of the box frame
    sign: int             # +1 / -1
    center: np.ndarray    # in owner frame
    normal: np.ndarray    # outward, owner frame
    extent: np.ndarray    # face half sizes (2,) in the two tangent directions
    tangents: np.ndarray  # (2, 3) owner frame

    sub: float = 0.0      # offset of a contact sub-patch along the face's horizontal tangent (fraction of extent)
    full_extent: np.ndarray | None = None
    full_center: np.ndarray | None = None

    @property
    def pid(self) -> str:
        tag = "" if not self.sub else ("@-" if self.sub < 0 else "@+")
        return f"{self.owner}:b{self.box}{'+-'[self.sign < 0]}{'xyz'[self.axis]}{tag}"

    @property
    def area(self) -> float:
        return float(4 * self.extent[0] * self.extent[1])


def box_patches(owner: str, boxes: list[Box]) -> list[Patch]:
    out = []
    for i, b in enumerate(boxes):
        R = quat_to_mat(b.quat)
        h = np.asarray(b.half)
        for a in range(3):
            for s in (1, -1):
                n = R[:, a] * s
                c = np.asarray(b.pos) + n * h[a]
                o = [k for k in range(3) if k != a]
                out.append(Patch(owner, i, a, s, c, n, h[o], np.stack([R[:, o[0]], R[:, o[1]]])))
    return out


def exposed(p: Patch, boxes: list[Box], probe=0.003) -> float:
    """Fraction of the face (5x5 sample grid) not covered by another box of the same body."""
    free = 0
    tot = 0
    for u in np.linspace(-0.8, 0.8, 5):
        for v in np.linspace(-0.8, 0.8, 5):
            q = p.center + p.normal * probe + p.tangents[0] * u * p.extent[0] + p.tangents[1] * v * p.extent[1]
            tot += 1
            hit = False
            for j, b in enumerate(boxes):
                if j == p.box:
                    continue
                R = quat_to_mat(b.quat)
                loc = R.T @ (q - np.asarray(b.pos))
                if np.all(np.abs(loc) <= np.asarray(b.half) + 1e-6):
                    hit = True
                    break
            free += not hit
    return free / tot


# ----------------------------------------------------------------------------- stage requirement (execution part)
@dataclass
class MotionReq:
    """Required B motion: SE(2) waypoints (x, y, yaw) of B in the world, the first being the current pose."""
    waypoints: list
    pivot: tuple | None = None         # for rotations: world point about which B turns (informative)
    min_alignment: float = 0.80        # cos of the max angle between push direction and contact-point motion
    press: float = 0.004               # push this much beyond the last waypoint (m)
    tool_rotates: bool = True          # tool follows B rigidly (True) or only translates with the contact point
    allow_press: bool = False          # also consider press-and-drag on B's top face (friction, no edge needed)
    leave_tool: bool = False           # release the tool at the end of the push and leave it in place (a prop)
    checkpoint: int | None = None      # waypoint index at which an intermediate stage is evaluated (unstable states)
    skill: dict = field(default_factory=dict)   # execution parameters of the groove-turn primitive (RL / tuning)


@dataclass
class Candidate:
    tool_id: str
    grasp: Grasp
    flip: bool
    tool_patch: Patch
    b_patch: Patch
    feasible: bool = False
    reason: str = ""
    features: dict = field(default_factory=dict)
    path: list = field(default_factory=list)       # list of (T_world_tool, phase, speed)
    retreat: list = field(default_factory=list)
    mode: str = "face"                             # "face" (one-sided push) or "slot" (two-sided groove engagement)
    leave_tool: bool = False                       # release the tool in place at the end (prop)

    @property
    def cid(self) -> str:
        if self.mode == "slot":
            return f"{self.tool_id}|{self.grasp.grasp_id}{'|flip' if self.flip else ''}|{self.tool_id}:b{self.tool_patch.box}|slot"
        return f"{self.tool_id}|{self.grasp.grasp_id}{'|flip' if self.flip else ''}|{self.tool_patch.pid}|{self.b_patch.pid}"


def T_tcp_tool(grasp: Grasp, flip: bool) -> np.ndarray:
    if grasp.mode == "bare":
        M = np.eye(4)
        M[:3, :3] = np.array([[1, 0, 0], [0, -1, 0], [0, 0, -1]], float)      # tool z up = -TCP z
        return M if not flip else T((0, 0, 0), (0, 0, 0, 1)) @ M
    M = grasp.T_tcp_tool()
    if flip:
        M = T((0, 0, 0), (0, 0, 0, 1)) @ M          # 180 deg about the approach axis
    return M


def gripper_obbs(T_world_tool: np.ndarray, Ttt: np.ndarray, skip_fingers: bool = False):
    Tw_tcp = T_world_tool @ inv(Ttt)
    obbs = GRIPPER_OBBS[1:] if skip_fingers else GRIPPER_OBBS
    return [(Tw_tcp[:3, :3] @ np.asarray(c) + Tw_tcp[:3, 3], Tw_tcp[:3, :3], np.asarray(h)) for c, h in obbs]


def b_pose(wp) -> np.ndarray:
    x, y, yaw = wp[:3]
    return T((x, y, 0.0), (np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)))


class Planner:
    def __init__(self, fixture_boxes_world: list, b_boxes: list[Box], b_z: float, reach_fn=None, extra_obbs=(),
                 phys: dict | None = None):
        """fixture_boxes_world: list of (Box, M_world_part). b_boxes in B frame; b_z: height of B's frame origin.
        reach_fn(T_world_tcp) -> bool screens kinematic reachability (IK) of every corridor / push waypoint."""
        self.reach_fn = reach_fn
        self.phys = phys or {}
        self.fix = []
        for bx, M in fixture_boxes_world:
            self.fix += obbs_of([bx], M)
        self.fix += list(extra_obbs)          # e.g. a tool left behind as a prop in an earlier stage
        self.fix_aabb = _aabb(self.fix)
        self.z_safe = max(Z_SAFE_MIN, float(self.fix_aabb[1][:, 2].max()) + 0.03)
        self.b_boxes = b_boxes
        self.b_z = b_z
        self.b_patches = []
        for p in box_patches("B", b_boxes):
            if exposed(p, b_boxes) <= 0.3 or p.normal[2] > 0.2:
                continue
            if p.normal[2] < -0.8:            # underside: centre + four edge-near sub-patches
                for k in range(2):
                    for u in (-0.8, 0.8):
                        q = Patch(p.owner, p.box, p.axis, p.sign, p.center + p.tangents[k] * u * p.extent[k], p.normal,
                                  p.extent.copy(), p.tangents)
                        q.extent[k] = p.extent[k] * 0.2
                        q.sub = float(u) * (k + 1)
                        q.full_extent = p.extent.copy()
                        q.full_center = p.center.copy()
                        self.b_patches.append(q)
                continue
            k = int(np.argmin([abs(t[2]) for t in p.tangents]))          # horizontal tangent of the face
            for u in (-0.6, 0.0, 0.6):
                if u and p.extent[k] < 0.015:
                    continue
                q = Patch(p.owner, p.box, p.axis, p.sign, p.center + p.tangents[k] * u * p.extent[k], p.normal,
                          p.extent.copy(), p.tangents)
                q.extent[k] = p.extent[k] * 0.4 if u else p.extent[k]
                q.sub = float(u)
                self.b_patches.append(q)

    def physics(self, mode, M_tool, Ttt, c_w, d_w, tool, req) -> dict:
        if not self.phys:
            return {}
        from bdex.affordances.physics import physics_features
        return physics_features(mode, M_tool @ inv(Ttt), np.asarray(c_w), np.asarray(d_w), tool, self.phys,
                                "rotate" if req.pivot is not None else "translate")

    def B_world(self, wp) -> np.ndarray:
        if isinstance(wp, np.ndarray) and wp.shape == (4, 4):
            return wp
        M = b_pose(wp)
        M[2, 3] = self.b_z
        return M

    # ---- object-centric: which faces of B can produce the required motion
    def usable_b_patches(self, req: MotionReq):
        M0, M1 = self.B_world(req.waypoints[0]), self.B_world(req.waypoints[min(1, len(req.waypoints) - 1)])
        out = []
        for p in self.b_patches:
            c0 = M0[:3, :3] @ p.center + M0[:3, 3]
            c1 = M1[:3, :3] @ p.center + M1[:3, 3]
            v = c1 - c0
            if np.linalg.norm(v) < 1e-6:
                continue
            n_w = M0[:3, :3] @ p.normal
            align = float(-n_w @ v / np.linalg.norm(v))
            if align >= req.min_alignment:
                out.append((p, align))
        return out

    # ---- tool pose that puts tool face on B face at waypoint wp
    def contact_pose(self, tool: Tool, tp: Patch, bp: Patch, Ttt: np.ndarray, wp, dz: float = 0.0, dl: float = 0.0):
        MB = self.B_world(wp)
        n_w = MB[:3, :3] @ bp.normal
        c_w = MB[:3, :3] @ bp.center + MB[:3, 3]
        m = Ttt[:3, :3] @ tp.normal                  # tool face normal in the TCP frame
        if abs(m[2]) > FACE_TILT_MAX:
            return None
        target = -n_w[:2]
        phi = np.arctan2(target[1], target[0]) - np.arctan2(-m[1], m[0])
        Tw_tcp = top_down((0, 0, 0), phi)
        Tw_tool = Tw_tcp @ Ttt
        R = Tw_tool[:3, :3]
        # tool face centre onto the contact point, lateral offset kept at the B face centre
        p = c_w + n_w * 0.0005 - R @ tp.center
        p[2] += dz
        if dl:
            lat = np.cross([0, 0, 1.0], n_w)
            p += lat / max(np.linalg.norm(lat), 1e-9) * dl
        M = np.eye(4)
        M[:3, :3] = R
        M[:3, 3] = p
        return M, n_w, c_w

    def engagement(self, tool: Tool, tp: Patch, M_tool: np.ndarray, bp: Patch, MB: np.ndarray) -> float:
        """Vertical overlap of the tool face with the B face (m)."""
        def zspan(c, tang, ext):
            r = sum(abs(t[2]) * e for t, e in zip(tang, ext))
            return c[2] - r, c[2] + r
        ct = M_tool[:3, :3] @ tp.center + M_tool[:3, 3]
        tt = (M_tool[:3, :3] @ tp.tangents.T).T
        cb = MB[:3, :3] @ bp.center + MB[:3, 3]
        tb = (MB[:3, :3] @ bp.tangents.T).T
        a0, a1 = zspan(ct, tt, tp.extent)
        b0, b1 = zspan(cb, tb, bp.extent)
        return max(0.0, min(a1, b1) - max(a0, b0))

    def collides(self, tool: Tool, M_tool, Ttt, wp_B, with_B=True, b_margin=0.0005, fix_margin=MARGIN) -> str:
        to = obbs_of(tool.shape.boxes, M_tool)
        go = gripper_obbs(M_tool, Ttt)
        if lowest_z(to) < -0.0005:
            return "tool_below_table"
        if lowest_z(go) < 0.002:
            return "gripper_below_table"
        if any_overlap(to + go, self.fix, margin=fix_margin, B_aabb=self.fix_aabb):
            return "fixture"
        if with_B and any_overlap(to + go, obbs_of(self.b_boxes, self.B_world(wp_B)), margin=b_margin):
            return "target"
        return ""

    def push_free(self, tool, poses, Ttt, step=0.004) -> bool:
        """Swept check of a push path (consecutive tool poses, position-interpolated) against fixtures only."""
        for Ma, Mb in zip(poses[:-1], poses[1:]):
            n = max(2, int(np.linalg.norm(Mb[:3, 3] - Ma[:3, 3]) / step) + 1)
            for s_ in np.linspace(0, 1, n):
                M = Mb.copy() if s_ > 0.5 else Ma.copy()
                M[:3, 3] = Ma[:3, 3] + s_ * (Mb[:3, 3] - Ma[:3, 3])
                if any_overlap(obbs_of(tool.shape.boxes, M) + gripper_obbs(M, Ttt), self.fix, margin=0.0,
                               B_aabb=self.fix_aabb):
                    return False
        return True

    def seg_free(self, tool, Ma, Mb, Ttt, wp_B, with_B=True, step=0.006, b_margin=0.0005) -> str:
        n = max(2, int(np.linalg.norm(Mb[:3, 3] - Ma[:3, 3]) / step) + 1)
        for s in np.linspace(0, 1, n):
            M = Ma.copy()
            M[:3, 3] = Ma[:3, 3] + s * (Mb[:3, 3] - Ma[:3, 3])
            r = self.collides(tool, M, Ttt, wp_B, with_B, b_margin)
            if r:
                return r
        return ""

    # ---- full candidate evaluation
    def evaluate(self, tool: Tool, grasp: Grasp, flip: bool, tp: Patch, bp: Patch, align: float, req: MotionReq) -> Candidate:
        c = Candidate(tool.tool_id, grasp, flip, tp, bp)
        Ttt = T_tcp_tool(grasp, flip)
        wp0 = req.waypoints[0]
        MB0 = self.B_world(wp0)
        r = self.contact_pose(tool, tp, bp, Ttt, wp0)
        if r is None:
            c.reason = "face_not_horizontal_in_grasp"
            return c
        # lowest collision-free contact height with enough engagement
        best = None
        hit = ""
        # the contact may sit anywhere along the tool face's vertical span: coarse scan upward, then refine down
        M_, _n, _c = self.contact_pose(tool, tp, bp, Ttt, wp0)
        tz = M_[:3, :3] @ tp.tangents.T
        v_half = float(sum(abs(tz[2, k]) * tp.extent[k] for k in range(2)))

        # lateral placement of the tool face along the shared horizontal tangent (keeps contact, avoids obstacles)
        th = Ttt[:3, :3] @ tp.tangents.T
        h_half = float(max(np.hypot(th[0, k], th[1, k]) * tp.extent[k] for k in range(2)))
        dls = [0.0] + [sg * f * h_half for f in (0.5, 0.9) for sg in (-1, 1)]
        dl_cur = [0.0]

        M0_, n0_, c0_ = M_, _n, _c = self.contact_pose(tool, tp, bp, Ttt, wp0)
        lat0 = np.array([-n0_[1], n0_[0], 0.0])
        lat0 = lat0 / max(np.linalg.norm(lat0), 1e-9)

        # required vertical overlap: 4 mm, or 80 % of the thinner of the two faces (thin rulers / cards on a phone)
        bz = MB0[:3, :3] @ bp.tangents.T
        b_vhalf = float(sum(abs(bz[2, k]) * bp.extent[k] for k in range(2)))
        eng_min = min(MIN_ENGAGE, 0.8 * 2 * min(v_half, b_vhalf))

        def try_dz(dz):
            M = M0_.copy()
            M[2, 3] += dz
            M[:3, 3] += lat0 * dl_cur[0]
            n_w, c_w = n0_, c0_
            eng = self.engagement(tool, tp, M, bp, MB0)
            if eng < eng_min:
                return None, ""
            Mo = M.copy()
            Mo[:3, 3] += n_w * 0.0015
            h = self.collides(tool, Mo, Ttt, wp0)
            return (None, h) if h else ((M, n_w, c_w, eng, dz), "")

        coarse = None
        for dl in dls:
            dl_cur[0] = dl
            for dz in np.arange(-v_half - 0.01, v_half + 0.035, 0.002):
                r, h = try_dz(dz)
                hit = h or hit
                if r is not None:
                    coarse = dz
                    best = r
                    break
            if coarse is not None:
                break
        if coarse is not None:
            for dz in np.arange(coarse - 0.0005, coarse - 0.002, -0.0005):
                r, _ = try_dz(dz)
                if r is None:
                    break
                best = r
        if best is None:
            c.reason = "no_engaging_contact_pose" + (f":{hit}" if hit else ":face_cannot_reach_B_face_height")
            return c
        M, n_w, c_w, eng, dz = best
        f = dict(align=align, engage=eng, tool_face_area=tp.area, tool_face_exposed=exposed(tp, tool.shape.boxes),
                 tool_mass=tool.mass, grasp_s=grasp.s, pencil=float(grasp.mode == "pencil"), dz=dz)
        # lever arm from the grasp to the contact (torque the grasp must resist)
        Tw_tcp = M @ inv(Ttt)
        f["lever_arm"] = float(np.linalg.norm((c_w - Tw_tcp[:3, 3])[:2]))
        f["lever_vert"] = float(Tw_tcp[2, 3] - c_w[2])
        pre = None
        for so in (STANDOFF, 0.008, 0.005, 0.003, 0.0015, 0.0):
            cand_pre = M.copy()
            cand_pre[:3, 3] += n_w * so
            if not self.collides(tool, cand_pre, Ttt, wp0):
                pre = cand_pre
                break
        if pre is None:
            c.reason = "no_standoff"
            c.features = f
            return c
        f["standoff"] = float(np.linalg.norm(pre[:3, 3] - M[:3, 3]))
        # approach corridors: (a) straight down from transit height; (b) over B then down; (c) horizontal along n
        corridors = []
        up = pre.copy()
        up[:3, 3][2] = pre[2, 3] + (self.z_safe - lowest_z(obbs_of(tool.shape.boxes, pre)))
        corridors.append(("drop", [up, pre]))
        lo, hi_ = np.min([b.corners() for b in self.b_boxes], axis=(0, 1)), np.max([b.corners() for b in self.b_boxes], axis=(0, 1))
        ext = float(np.abs(MB0[:3, :3].T @ n_w) @ ((hi_ - lo) / 2))          # B half-extent along n
        for h in np.arange(0.0, 0.05, 0.002):
            hi = pre.copy()
            hi[2, 3] += h
            over = hi.copy()
            over[:3, 3] -= n_w * (2 * ext + STANDOFF + 0.05)
            over_up = over.copy()
            over_up[2, 3] += self.z_safe - lowest_z(obbs_of(tool.shape.boxes, over))
            corridors.append((f"over_h{h * 1000:.0f}", [over_up, over, hi, pre]))
        side = pre.copy()
        side[:3, 3] += n_w * 0.10
        side_up = side.copy()
        side_up[2, 3] += self.z_safe - lowest_z(obbs_of(tool.shape.boxes, side))
        corridors.append(("side", [side_up, side, pre]))
        # horizontal entry at contact height from outside an overhang (under furniture / shelves): slide in along one
        # of B's horizontal axes from 22 cm away
        yB = np.arctan2(MB0[1, 0], MB0[0, 0])
        for k in range(4):
            e = np.array([np.cos(yB + k * np.pi / 2), np.sin(yB + k * np.pi / 2), 0.0])
            if e @ n_w > 0.5:                 # entering from inside B
                continue
            ent = pre.copy()
            ent[:3, 3] -= e * 0.22
            ent_up = ent.copy()
            ent_up[2, 3] += self.z_safe - lowest_z(obbs_of(tool.shape.boxes, ent))
            corridors.append((f"front{k}", [ent_up, ent, pre]))
        chosen = None
        why = {}
        for name, wps in corridors:
            bad = ""
            for k, (a, b) in enumerate(zip(wps[:-1], wps[1:])):
                # transit segments keep CORRIDOR_CLEAR from B (tracking error under load is ~3 mm); the last
                # segment (onto the pre-contact pose) only needs to be collision free
                bad = self.seg_free(tool, a, b, Ttt, wp0, b_margin=CORRIDOR_CLEAR if k < len(wps) - 2 else 0.0005)
                if bad:
                    break
            if not bad:
                bad = self.collides(tool, wps[0], Ttt, wp0)
            if not bad:
                chosen = (name, wps)
                break
            why[name.split("_")[0]] = bad
        if chosen is None:
            c.reason = "no_corridor:" + ",".join(f"{k}={v}" for k, v in why.items())
            c.features = f
            return c
        f["corridor"] = chosen[0]
        f["corridor_over"] = float(chosen[0].startswith("over"))
        # push path: the contact point follows B; tool yaw follows B's yaw
        push = []
        for wp in req.waypoints[1:]:
            if req.tool_rotates:
                Mi = self.B_world(wp) @ inv(MB0) @ M
            else:                          # the tool only translates with the B contact point (no wrist rotation)
                MBi = self.B_world(wp)
                Mi = M.copy()
                Mi[:3, 3] += (MBi[:3, :3] @ bp.center + MBi[:3, 3]) - c_w
            push.append(Mi)
        if push:
            d = push[-1][:3, 3] - (push[-2][:3, 3] if len(push) > 1 else M[:3, 3])
            if np.linalg.norm(d) > 1e-6:
                push[-1] = push[-1].copy()
                push[-1][:3, 3] += d / np.linalg.norm(d) * req.press
        # screen the swept push path against fixtures only (B moves with the tool)
        if not self.push_free(tool, [M] + push, Ttt):
            c.reason = "push_path_hits_fixture"
            c.features = f
            return c
        if self.reach_fn is not None:
            for w in list(chosen[1]) + [M] + push:
                if not self.reach_fn(w @ inv(Ttt)):
                    c.reason = "ik_unreachable"
                    c.features = f
                    return c
        c.path = [(w, "approach", 0.12) for w in chosen[1]] + [(M, "contact", 0.03)] + [(w, "push", 0.04) for w in push]
        # retreat: back off along the final normal, then reverse the corridor shifted by B's displacement
        last = push[-1] if push else M
        Mshift = self.B_world(req.waypoints[-1]) @ inv(MB0)
        n_last = Mshift[:3, :3] @ n_w
        back = last.copy()
        back[:3, 3] += n_last * 0.02
        rev = [Mshift @ w for w in reversed(chosen[1][:-1])]
        # prefer the shortest straight back-off along the face normal after which the tool can lift vertically
        wpE = req.waypoints[-1]
        lift_route = None
        for d in np.arange(0.02, 0.16, 0.01):
            b = last.copy()
            b[:3, 3] += n_last * d
            upb = b.copy()
            upb[2, 3] += max(0.0, self.z_safe - lowest_z(obbs_of(tool.shape.boxes, b)))
            if not self.seg_free(tool, last, b, Ttt, wpE, with_B=False) and \
                    not self.seg_free(tool, b, upb, Ttt, wpE, b_margin=CORRIDOR_CLEAR):
                lift_route = [(b, "retreat", 0.05), (upb, "retreat", 0.12)]
                break
        if lift_route is None:
            lift_route = [(back, "retreat", 0.06)] + [(w, "retreat", 0.12) for w in rev]
        c.retreat = lift_route
        f["push_len"] = float(sum(np.linalg.norm(b[:3, 3] - a[:3, 3]) for a, b in zip([M] + push[:-1], push)))
        f.update(self.physics("face", M, Ttt, c_w, -n_w, tool, req))
        f.update(push_stability(tool, tp, M, bp, MB0, req))
        c.features = f
        c.feasible = True
        return c

    def enumerate(self, tools: list[Tool], grasps: list[Grasp], req: MotionReq, flips=(False, True)):
        bps = self.usable_b_patches(req)
        out = []
        # grooves on B can transmit a moment (two-sided engagement): considered when the stage requires a rotation
        if req.pivot is not None:
            for sl in find_slots(self.b_boxes):
                for tool in tools:
                    for g in tool_grasps(tool, grasps):
                        for fl in flips[:1]:
                            if grasp_self_collides(tool, T_tcp_tool(g, fl)):
                                continue
                            for bi in range(1, len(tool.shape.boxes)):
                                out.append(evaluate_slot(self, tool, g, fl, bi, sl, req))
        for tool in tools:
            tps = [p for p in box_patches(tool.tool_id, tool.shape.boxes) if exposed(p, tool.shape.boxes) >= 0.5]
            for g in tool_grasps(tool, grasps):
                for fl in flips:
                    Ttt = T_tcp_tool(g, fl)
                    if grasp_self_collides(tool, Ttt):
                        out.append(Candidate(tool.tool_id, g, fl, tps[0] if tps else None, None, reason="grasp_self_collision"))
                        continue
                    for tp in tps:
                        # the handle is under the fingers: its faces are not functional surfaces
                        if tp.box == tool.params.get("handle_box", 0):
                            continue
                        mz = (Ttt[:3, :3] @ tp.normal)[2]          # TCP z points down: mz = -1 means face up
                        if req.allow_press and mz > 0.9:             # face looking down: press-and-drag candidates
                            for bp in top_patches(self.b_boxes):
                                out.append(evaluate_press(self, tool, g, fl, tp, bp, req))
                        for bp, al in bps:
                            if bp.normal[2] < -0.8:
                                if mz < -0.9:
                                    out.append(evaluate_under(self, tool, g, fl, tp, bp, al, req))
                            elif abs(mz) <= FACE_TILT_MAX:
                                out.append(self.evaluate(tool, g, fl, tp, bp, al, req))
        return out


# ----------------------------------------------------------------------------- grasp kinematic feasibility
def grasp_self_collides(tool: Tool, Ttt: np.ndarray) -> bool:
    """The held tool must not pass through the gripper's own linkage/body (fingers excluded: they clamp the handle).
    E.g. a pencil grasp near the front of the handle puts the handle's tail ~10 cm up into the palm."""
    hb = tool.params.get("handle_box", 0)
    if hb is None:
        return False
    T_tool = Ttt                                   # tool pose in the TCP frame
    to = obbs_of(tool.shape.boxes, T_tool)
    body = [(np.asarray(c), np.eye(3), np.asarray(h)) for c, h in GRIPPER_OBBS[1:]]
    return any_overlap(to, body, margin=0.0)


# ----------------------------------------------------------------------------- B-side push stability
PUSH_OFFSET_SIGMA = 0.005   # expected lateral misalignment of the push line vs B's centre of friction (CoM + tracking)


def push_stability(tool: Tool, tp: Patch, M_tool: np.ndarray, bp: Patch, MB: np.ndarray, req: MotionReq) -> dict:
    """Width of the tool face that actually lies on B's face, measured along B's horizontal face tangent, and the
    resulting push-stability margin for translations: a flat contact of width w keeps B from rotating while the push
    line stays within it, i.e. for lateral misalignments up to w/2 (quasi-static pushing with a line contact);
    margin = (w/2) / sigma. Face pushes that turn B (pivot motions) are scored the same way."""
    k = int(np.argmin([abs(t[2]) for t in bp.tangents]))
    t_b = MB[:3, :3] @ bp.tangents[k]
    cb = MB[:3, :3] @ (getattr(bp, "full_center", None) if getattr(bp, "full_center", None) is not None else bp.center) + MB[:3, 3]
    ext_b = (getattr(bp, "full_extent", None) if getattr(bp, "full_extent", None) is not None else bp.extent)[k]
    sub = getattr(bp, "sub", 0.0) or 0.0
    if sub and getattr(bp, "full_extent", None) is None:      # sub-patches of side faces: use the whole face
        ext_b = bp.extent[k] / 0.4
        cb = MB[:3, :3] @ (bp.center - bp.tangents[k] * sub * ext_b) + MB[:3, 3]
    pts = []
    for u in (-1, 1):
        for v in (-1, 1):
            q = tp.center + tp.tangents[0] * u * tp.extent[0] + tp.tangents[1] * v * tp.extent[1]
            pts.append((M_tool[:3, :3] @ q + M_tool[:3, 3] - cb) @ t_b)
    lo, hi = max(min(pts), -ext_b), min(max(pts), ext_b)
    w = max(0.0, hi - lo)
    return dict(contact_width=float(w), push_margin=float(w / 2 / PUSH_OFFSET_SIGMA))


# ----------------------------------------------------------------------------- two-sided (slot / groove) engagement
@dataclass
class Slot:
    """A groove on B: two opposing parallel faces facing each other (B frame)."""
    center: np.ndarray      # mid-point between the faces, at the faces' vertical centre
    normal: np.ndarray      # unit normal across the groove (horizontal)
    axis: np.ndarray        # unit direction along the groove (horizontal)
    gap: float              # width across
    length: float           # free length along the groove
    z_lo: float             # groove floor and top (B frame)
    z_hi: float
    pid: str = ""


def find_slots(b_boxes: list[Box], max_gap=0.03) -> list[Slot]:
    P = [p for p in box_patches("B", b_boxes) if abs(p.normal[2]) < 0.2]
    out = []
    for i, a in enumerate(P):
        for b in P[i + 1:]:
            if a.box == b.box or a.normal @ b.normal > -0.99:
                continue
            g = float((b.center - a.center) @ a.normal)
            if not (0.0015 < g <= max_gap):
                continue
            axis = np.cross([0, 0, 1.0], a.normal)
            axis /= np.linalg.norm(axis)
            mid = (a.center + b.center) / 2
            # free length: sample along the axis on the mid-plane and keep the contiguous free interval through mid
            free = []
            for t in np.linspace(-0.08, 0.08, 161):
                q = mid + axis * t
                inside = False
                for bx in b_boxes:
                    loc = quat_to_mat(bx.quat).T @ (q - np.asarray(bx.pos))
                    if np.all(np.abs(loc) <= np.asarray(bx.half) - 1e-5):
                        inside = True
                        break
                free.append(not inside)
            free = np.array(free)
            k0 = 80
            if not free[k0]:
                continue
            lo = k0
            while lo > 0 and free[lo - 1]:
                lo -= 1
            hi = k0
            while hi < 160 and free[hi + 1]:
                hi += 1
            if lo == 0 or hi == 160:          # open-ended: a step or the outside of B, not a groove
                continue
            length = (hi - lo) * 0.001
            zr = sum(abs(t[2]) * e for t, e in zip(a.tangents, a.extent))
            ctr = mid + axis * ((lo + hi) / 2 - 80) * 0.001
            out.append(Slot(ctr, a.normal.copy(), axis, g, length, mid[2] - zr, mid[2] + zr, f"slot[{a.pid}|{b.pid}]"))
    return out


INSERT_SIGMA_RAD = 0.005     # held-object angular placement error (rad): 75th pct of measured tip error / tip lever (D-23)
INSERT_SIGMA_M = 0.00005     # translational floor (m)


def _rz(a: float) -> np.ndarray:
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def _box_world_dims(box: Box, R_tool: np.ndarray):
    """Horizontal footprint of a tool box under tool orientation R_tool: (thin dim, wide dim, unit wide axis,
    vertical half extent). None if the box is not upright (one axis vertical)."""
    R = R_tool @ quat_to_mat(box.quat)
    h = np.asarray(box.half)
    vert = int(np.argmax(np.abs(R[2, :])))
    if abs(R[2, vert]) < 0.95:
        return None
    hz = [k for k in range(3) if k != vert]
    k_thin, k_wide = sorted(hz, key=lambda k: h[k])
    ax = R[:, k_wide].copy()
    ax[2] = 0
    return 2 * h[k_thin], 2 * h[k_wide], ax / np.linalg.norm(ax), h[vert]


def evaluate_slot(planner: "Planner", tool: Tool, grasp: Grasp, flip: bool, bi: int, slot: Slot, req: MotionReq) -> Candidate:
    """Insert tool box `bi` into the groove (centred, aligned) and turn it with B about the groove centre."""
    tp = Patch(tool.tool_id, bi, 2, -1, np.asarray(tool.shape.boxes[bi].pos), np.zeros(3), np.zeros(2), np.zeros((2, 3)))
    bp = Patch("B", -1, 0, 1, slot.center, slot.normal, np.array([slot.length / 2, (slot.z_hi - slot.z_lo) / 2]),
               np.stack([slot.axis, np.array([0, 0, 1.0])]))
    c = Candidate(tool.tool_id, grasp, flip, tp, bp)
    c.mode = "slot"
    Ttt = T_tcp_tool(grasp, flip)
    wp0 = req.waypoints[0]
    MB0 = planner.B_world(wp0)
    R0 = top_down((0, 0, 0), 0.0)[:3, :3] @ Ttt[:3, :3]
    d = _box_world_dims(tool.shape.boxes[bi], R0)
    if d is None:
        c.reason = "slot:part_not_upright_in_grasp"
        return c
    thin, wide, ax_tool, hv = d
    f = dict(slot_gap=slot.gap, slot_len=slot.length, part_thin=thin, part_wide=wide, fit_clear=slot.gap - thin,
             fill_ratio=min(wide, slot.length) / slot.length, grasp_s=grasp.s, pencil=float(grasp.mode == "pencil"),
             tool_mass=tool.mass, align=1.0)
    if thin > slot.gap - 0.0008:
        c.reason = "slot:part_too_thick"
        c.features = f
        return c
    if wide > slot.length - 0.001:
        c.reason = "slot:part_too_wide"
        c.features = f
        return c
    # yaw so that the part's wide axis lies along the groove
    ax_slot = MB0[:3, :3] @ slot.axis
    phi = np.arctan2(ax_slot[1], ax_slot[0]) - np.arctan2(ax_tool[1], ax_tool[0])
    # skill parameters (defaults = the analytical primitive): engagement depth fraction, offset along the groove
    # (fraction of the free play), tool-orientation follow fraction (1 = rigid twist, 0 = translate like a crank pin)
    sk = req.skill or {}
    depth, follow, v_turn = sk.get("depth", 1.0), sk.get("follow", 1.0), sk.get("speed", 0.03)
    room = max(0.0, (slot.length - wide) / 2 - 0.0005)
    shift = ax_slot * float(np.clip(sk.get("offset", 0.0), -1, 1)) * room
    best = None
    for ph in (phi, phi + np.pi):
        Tw_tcp = top_down((0, 0, 0), ph)
        R = (Tw_tcp @ Ttt)[:3, :3]
        bc = R @ np.asarray(tool.shape.boxes[bi].pos)
        sc = MB0[:3, :3] @ slot.center + MB0[:3, 3] + shift
        floor = MB0[2, 3] + slot.z_lo
        M = np.eye(4)
        M[:3, :3] = R
        M[:3, 3] = sc - bc
        M[2, 3] = floor + 0.0015 + hv - bc[2]
        if planner.collides(tool, M, Ttt, wp0, b_margin=0.0):
            continue
        best = M
        break
    if best is None:
        c.reason = "slot:insert_pose_collides"
        c.features = f
        return c
    M = best
    f["insert_depth"] = float(min(slot.z_hi - slot.z_lo, 2 * hv) - 0.0015)
    # insertion precision (D-23): the part's tip error grows with its lever from the grasp; a groove only accepts
    # the part if that error is below half the clearance (sigma calibrated in free space, scripts/measure_tip_error.py)
    bx = tool.shape.boxes[bi]
    corners = np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]) * np.asarray(bx.half)
    cw = (M[:3, :3] @ (quat_to_mat(bx.quat) @ corners.T + np.asarray(bx.pos)[:, None])).T + M[:3, 3]
    tip = cw[cw[:, 2] <= cw[:, 2].min() + 1e-4].mean(0)               # the inserted (lowest) end of the part
    lever = float(np.linalg.norm(tip - (M @ inv(Ttt))[:3, 3]))
    f["tip_lever"] = lever
    f["ins_margin"] = float((slot.gap - thin) / 2 / (INSERT_SIGMA_RAD * lever + INSERT_SIGMA_M))
    if depth < 1.0:
        M[2, 3] += (1.0 - max(depth, 0.2)) * f["insert_depth"]
    up = M.copy()
    up[2, 3] += planner.z_safe - lowest_z(obbs_of(tool.shape.boxes, M))
    above = M.copy()
    above[2, 3] += 0.012
    for a, b in ((up, above), (above, M)):
        if planner.seg_free(tool, a, b, Ttt, wp0, b_margin=0.0):
            c.reason = "slot:no_vertical_corridor"
            c.features = f
            return c
    push = [planner.B_world(wp) @ inv(MB0) @ M for wp in req.waypoints[1:]]
    if follow < 1.0:          # the part centre moves with B, the tool turns only by `follow` of B's rotation
        y0 = req.waypoints[0][2]
        for k, wp in enumerate(req.waypoints[1:]):
            push[k][:3, :3] = _rz(follow * (wp[2] - y0)) @ M[:3, :3]
    if not planner.push_free(tool, [M] + push, Ttt):
        c.reason = "push_path_hits_fixture"
        c.features = f
        return c
    if planner.reach_fn is not None:
        for w in [up, above, M] + push:
            if not planner.reach_fn(w @ inv(Ttt)):
                c.reason = "ik_unreachable"
                c.features = f
                return c
    last = push[-1] if push else M
    lift = last.copy()
    lift[2, 3] = up[2, 3]
    c.path = [(up, "approach", 0.12), (above, "approach", 0.05), (M, "insert", 0.02)] + [(w, "turn", v_turn) for w in push]
    c.retreat = [(lift, "retreat", 0.08)]
    f["corridor"] = "drop"
    f["corridor_over"] = 0.0
    f["push_len"] = 0.0
    f.update(planner.physics("slot", M, Ttt, MB0[:3, :3] @ slot.center + MB0[:3, 3], np.zeros(3), tool, req))
    # B side of a groove: the part transmits a couple with lever ~ its width / 2 (same misalignment scale as pushes)
    f.update(contact_width=float(min(wide, slot.length)), push_margin=float(min(wide, slot.length) / 2 / PUSH_OFFSET_SIGMA))
    c.features = f
    c.feasible = True
    return c


# ----------------------------------------------------------------------------- lifting from below (underside contact)
def _footprint_overlap(tool, tp: Patch, M_tool, bp: Patch, MB) -> float:
    """Area (m^2) of the tool face lying under the B face (grid sampling)."""
    n = 9
    inside = 0
    MBi = inv(MB)
    for u in np.linspace(-1, 1, n):
        for v in np.linspace(-1, 1, n):
            q = tp.center + tp.tangents[0] * u * tp.extent[0] + tp.tangents[1] * v * tp.extent[1]
            qw = M_tool[:3, :3] @ q + M_tool[:3, 3]
            qb = MBi[:3, :3] @ qw + MBi[:3, 3]
            d = qb - bp.center
            a = abs(d @ bp.tangents[0]) <= bp.extent[0] / 0.2 * 1.0 if False else None
            # the underside patch is a sub-patch: test against the full underside face of B's box
            if abs(d @ bp.normal) < 0.006:
                inside += 1 if _in_full_face(qb, bp) else 0
    return inside / (n * n) * tp.area


def _in_full_face(qb, bp: Patch) -> bool:
    full_ext = bp.full_extent if getattr(bp, "full_extent", None) is not None else bp.extent
    c = bp.full_center if getattr(bp, "full_center", None) is not None else bp.center
    d = qb - c
    return abs(d @ bp.tangents[0]) <= full_ext[0] and abs(d @ bp.tangents[1]) <= full_ext[1]


def evaluate_under(planner: "Planner", tool: Tool, grasp: Grasp, flip: bool, tp: Patch, bp: Patch, align: float,
                   req: MotionReq) -> Candidate:
    """Slide a tool face (facing up) under a B underside region, then move with the contact point."""
    c = Candidate(tool.tool_id, grasp, flip, tp, bp)
    c.mode = "under"
    Ttt = T_tcp_tool(grasp, flip)
    wp0 = req.waypoints[0]
    MB0 = planner.B_world(wp0)
    n_w = MB0[:3, :3] @ bp.normal
    c_w = MB0[:3, :3] @ bp.center + MB0[:3, 3]
    f = dict(align=align, tool_face_area=tp.area, tool_face_exposed=exposed(tp, tool.shape.boxes), tool_mass=tool.mass,
             grasp_s=grasp.s, pencil=float(grasp.mode == "pencil"))
    reasons = {}
    yB = np.arctan2(MB0[1, 0], MB0[0, 0])
    for k in range(4):
        e = np.array([np.cos(yB + k * np.pi / 2), np.sin(yB + k * np.pi / 2), 0.0])   # entry direction along B's axes
        # yaw such that the tool's x axis (handle -> functional end) points along e
        R0 = (top_down((0, 0, 0), 0.0) @ Ttt)[:3, :3]
        tx = R0[:, 0]
        phi = np.arctan2(e[1], e[0]) - np.arctan2(tx[1], tx[0])
        R = (top_down((0, 0, 0), phi) @ Ttt)[:3, :3]
        if (R @ tp.normal)[2] < 0.9:
            reasons["face_not_up"] = 1
            continue
        side = np.cross([0, 0, 1.0], e)
        for back, lat in [(b_, l_) for b_ in np.arange(0.0, 1.0, 0.1) for l_ in (0.0, -0.005, 0.005)]:
            # tool face centre under the contact point, shifted back along -e and sideways
            p = c_w + n_w * 0.0008 - R @ tp.center - e * back * 2 * max(tp.extent) + side * lat
            M = np.eye(4)
            M[:3, :3] = R
            M[:3, 3] = p
            # centre the tool in the free gap below B (arm tracking error is a few mm): lower it by up to 3.5 mm
            # while its lowest point stays >= 1.5 mm above the table
            low = lowest_z(obbs_of(tool.shape.boxes, M))
            M[2, 3] -= max(0.0, min(0.0035, low - 0.0015))
            ov = _footprint_overlap(tool, tp, M, bp, MB0)
            if ov < 4e-5:
                reasons["no_overlap"] = 1
                continue
            h = planner.collides(tool, M, Ttt, wp0, b_margin=0.0, fix_margin=0.0003)
            if h:
                reasons[h] = 1
                continue
            entry = M.copy()
            entry[:3, 3] -= e * 0.15
            up = entry.copy()
            up[2, 3] += planner.z_safe - lowest_z(obbs_of(tool.shape.boxes, entry))
            bad = planner.seg_free(tool, up, entry, Ttt, wp0, b_margin=CORRIDOR_CLEAR) or \
                planner.collides(tool, up, Ttt, wp0)
            if not bad:
                # slide segment: fixtures with a small margin (the channel is only a few mm taller than the blade)
                n = 30
                for s_ in np.linspace(0, 1, n):
                    Ms = entry.copy()
                    Ms[:3, 3] = entry[:3, 3] + s_ * (M[:3, 3] - entry[:3, 3])
                    to = obbs_of(tool.shape.boxes, Ms)
                    go = gripper_obbs(Ms, Ttt)
                    if any_overlap(to + go, planner.fix, margin=0.0003, B_aabb=planner.fix_aabb) or lowest_z(to) < -0.0003:
                        bad = "slide_fixture"
                        break
                    if any_overlap(to + go, obbs_of(planner.b_boxes, MB0), margin=0.0):
                        bad = "slide_target"
                        break
            if bad:
                reasons[bad] = 1
                continue
            push = []
            for wp in req.waypoints[1:]:
                if req.tool_rotates:
                    push.append(planner.B_world(wp) @ inv(MB0) @ M)
                else:
                    Mi = planner.B_world(wp)
                    cw_i = Mi[:3, :3] @ bp.center + Mi[:3, 3]
                    Mt = M.copy()
                    Mt[:3, 3] += cw_i - c_w
                    push.append(Mt)
            hit = not planner.push_free(tool, [M] + push, Ttt)
            if hit:
                reasons["push_path_hits_fixture"] = 1
                continue
            if planner.reach_fn is not None and not all(planner.reach_fn(w @ inv(Ttt)) for w in [up, entry, M] + push):
                reasons["ik_unreachable"] = 1
                continue
            last = push[-1] if push else M
            out1 = last.copy()
            out1[:3, 3] -= e * 0.15
            out1[2, 3] = min(out1[2, 3], last[2, 3])
            down = last.copy()
            down[2, 3] -= 0.004
            out_up = out1.copy()
            out_up[2, 3] += 0.10
            ck = req.checkpoint
            c.path = [(up, "approach", 0.12), (entry, "approach", 0.08), (M, "slide_in", 0.03)] + \
                [(w, "push_ck" if ck is not None and i + 1 == ck else "push", 0.03) for i, w in enumerate(push)]
            c.retreat = [(down, "retreat", 0.03), (out1, "retreat", 0.06), (out_up, "retreat", 0.12)]
            if req.leave_tool:               # the tool stays under B as a prop; only the hand retreats (see rollout)
                c.leave_tool = True
                c.retreat = []
            f.update(planner.physics("under", M, Ttt, c_w, -n_w, tool, req))
            f.update(overlap_area=float(ov), entry_dir=float(k * 90), back=float(back), lat=float(lat), corridor="slide_in",
                     corridor_over=0.0, push_len=float(sum(np.linalg.norm(b[:3, 3] - a[:3, 3]) for a, b in zip([M] + push[:-1], push))))
            c.features = f
            c.feasible = True
            return c
    c.reason = "under:" + ",".join(sorted(reasons))
    c.features = f
    return c


# ----------------------------------------------------------------------------- press-and-drag (friction) on B's top
PRESS_DEPTH = 0.0015      # commanded interpenetration of the tool face into B's top face (sets the normal force)


def top_patches(b_boxes):
    return [p for p in box_patches("B", b_boxes) if p.normal[2] > 0.8 and exposed(p, b_boxes) > 0.5]


def evaluate_press(planner: "Planner", tool: Tool, grasp: Grasp, flip: bool, tp: Patch, bp: Patch,
                   req: MotionReq) -> Candidate:
    """Press a downward-facing tool face onto B's top face and drag B along the required motion by friction alone
    (no hook, no edge). Works only if friction tool-B beats friction B-floor under the press force: decided by
    physics, the planner only checks geometry (face overlap, corridors, reach)."""
    c = Candidate(tool.tool_id, grasp, flip, tp, bp)
    c.mode = "press"
    Ttt = T_tcp_tool(grasp, flip)
    wp0 = req.waypoints[0]
    MB0 = planner.B_world(wp0)
    c_w = MB0[:3, :3] @ bp.center + MB0[:3, 3]
    f = dict(align=1.0, tool_face_area=tp.area, tool_face_exposed=exposed(tp, tool.shape.boxes), tool_mass=tool.mass,
             tool_mu=tool.friction, grasp_s=grasp.s, pencil=float(grasp.mode == "pencil"))
    reasons = {}
    yB = np.arctan2(MB0[1, 0], MB0[0, 0])
    offs = [(u, v) for u in (0.0, -0.6, 0.6, -0.85, 0.85) for v in (0.0, -0.5, 0.5)]   # where on B's top face
    backs = (0.0, 0.35, 0.7)          # contact nearer the tool's tip: shift the tool back along its own axis
    Rk = {}
    for k in range(4):
        R = (top_down((0, 0, 0), yB + k * np.pi / 2) @ Ttt)[:3, :3]
        if (R @ tp.normal)[2] <= -0.9:
            Rk[k] = R
    if not Rk:
        c.reason = "press:face_not_down"
        c.features = f
        return c
    for k, (u, v), bk in [(k, o, b_) for k in Rk for o in offs for b_ in backs]:
        R = Rk[k]
        tcen = R @ tp.center
        cq = c_w + MB0[:3, :3] @ (bp.tangents[0] * u * bp.extent[0] + bp.tangents[1] * v * bp.extent[1])
        # tilted tools: lower the face so its lowest edge sits on B's top
        dzt = 0.0
        M = np.eye(4)
        M[:3, :3] = R
        M[:3, 3] = cq - tcen
        if bk:
            tx = R[:, 0].copy()
            tx[2] = 0
            tx /= max(np.linalg.norm(tx), 1e-9)
            ext_x = max(abs(R[:2, :] @ tp.tangents[i]).max() * tp.extent[i] for i in range(2))
            M[:3, 3] -= tx * bk * ext_x
        fz = []
        for uu in (-1, 1):
            for vv in (-1, 1):
                qf = R @ (tp.center + tp.tangents[0] * uu * tp.extent[0] + tp.tangents[1] * vv * tp.extent[1]) + M[:3, 3]
                fz.append(qf[2])
        dzt = cq[2] - min(fz)
        M[2, 3] += dzt - PRESS_DEPTH
        ov = _footprint_overlap_top(tool, tp, M, bp, MB0)
        if ov < 2e-4:                             # at least ~1.4 x 1.4 cm of pressing face on B
            reasons["small_overlap"] = 1
            continue
        # collisions: everything except the pressing box against B (fixtures, table, other tool parts, gripper)
        Mlift = M.copy()
        Mlift[2, 3] += PRESS_DEPTH + 0.001
        h = planner.collides(tool, Mlift, Ttt, wp0, b_margin=0.0)
        if h:
            reasons[h] = 1
            continue
        hover = Mlift.copy()
        hover[2, 3] += 0.004
        corridor = None
        for kk in range(4):
            e = np.array([np.cos(yB + kk * np.pi / 2), np.sin(yB + kk * np.pi / 2), 0.0])
            ent = hover.copy()
            ent[:3, 3] -= e * 0.22
            up = ent.copy()
            up[2, 3] += planner.z_safe - lowest_z(obbs_of(tool.shape.boxes, ent))
            if not planner.collides(tool, up, Ttt, wp0) and not planner.seg_free(tool, up, ent, Ttt, wp0, b_margin=CORRIDOR_CLEAR) \
                    and not planner.seg_free(tool, ent, hover, Ttt, wp0, b_margin=0.002):
                corridor = (f"press_front{kk}", [up, ent, hover])
                break
        if corridor is None:
            upv = hover.copy()
            upv[2, 3] += planner.z_safe - lowest_z(obbs_of(tool.shape.boxes, hover))
            if not planner.seg_free(tool, upv, hover, Ttt, wp0, b_margin=0.002):
                corridor = ("press_drop", [upv, hover])
        if corridor is None:
            reasons["no_corridor"] = 1
            continue
        push = []
        for wp in req.waypoints[1:]:
            Mi = planner.B_world(wp)
            Mt = M.copy()
            Mt[:3, 3] += (Mi[:3, :3] @ bp.center + Mi[:3, 3]) - c_w
            push.append(Mt)
        lifted = []
        for P in push:                       # screen the drag path with the face just above B (B moves along)
            Q = P.copy()
            Q[2, 3] += PRESS_DEPTH + 0.001
            lifted.append(Q)
        if not planner.push_free(tool, [Mlift] + lifted, Ttt):
            reasons["push_path_hits_fixture"] = 1
            continue
        if planner.reach_fn is not None and not all(planner.reach_fn(w @ inv(Ttt)) for w in corridor[1] + [M] + push):
            reasons["ik_unreachable"] = 1
            continue
        last = push[-1] if push else M
        rel = last.copy()
        rel[2, 3] += PRESS_DEPTH + 0.004
        Mshift = planner.B_world(req.waypoints[-1]) @ inv(MB0)
        rev = [Mshift @ w for w in reversed(corridor[1][:-1])]
        c.path = [(w, "approach", 0.10) for w in corridor[1]] + [(M, "press", 0.01)] + [(w, "drag", 0.03) for w in push]
        f.update(press_offset_u=float(u), press_offset_v=float(v), press_back=float(bk))
        c.retreat = [(rel, "retreat", 0.03)] + [(w, "retreat", 0.10) for w in rev]
        f.update(planner.physics("press", M, Ttt, cq, np.array([0, 0, -1.0]), tool, req))
        f.update(press_area=float(ov), corridor=corridor[0], corridor_over=0.0,
                 push_len=float(sum(np.linalg.norm(b[:3, 3] - a[:3, 3]) for a, b in zip([M] + push[:-1], push))))
        c.features = f
        c.feasible = True
        return c
    c.reason = "press:" + ",".join(sorted(reasons))
    c.features = f
    return c


_UV = np.stack(np.meshgrid(np.linspace(-1, 1, 9), np.linspace(-1, 1, 9)), -1).reshape(-1, 2)


def _footprint_overlap_top(tool, tp: Patch, M_tool, bp: Patch, MB) -> float:
    """Area (m^2) of the tool face lying on B's top face (vectorised 9 x 9 grid)."""
    q = tp.center + _UV[:, :1] * tp.tangents[0] * tp.extent[0] + _UV[:, 1:] * tp.tangents[1] * tp.extent[1]
    qw = q @ M_tool[:3, :3].T + M_tool[:3, 3]
    MBi = inv(MB)
    d = qw @ MBi[:3, :3].T + MBi[:3, 3] - bp.center
    ok = (np.abs(d @ bp.normal) < 0.004) & (np.abs(d @ bp.tangents[0]) <= bp.extent[0]) & \
        (np.abs(d @ bp.tangents[1]) <= bp.extent[1])
    return float(ok.mean() * tp.area)
