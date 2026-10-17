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

from bdex.assets.tools import Grasp, Tool
from bdex.execution.controller import top_down
from bdex.geometry import Box, T, inv, quat_to_mat

Z_SAFE = 0.13           # free-space transit height of the tool's lowest point (above every fixture)
STANDOFF = 0.012        # pre-contact back-off along the B face normal (m)
MIN_ENGAGE = 0.004      # vertical overlap between tool face and B face required for a usable contact (m)
MARGIN = 0.0015         # collision margin for screening (m)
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


def any_overlap(A, B, margin=MARGIN) -> bool:
    for a in A:
        for b in B:
            if np.linalg.norm(a[0] - b[0]) > np.linalg.norm(a[2]) + np.linalg.norm(b[2]) + margin:
                continue
            if obb_overlap(a, b, margin):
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

    @property
    def pid(self) -> str:
        return f"{self.owner}:b{self.box}{'+-'[self.sign < 0]}{'xyz'[self.axis]}"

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

    @property
    def cid(self) -> str:
        return f"{self.tool_id}|{self.grasp.grasp_id}{'|flip' if self.flip else ''}|{self.tool_patch.pid}|{self.b_patch.pid}"


def T_tcp_tool(grasp: Grasp, flip: bool) -> np.ndarray:
    M = grasp.T_tcp_tool()
    if flip:
        M = T((0, 0, 0), (0, 0, 0, 1)) @ M          # 180 deg about the approach axis
    return M


def gripper_obbs(T_world_tool: np.ndarray, Ttt: np.ndarray):
    Tw_tcp = T_world_tool @ inv(Ttt)
    return [(Tw_tcp[:3, :3] @ np.asarray(c) + Tw_tcp[:3, 3], Tw_tcp[:3, :3], np.asarray(h)) for c, h in GRIPPER_OBBS]


def b_pose(wp) -> np.ndarray:
    x, y, yaw = wp[:3]
    return T((x, y, 0.0), (np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)))


