"""Machine-readable records: teacher contact records, functional contact phases, student contact graphs and plans.

Frames: `world` (z up, ground at z = 0); `object` (cuboid body frame: x along L, y along W, z along H, origin at the
centroid); `teacher_hand` (teacher-specific, only stored); `tcp` (student TCP, z = approach, y = jaw closing axis);
`tool` (grasped tool body frame). Quaternions wxyz. Forces in N, torques in N m (never raw PhysX impulses).
Every quantity that is not measured carries a `confidence` in [0, 1] and `unknown` flags.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np

FUNCTIONS = ("support_weight", "drive_rotation", "resist_translation", "stabilize_orientation", "maintain_pivot",
             "permit_slip_release")
MODES = ("stick", "slide", "roll", "off")


def _np(x):
    if isinstance(x, np.ndarray):
        return x.tolist()
    if isinstance(x, dict):
        return {k: _np(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_np(v) for v in x]
    if isinstance(x, (np.floating, np.integer)):
        return x.item()
    return x


class _Json:
    def to_dict(self) -> dict:
        return _np(asdict(self))

    def save(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps(self.to_dict(), indent=1))

    @classmethod
    def load(cls, path):
        return cls.from_dict(json.loads(Path(path).read_text()))


@dataclass
class ContactSample(_Json):
    """One contact at one time step, in object-local coordinates."""
    t: float
    contact_id: str                 # e.g. "thumb", "index", "palm", "table", "left_finger"
    active: bool
    p_obj: list                     # contact point in object frame (m)
    n_obj: list                     # object-side outward normal at the contact (unit, object frame)
    f_obj: list                     # force ON the object BY the contact, object frame (N); zeros if unknown
    f_known: bool = False           # False: f_obj is a placeholder (e.g. human video)
    v_rel: float = 0.0              # relative tangential speed at the contact (m/s), 0 if unknown
    mode: str = "stick"             # stick | slide | roll | off
    confidence: float = 1.0
    source: str = "sim"             # sim | annotated | interpolated | synthetic
    unknown: list = field(default_factory=list)   # names of fields that are not observable

    @classmethod
    def from_dict(cls, d):
        return cls(**d)


@dataclass
class TeacherRecord(_Json):
    """Time-indexed teacher demonstration: object pose/twist plus contact samples."""
    name: str
    source: str                    # "synthetic" | "sim" | "human_video"
    dt: float
    object_dims: list              # [L, W, H] (m)
    object_dims_sigma: list        # per-dimension uncertainty (m)
    mass: float | None
    inertia_diag: list | None
    t: list                        # (T,)
    pose: list                     # (T, 7) world pose x y z qw qx qy qz
    twist: list                    # (T, 6) world linear + angular velocity
    target_pose: list              # (7,)
    contacts: list                 # list[ContactSample dicts]
    supports: list = field(default_factory=list)   # environment supports: [{"name", "t_on", "t_off", "kind"}]
    notes: str = ""
    frames: dict = field(default_factory=dict)      # frame conventions used by the recorder

    @classmethod
    def from_dict(cls, d):
        return cls(**d)

    def contact_ids(self):
        return sorted({c["contact_id"] for c in self.contacts})

    def samples(self, contact_id: str):
        return [ContactSample.from_dict(c) for c in self.contacts if c["contact_id"] == contact_id]


@dataclass
class ContactFunction(_Json):
    contact_id: str                 # teacher contact that performed it (for traceability only)
    function: str                   # one of FUNCTIONS
    mode: str                       # stick | slide | off
    evidence: str                   # human-readable evidence string with numbers
    confidence: float
    magnitude: float = 0.0          # N or N m, when identifiable
    direction_obj: list | None = None   # object-frame direction of the functional force/torque, when identifiable

    @classmethod
    def from_dict(cls, d):
        return cls(**d)


@dataclass
class ContactPhase(_Json):
    """Teacher-independent functional description of one phase."""
    phase_id: int
    t_start: float
    t_end: float
    object_start: list              # pose (7)
    object_end: list                # pose (7)
    objective: dict                 # e.g. {"type": "yaw", "delta_rad": 1.57, "tol_rad": 0.17, "keep_upright": true}
    net_wrench_obj: list            # (6,) required net external wrench on the object, object frame (0 if quasi-static)
    compatible_wrench_set: dict     # e.g. {"type": "quasi_static_balance", "tol_N": 0.5}
    functions: list                 # list[ContactFunction dicts]
    constrained_dofs: list          # object dofs that must not move (e.g. ["x", "y", "roll", "pitch"])
    allowed_dofs: list              # dofs that must move (e.g. ["yaw"])
    internal_force_pairs: list = field(default_factory=list)   # [[id_a, id_b, magnitude_N]] opposing pairs
    confidence: float = 1.0
    unobserved: list = field(default_factory=list)

    @classmethod
    def from_dict(cls, d):
        d = dict(d)
        return cls(**d)


@dataclass
class ContactSource(_Json):
    """A student contact source: active (robot-driven) or passive (environment reaction)."""
    source_id: str                  # "jaw_pad", "tool:033_spatula", "table", "wall", "corner_wall"
    kind: str                       # active | passive
    normal_world: list | None       # fixed normal for passive planar sources (points INTO the object side)
    mu: float
    f_max: float                    # transmissible force bound (active) or inf (passive)
    functions_possible: list        # which FUNCTIONS this source can provide

    @classmethod
    def from_dict(cls, d):
        return cls(**d)


@dataclass
class ContactGraph(_Json):
    graph_id: str
    sources: list                   # list[str] source ids
    assignment: dict                # function -> source id (proposed functional mapping)
    rationale: str = ""
    proposer: str = "enumerator"    # enumerator | agent | direct_retarget | goal_only

    @classmethod
    def from_dict(cls, d):
        return cls(**d)


@dataclass
class PushPhaseParams(_Json):
    """Continuous parameters of one active-contact phase of a student plan (see planner.py for semantics)."""
    face: int                       # cuboid face in object frame: 0:+x 1:+y 2:-x 3:-y
    s: float                        # lateral offset along the face, fraction of the half-length, [-0.9, 0.9]
    h: float                        # contact height fraction of H, [0.2, 0.9]
    delta: float                    # push direction angle relative to the inward face normal (rad)
    dist: float                     # push distance (m)
    speed: float = 0.06             # m/s
    psi: float = 0.0                # effector yaw about the vertical relative to the push direction (rad); tools only

    @classmethod
    def from_dict(cls, d):
        return cls(**d)


@dataclass
class StudentPlan(_Json):
    plan_id: str
    graph: dict                     # ContactGraph dict
    effector: str                   # "jaw" | "tool:<ycb_id>"
    phases: list                    # list[PushPhaseParams dicts]
    method: str                     # functional | goal_only | trajectory_only | direct_contact
    predicted: dict = field(default_factory=dict)    # planner-side predicted outcome (cost, yaw error, ...)
    measured: dict = field(default_factory=dict)     # verification rollouts
    meta: dict = field(default_factory=dict)         # seeds, budget, git rev, runtime

    @classmethod
    def from_dict(cls, d):
        return cls(**d)
