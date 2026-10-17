"""Procedural everyday-like rigid tools built from boxes, plus the geometry-derived descriptors used for selection.

Every tool has a graspable handle (a 2 cm square bar along the tool x axis, centred at the tool origin) and a
functional part. The descriptors below are computed from the boxes only; the `family` string is kept for reporting
and for the *semantic* baseline, and is never read by the geometric / physical selection code.

Tool frame: x along the handle towards the functional end, z "up" when the tool rests on a table.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

import numpy as np

from bdex.geometry import Box, Compound

HANDLE_HALF = (0.05, 0.01, 0.01)


@dataclass
class Tool:
    """params["handle_box"]: index of the box held by the jaws (default 0); None for the bare gripper."""
    tool_id: str
    family: str                 # semantic label (baselines and reports only)
    display_name: str           # randomised everyday-ish name for the semantic baseline
    shape: Compound
    params: dict
    density: float = 700.0      # kg/m^3 (hard wood / ABS)
    friction: float = 0.6
    split: str = "train"

    @property
    def mass(self) -> float:
        return self.shape.volume() * self.density

    def manifest(self) -> dict:
        lo, hi = self.shape.aabb()
        return dict(asset_id=self.tool_id, source="procedural", family=self.family, display_name=self.display_name,
                    mass_kg=round(self.mass, 4), friction=dict(static=self.friction, dynamic=self.friction),
                    geometry=dict(bbox_m=list(np.round(hi - lo, 4)), n_boxes=len(self.shape.boxes),
                                  boxes=[dict(half=list(b.half), pos=list(b.pos), quat=list(b.quat)) for b in self.shape.boxes]),
                    params=self.params, legal_grasp_regions=[dict(along_x=[-HANDLE_HALF[0] + 0.015, HANDLE_HALF[0] - 0.015])],
                    split=self.split, license="procedural (this repo)")


def _handle():
    return Box(HANDLE_HALF, (0, 0, 0), role="handle")


def hook(tool_id, shaft_len=0.20, shaft_t=0.006, shaft_w=0.012, tip_len=0.016, tip_t=0.006, drop=0.0, family="hook",
         name="hook", split="train") -> Tool:
    """Handle, then a flat shaft along +x (thickness shaft_t in z), ending in a tip pointing down (-z).
    drop lowers the shaft relative to the handle axis (a cranked neck)."""
    x0 = HANDLE_HALF[0]
    zc = -drop
    b = [_handle()]
    if drop > 0:
        b.append(Box((0.004, shaft_w / 2, drop / 2 + 0.005), (x0 + 0.004, 0, -drop / 2), role="neck"))
    b.append(Box((shaft_len / 2, shaft_w / 2, shaft_t / 2), (x0 + shaft_len / 2, 0, zc), role="shaft"))
    if tip_len > 0:
        b.append(Box((tip_t / 2, shaft_w / 2, tip_len / 2), (x0 + shaft_len - tip_t / 2, 0, zc - shaft_t / 2 - tip_len / 2 + 0.0005),
                     role="tip"))
    return Tool(tool_id, family, name, Compound(b), dict(shaft_len=shaft_len, shaft_t=shaft_t, shaft_w=shaft_w,
                                                          tip_len=tip_len, drop=drop), split=split)


def rod(tool_id, length=0.20, t=0.008, drop=0.0, name="rod", split="train") -> Tool:
    return hook(tool_id, shaft_len=length, shaft_t=t, shaft_w=t, tip_len=0.0, drop=drop, family="rod", name=name, split=split)


def pusher(tool_id, neck_len=0.10, blade_w=0.07, blade_l=0.08, blade_t=0.008, drop=0.03, family="flat_pusher",
           name="spatula", split="train") -> Tool:
    """Handle, a neck along +x that cranks down by `drop`, and a flat blade continuing along +x.
    The blade's front edge (+x face) is a broad flat pushing face of width blade_w and height blade_t;
    the blade top/bottom are broad faces for lifting."""
    x0 = HANDLE_HALF[0]
    b = [_handle(), Box((neck_len / 2, 0.006, 0.004), (x0 + neck_len / 2, 0, 0), role="neck")]
    if drop > 0:
        b.append(Box((0.004, 0.006, drop / 2 + 0.004), (x0 + neck_len, 0, -drop / 2), role="crank"))
    b.append(Box((blade_l / 2, blade_w / 2, blade_t / 2), (x0 + neck_len + blade_l / 2 - 0.004, 0, -drop), role="blade"))
    return Tool(tool_id, family, name, Compound(b), dict(neck_len=neck_len, blade_w=blade_w, blade_l=blade_l,
                                                          blade_t=blade_t, drop=drop), split=split)


def wedge(tool_id, neck_len=0.10, blade_w=0.04, blade_l=0.06, blade_t=0.004, pitch_deg=8.0, drop=0.03, name="putty knife",
          split="train") -> Tool:
    """A thin blade pitched slightly nose-down (a wedge-like leading edge)."""
    t = pusher(tool_id, neck_len, blade_w, blade_l, blade_t, drop, family="wedge", name=name, split=split)
    a = np.radians(pitch_deg)
    blade = t.shape.boxes[-1]
    t.shape.boxes[-1] = Box(blade.half, blade.pos, (np.cos(a / 2), 0, np.sin(a / 2), 0), role="blade")
    t.params["pitch_deg"] = pitch_deg
    return t


def paddle(tool_id, length=0.14, w=0.05, t=0.012, name="paddle", split="train") -> Tool:
    """A thick broad bar (a ruler/paddle-like object): large flat faces but too thick for narrow gaps."""
    x0 = HANDLE_HALF[0]
    b = [_handle(), Box((length / 2, w / 2, t / 2), (x0 + length / 2, 0, 0), role="body")]
    return Tool(tool_id, "paddle", name, Compound(b), dict(length=length, w=w, t=t), split=split)


def bare_gripper() -> Tool:
    """The robot's own closed fingers as the effector (no tool). Shape = closed-finger envelope in a frame whose
    origin is the TCP, z up (measured from the xArm Gripper collision meshes). `handle_box=None`: every face is usable."""
    t = Tool("bare_gripper", "bare_gripper", "fingers", Compound([Box((0.016, 0.033, 0.034), (0, 0, 0.031), role="fingers")]),
             dict(handle_box=None), density=1.0)
    return t


def default_inventory() -> list[Tool]:
    """v0 pool: families x sizes. Display names are deliberately not geometric (semantic-baseline bait)."""
    return [
        hook("hook_thin_long", shaft_len=0.20, shaft_t=0.006, tip_len=0.016, name="crochet hook"),
        hook("hook_thick", shaft_len=0.20, shaft_t=0.016, shaft_w=0.016, tip_len=0.02, name="coat hanger hook"),
        hook("hook_short", shaft_len=0.08, shaft_t=0.006, tip_len=0.016, name="key"),
        rod("rod_thin", length=0.22, t=0.008, name="chopstick"),
        pusher("spatula_wide", blade_w=0.07, blade_t=0.008, drop=0.025, name="spatula"),
        pusher("spatula_narrow", blade_w=0.02, blade_t=0.008, drop=0.025, name="butter knife"),
        wedge("wedge_thin", name="putty knife"),
        paddle("paddle_thick", name="ruler"),
        pusher("offset_pick", neck_len=0.10, blade_w=0.010, blade_l=0.07, blade_t=0.005, drop=0.028, family="offset_pick",
               name="dental mirror"),
    ]


def heldout_inventory() -> list[Tool]:
    """Unseen instances of the same functional families with different proportions."""
    return [
        hook("hook_thin_mid", shaft_len=0.17, shaft_t=0.005, tip_len=0.02, shaft_w=0.016, name="dental pick", split="test_shape"),
        hook("hook_cranked", shaft_len=0.18, shaft_t=0.006, tip_len=0.014, drop=0.022, name="cable hook", split="test_shape"),
        pusher("offset_pick_wide", neck_len=0.11, blade_w=0.014, blade_l=0.06, blade_t=0.004, drop=0.03, family="offset_pick",
               name="nail file", split="test_shape"),
        pusher("spatula_xwide", blade_w=0.09, blade_l=0.06, blade_t=0.006, drop=0.025, name="pancake turner", split="test_shape"),
        rod("rod_long", length=0.26, t=0.006, name="skewer", split="test_shape"),
        paddle("paddle_thin", t=0.007, w=0.06, name="comb", split="test_shape"),
    ]


def tool_by_id(tid: str) -> Tool:
    for t in default_inventory() + heldout_inventory():
        if t.tool_id == tid:
            return t
    raise KeyError(tid)


PAD_DEPTH = 0.012   # handle axis sits this far above the xArm fingertip TCP (pads span ~0-30 mm above it)
TILT_DEG = 25.0     # "tilt" grasp: the object is held nose-down so its far end reaches low surfaces (under furniture)


@dataclass
class Grasp:
    """Grasp of the handle at offset s (m along tool x). The jaws always close across the handle (tool y).
    mode "top":    approach along -z_tool; the tool keeps its resting orientation under the gripper.
    mode "pencil": approach along +x_tool; the tool hangs below the fingers pointing along the approach.
    mode "tiltNN": like "top" but pitched NN degrees nose-down about the jaw axis (e.g. tilt10, tilt20)."""
    s: float
    mode: str = "top"
    grasp_id: str = ""

    def T_tcp_tool(self) -> np.ndarray:
        # TCP frame (xArm): z = approach (out of the fingers), y = jaw closing direction.
        M = np.eye(4)
        if self.mode == "bare":
            M[:3, :3] = np.array([[1, 0, 0], [0, -1, 0], [0, 0, -1]], float)
            return M
        if self.mode == "top" or self.mode.startswith("tilt"):
            R = np.array([[1, 0, 0], [0, -1, 0], [0, 0, -1]], float)       # columns: tool x, y, z in TCP frame
            if self.mode.startswith("tilt"):   # held nose-down: tool x pitched toward the TCP approach (world down)
                a = np.radians(float(self.mode[4:] or TILT_DEG))
                R = np.array([[np.cos(a), 0, -np.sin(a)], [0, 1, 0], [np.sin(a), 0, np.cos(a)]]) @ R
        elif self.mode == "pencil":
            R = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float)
        else:
            raise ValueError(self.mode)
        M[:3, :3] = R
        M[:3, 3] = np.array([0, 0, -PAD_DEPTH]) - R @ np.array([self.s, 0, 0])
        return M


def tool_grasps(tool: "Tool", grasps: list[Grasp]) -> list[Grasp]:
    """Map the canonical grasp set (offsets in [-34, +34] mm on the 10 cm reference handle) onto this tool's held
    region (params["handle_half"]): rear / middle / front of whatever the jaws hold. Bare-gripper grasps pass through."""
    hh = tool.params.get("handle_half")
    if hh is None or tool.params.get("handle_box", 0) is None:
        return grasps
    ref = HANDLE_HALF[0] - 0.016
    lim = max(0.0, hh - min(0.016, 0.5 * hh))
    out = []
    for g in grasps:
        if g.mode == "bare":
            continue
        s = g.s / ref * lim if ref > 0 else 0.0
        out.append(Grasp(float(s), g.mode, f"{g.mode}{int(round(s * 1000)):+d}mm"))
    return out


def grasp_set(n: int = 3, modes=("top", "pencil")) -> list[Grasp]:
    lim = HANDLE_HALF[0] - 0.016
    return [Grasp(float(s), m, f"{m}{int(round(s * 1000)):+d}mm") for m in modes for s in np.linspace(-lim, lim, n)]


def to_dict(t: Tool) -> dict:
    return asdict(t)


# ----------------------------------------------------------------------------- procedural families (generalisation)
FAMILY_RANGES = {
    "hook": dict(shaft_len=(0.06, 0.26), shaft_t=(0.004, 0.018), shaft_w=(0.008, 0.02), tip_len=(0.008, 0.028)),
    "pusher": dict(neck_len=(0.06, 0.14), blade_w=(0.01, 0.10), blade_l=(0.04, 0.10), blade_t=(0.003, 0.012), drop=(0.0, 0.035)),
    "rod": dict(length=(0.10, 0.28), t=(0.005, 0.016)),
}


def sample_tool(rng: np.random.Generator, family: str, idx: int, region: str = "any") -> Tool:
    """Draw one procedural tool. region = "low" / "high" restricts the family's *key* shape parameter (thickness for
    hooks and rods, blade width for pushers) to the lower / upper half of its range: used for held-out geometry splits."""
    R = {k: list(v) for k, v in FAMILY_RANGES[family].items()}
    key = {"hook": "shaft_t", "pusher": "blade_w", "rod": "t"}[family]
    lo, hi = R[key]
    mid = 0.5 * (lo + hi)
    if region == "low":
        R[key] = [lo, mid]
    elif region == "high":
        R[key] = [mid, hi]
    p = {k: float(rng.uniform(a, b)) for k, (a, b) in R.items()}
    tid = f"p{family}_{idx:03d}"
    if family == "hook":
        return hook(tid, family="hook", name="hook", split=region, **p)
    if family == "pusher":
        return pusher(tid, family="flat_pusher", name="spatula", split=region, **p)
    return rod(tid, name="rod", split=region, **p)


def sample_inventory(seed: int, n_per_family: int = 3, region: str = "any") -> list[Tool]:
    rng = np.random.default_rng(10_000 + seed)
    out = []
    for fam in ("hook", "pusher", "rod"):
        for i in range(n_per_family):
            out.append(sample_tool(rng, fam, len(out), region))
    return out