class Planner:
    def __init__(self, fixture_boxes_world: list, b_boxes: list[Box], b_z: float):
        """fixture_boxes_world: list of (Box, M_world_part). b_boxes in B frame; b_z: height of B's frame origin."""
        self.fix = []
        for bx, M in fixture_boxes_world:
            self.fix += obbs_of([bx], M)
        self.b_boxes = b_boxes
        self.b_z = b_z
        self.b_patches = [p for p in box_patches("B", b_boxes) if abs(p.normal[2]) < 0.2 and exposed(p, b_boxes) > 0.3]

    def B_world(self, wp) -> np.ndarray:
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
            v[2] = 0
            if np.linalg.norm(v) < 1e-6:
                continue
            n_w = M0[:3, :3] @ p.normal
            align = float(-n_w @ v / np.linalg.norm(v))
            if align >= req.min_alignment:
                out.append((p, align))
        return out

    # ---- tool pose that puts tool face on B face at waypoint wp
    def contact_pose(self, tool: Tool, tp: Patch, bp: Patch, Ttt: np.ndarray, wp, dz: float = 0.0):
        MB = self.B_world(wp)
        n_w = MB[:3, :3] @ bp.normal
        c_w = MB[:3, :3] @ bp.center + MB[:3, 3]
        m = Ttt[:3, :3] @ tp.normal                  # tool face normal in the TCP frame
        if abs(m[2]) > 0.2:
            return None
        target = -n_w[:2]
        phi = np.arctan2(target[1], target[0]) - np.arctan2(-m[1], m[0])
        Tw_tcp = top_down((0, 0, 0), phi)
        Tw_tool = Tw_tcp @ Ttt
        R = Tw_tool[:3, :3]
        # tool face centre onto the contact point, lateral offset kept at the B face centre
        p = c_w + n_w * 0.0005 - R @ tp.center
        p[2] += dz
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

    def collides(self, tool: Tool, M_tool, Ttt, wp_B, with_B=True, b_margin=0.0005) -> str:
        to = obbs_of(tool.shape.boxes, M_tool)
        go = gripper_obbs(M_tool, Ttt)
        if lowest_z(to) < -0.0005:
            return "tool_below_table"
        if lowest_z(go) < 0.002:
            return "gripper_below_table"
        if any_overlap(to + go, self.fix):
            return "fixture"
        if with_B and any_overlap(to + go, obbs_of(self.b_boxes, self.B_world(wp_B)), margin=b_margin):
            return "target"
        return ""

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
        for dz in np.arange(-0.02, 0.035, 0.001):
            M, n_w, c_w = self.contact_pose(tool, tp, bp, Ttt, wp0, dz)
            eng = self.engagement(tool, tp, M, bp, MB0)
            if eng < MIN_ENGAGE:
                continue
            Mo = M.copy()
            Mo[:3, 3] += n_w * 0.0015
            hit = self.collides(tool, Mo, Ttt, wp0)
            if not hit:
                best = (M, n_w, c_w, eng, dz)
                break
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
        pre = M.copy()
        pre[:3, 3] += n_w * STANDOFF
        # approach corridors: (a) straight down from transit height; (b) over B then down; (c) horizontal along n
        corridors = []
        up = pre.copy()
        up[:3, 3][2] = pre[2, 3] + (Z_SAFE - lowest_z(obbs_of(tool.shape.boxes, pre)))
        corridors.append(("drop", [up, pre]))
        lo, hi_ = np.min([b.corners() for b in self.b_boxes], axis=(0, 1)), np.max([b.corners() for b in self.b_boxes], axis=(0, 1))
        ext = float(np.abs(MB0[:3, :3].T @ n_w) @ ((hi_ - lo) / 2))          # B half-extent along n
        for h in np.arange(0.0, 0.05, 0.002):
            hi = pre.copy()
            hi[2, 3] += h
            over = hi.copy()
            over[:3, 3] -= n_w * (2 * ext + STANDOFF + 0.05)
            over_up = over.copy()
            over_up[2, 3] += Z_SAFE - lowest_z(obbs_of(tool.shape.boxes, over))
            corridors.append((f"over_h{h * 1000:.0f}", [over_up, over, hi, pre]))
        side = pre.copy()
        side[:3, 3] += n_w * 0.10
        side_up = side.copy()
        side_up[2, 3] += Z_SAFE - lowest_z(obbs_of(tool.shape.boxes, side))
        corridors.append(("side", [side_up, side, pre]))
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
            Mi = self.B_world(wp) @ inv(MB0) @ M
            push.append(Mi)
        if push:
            d = push[-1][:3, 3] - (push[-2][:3, 3] if len(push) > 1 else M[:3, 3])
            if np.linalg.norm(d) > 1e-6:
                push[-1] = push[-1].copy()
                push[-1][:3, 3] += d / np.linalg.norm(d) * req.press
        # screen the swept push path against fixtures only (B moves with the tool)
        for a, b in zip([M] + push[:-1], push):
            to = obbs_of(tool.shape.boxes, b)
            go = gripper_obbs(b, Ttt)
            if any_overlap(to + go, self.fix, margin=0.0):
                c.reason = "push_path_hits_fixture"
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
            upb[2, 3] += max(0.0, Z_SAFE - lowest_z(obbs_of(tool.shape.boxes, b)))
            if not self.seg_free(tool, last, b, Ttt, wpE, with_B=False) and \
                    not self.seg_free(tool, b, upb, Ttt, wpE, b_margin=CORRIDOR_CLEAR):
                lift_route = [(b, "retreat", 0.05), (upb, "retreat", 0.12)]
                break
        if lift_route is None:
            lift_route = [(back, "retreat", 0.06)] + [(w, "retreat", 0.12) for w in rev]
        c.retreat = lift_route
        f["push_len"] = float(sum(np.linalg.norm(b[:3, 3] - a[:3, 3]) for a, b in zip([M] + push[:-1], push)))
        c.features = f
        c.feasible = True
        return c

    def enumerate(self, tools: list[Tool], grasps: list[Grasp], req: MotionReq, flips=(False, True)):
        bps = self.usable_b_patches(req)
        out = []
        for tool in tools:
            tps = [p for p in box_patches(tool.tool_id, tool.shape.boxes) if exposed(p, tool.shape.boxes) >= 0.5]
            for g in grasps:
                for fl in flips:
                    Ttt = T_tcp_tool(g, fl)
                    for tp in tps:
                        if abs((Ttt[:3, :3] @ tp.normal)[2]) > 0.2:
                            continue
                        # the handle is under the fingers: its faces are not functional surfaces
                        if tp.box == 0:
                            continue
                        for bp, al in bps:
                            out.append(self.evaluate(tool, g, fl, tp, bp, al, req))
        return out
