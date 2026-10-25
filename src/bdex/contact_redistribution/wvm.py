"""Object-centric contact constraints (W, V, M) extracted from a TeacherRecord, embodiment-independent.

W^demo   : what the demonstration's contacts actually did (three segments per rotating phase: onset / drive / release), diagnostics only.
W^required: the task-relevant wrench projection a student must realise: the moment about the instantaneous support pivot along the
            rotation axis (interval, including the dynamic term I alpha from the motion), plus bounds on unwanted translation.
V        : allowed object-motion subspace {v in R^6 : A v <= b, C v = d} fitted from the demonstrated twist (plus axis, angle, pivot).
M        : contact REQUIREMENTS for the student (required support modes, allowed transitions, invariants), not the teacher's finger count;
            the observed teacher schedule is kept separately as a diagnostic.
Levels: V, VM, WVM (information ablation). Sources: teacher (extract_wvm) or task (wvm_from_task). shuffle_wvm makes a mismatched teacher.
Frames as in schemas.py: object frame = body frame (box: x along L, y along W, z along H), world z up. Quaternions wxyz.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.spatial.transform import Rotation as R

from bdex.contact_redistribution.dexcanvas_import import _series
from bdex.contact_redistribution.schemas import ContactPhase, TeacherRecord, _Json

G = 9.81
DOF = ("vx", "vy", "vz", "wx", "wy", "wz")


def _q(a):
    return [float(x) for x in np.quantile(a, [0.25, 0.5, 0.9])] if len(a) else [0.0, 0.0, 0.0]


@dataclass
class SegmentWrench(_Json):
    name: str                      # onset | drive | release
    t0: float
    t1: float
    tau_pivot_q: list              # quantiles 25/50/90 of the contact moment about the pivot along the axis (N m)
    f_dir_obj: list                # mean unit direction of the net contact force (object frame)
    f_dir_world: list              # same in the world frame (down = negative z)
    f_cone_deg: float              # angular radius containing 90 % of the net-force directions
    f_mag_q: list                  # quantiles of |net contact force| (N)
    n_active_median: int


@dataclass
class PhaseWrenchDemo(_Json):
    """Diagnostic: what the demonstration did."""
    segments: list                 # [SegmentWrench dicts]
    f_contact_max: float
    tau_pivot_median_drive: float
    known: bool


@dataclass
class PhaseWrenchRequired(_Json):
    """Transfer object: task-relevant wrench projection the student must realise."""
    tau_min: float                 # onset requirement: the contact moment that starts the motion (= -tau_g at the phase start, >= 0)
    tau_max: float                 # upper end the student may use (90th percentile of I*alpha - tau_g over the drive, at least tau_min)
    tau_drive_q: list              # [q10, q50, q90] of the required contact moment during the drive; negative = gravity drives, contacts brake
    translation_bound_m: float     # unwanted centroid drift allowed in the phase
    f_unwanted_max: float          # bound on the net contact force component along the unwanted horizontal direction (N)
    source: str                    # "motion" (from V, mass, inertia, pivot) or "task"
    note: str = ""


@dataclass
class MotionSubspace(_Json):
    """{v in R^6: A v <= b, C v = d} in the WORLD frame (twist of the object centroid), plus task quantities."""
    A: list; b: list; C: list; d: list
    axis_world: list
    angle_rad: float
    omega_max: float
    pivot_world: list
    tip_world: list                # horizontal unit vector along which the top moves (tumble) / push direction family (yaw)
    translation_m: float
    fixed_dofs: list               # names in DOF with C rows
    residual: float                # fit residual of the demonstrated twist to the subspace


@dataclass
class ContactRequirements(_Json):
    required_support: list         # e.g. ["pivot_stick"] (a passive pivot/support contact that sticks through the drive), ["support"]
    min_active: int                # at least this many active (student-driven) contacts in the drive segment
    allowed_transitions: int       # make/break events the student may use in the phase (teacher count + 2)
    invariants: list               # e.g. ["drive_contact_during_drive", "no_wall_contact"] / ["wall_contact_allowed"]
    teacher_schedule: dict         # diagnostic: {contact_id: {mode, t_on, t_off, role}}, n_simultaneous_median


@dataclass
class WVMPhase(_Json):
    phase_id: int
    t_start: float
    t_end: float
    W_demo: dict | None
    W_required: dict
    V: dict
    M: dict

    @classmethod
    def from_dict(cls, d):
        return cls(**d)


@dataclass
class WVMSpec(_Json):
    name: str
    source: str                    # teacher | task | shuffled
    level: str                     # V | VM | WVM
    object_dims: list
    mass: float
    inertia_diag: list
    phases: list                   # [WVMPhase dicts]

    def rotating(self):
        return [WVMPhase.from_dict(p) if isinstance(p, dict) else p for p in self.phases]

    @classmethod
    def from_dict(cls, d):
        return cls(**d)


# ----------------------------------------------------------------------------------------------- geometry helpers

def _box_bottom_edge_pivot(dims, Rw, pw, tip):
    """Support edge of a (possibly tilted) box: among its 8 corners the two lowest in the world define the edge the box rests/pivots on;
    ties (upright box: four corners at the same height) are broken by the horizontal direction `tip` (the edge the top moves toward)."""
    L, W, H = dims
    corners = np.array([[sx * L / 2, sy * W / 2, sz * H / 2] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
    cw = (Rw @ corners.T).T + pw
    score = cw[:, 2] - 1e-3 * (cw @ tip)      # lowest first, then furthest along tip
    i = np.argsort(score)[:2]
    return cw[i].mean(0), cw[i]


def _segments(ts, s_force, omega, w_thresh=0.5, f_thresh=0.2):
    """Index windows (a, b) for onset / drive / release inside a phase window."""
    T = len(ts)
    moving = omega > w_thresh
    if not moving.any():
        return dict(onset=(0, T), drive=(0, T), release=(T, T))
    d0, d1 = int(np.argmax(moving)), T - int(np.argmax(moving[::-1]))
    loaded = s_force > f_thresh
    o0 = int(np.argmax(loaded)) if loaded[:d0].any() else max(0, d0 - max(1, (d1 - d0) // 6))
    r1 = d1
    while r1 < T and s_force[r1] > f_thresh:
        r1 += 1
    return dict(onset=(o0, max(d0, o0 + 1)), drive=(d0, d1), release=(d1, max(r1, d1 + 1)))


# ----------------------------------------------------------------------------------------------- extraction

def extract_wvm(rec: TeacherRecord, phases: list[ContactPhase], level: str = "WVM", name: str | None = None, min_rot_deg=5.0) -> WVMSpec:
    ts, ids, act, F, P, N, known, mode = _series(rec)
    pose = np.asarray(rec.pose); rot = R.from_quat(pose[:, [4, 5, 6, 3]]); twist = np.asarray(rec.twist)
    mass = float(rec.mass or 0.3); I = np.asarray(rec.inertia_diag or [1e-4] * 3, float); dims = list(rec.object_dims)
    active_ids = [i for i in ids if i != "table"]
    out = []
    for p in phases:
        o = p.objective
        if o["type"] not in ("yaw", "rotation") or np.degrees(o.get("angle_rad", abs(o.get("delta_rad", 0.0)))) < min_rot_deg:
            continue
        a = int(np.searchsorted(ts, p.t_start)); b = int(np.searchsorted(ts, p.t_end, side="right"))
        sl = slice(a, b); n = b - a
        if n < 3:
            continue
        axis = np.asarray(o.get("axis_world", [0, 0, 1.0]), float)
        if np.linalg.norm(axis[:2]) < 0.3 and o["type"] == "yaw":
            axis = np.array([0, 0, np.sign(o.get("delta_rad", 1.0)) or 1.0])
        axis /= np.linalg.norm(axis) + 1e-9
        tip = np.cross(axis, [0, 0, 1.0]); tipn = np.linalg.norm(tip)
        tumble = tipn > 0.3
        tip = tip / tipn if tumble else np.array([1.0, 0, 0])
        Rw0 = rot[a].as_matrix(); pw0 = pose[a, :3]
        # pivot: maintain_pivot contact's world point if any, else the bottom edge furthest along tip (tumble) or the centroid (yaw)
        piv_ids = [f["contact_id"] for f in p.functions if f["function"] == "maintain_pivot"]
        if piv_ids and act[piv_ids[0]][sl].any():
            k = [j for j in range(a, b) if act[piv_ids[0]][j]]
            e = np.mean([rot[j].apply(P[piv_ids[0]][j]) + pose[j, :3] for j in k], 0)
        elif tumble:
            e, _ = _box_bottom_edge_pivot(dims, Rw0, pw0, tip)
        else:
            e = pw0.copy(); e[2] = 0.0
        # world-frame contact forces and moments about the pivot along the axis, per step
        tau = np.zeros(n); fnet_o = np.zeros((n, 3)); fnet_w = np.zeros((n, 3)); n_act = np.zeros(n, int); fmax = 0.0
        for j in range(a, b):
            fo = np.zeros(3); fw_ = np.zeros(3); t_ = 0.0
            for i in active_ids:
                if act[i][j] and known[i][j]:
                    fw = rot[j].apply(F[i][j]); pw = rot[j].apply(P[i][j]) + pose[j, :3]
                    t_ += float(np.cross(pw - e, fw) @ axis); fo += F[i][j]; fw_ += fw; n_act[j - a] += 1; fmax = max(fmax, float(np.linalg.norm(F[i][j])))
            tau[j - a] = t_; fnet_o[j - a] = fo; fnet_w[j - a] = fw_
        tau_g = np.array([float(np.cross(pose[j, :3] - e, [0, 0, -mass * G]) @ axis) for j in range(a, b)])
        w_axis = twist[sl, 3:] @ axis
        omega = np.linalg.norm(twist[sl, 3:], axis=1)
        s_force = np.linalg.norm(fnet_o, axis=1)
        seg = _segments(ts[sl], s_force, omega)
        any_known = any(known[i][sl].any() for i in active_ids)
        # ---- W^demo
        segs = []
        for nm, (s0, s1) in seg.items():
            s1 = min(s1, n)
            if s1 <= s0:
                continue
            f = fnet_o[s0:s1]; mag = np.linalg.norm(f, axis=1); ok = mag > 1e-6
            dirs = f[ok] / mag[ok, None] if ok.any() else np.zeros((0, 3))
            mdir = dirs.mean(0) if len(dirs) else np.zeros(3); mdir = mdir / (np.linalg.norm(mdir) + 1e-9)
            fw = fnet_w[s0:s1][ok]; wdir = fw.mean(0) if len(fw) else np.zeros(3); wdir = wdir / (np.linalg.norm(wdir) + 1e-9)
            cone = float(np.degrees(np.quantile(np.arccos(np.clip(dirs @ mdir, -1, 1)), 0.9))) if len(dirs) else 0.0
            segs.append(SegmentWrench(nm, float(ts[a + s0]), float(ts[a + s1 - 1]), _q(tau[s0:s1]), mdir.round(3).tolist(), wdir.round(3).tolist(), cone, _q(mag), int(np.median(n_act[s0:s1]))).to_dict())
        d0, d1 = seg["drive"]
        W_demo = PhaseWrenchDemo(segs, fmax, float(np.median(tau[d0:d1])) if d1 > d0 else 0.0, bool(any_known)).to_dict() if any_known else None
        # ---- V: subspace from the demonstrated twist (world frame)
        tw = twist[sl]
        lin_max = np.abs(tw[:, :3]).max() + 1e-9; ang_max = np.abs(tw[:, 3:]).max() + 1e-9      # per-unit normalisation (m/s vs rad/s)
        rel = np.concatenate([np.abs(tw[:, :3]).mean(0) / lin_max, np.abs(tw[:, 3:]).mean(0) / ang_max])
        fixed = [DOF[k] for k in range(6) if rel[k] < 0.08]
        C = [[1.0 if DOF[k] == f else 0.0 for k in range(6)] for f in fixed]; d = [0.0] * len(fixed)
        A = [[0, 0, 0, *axis], [0, 0, 0, *(-axis)]]; b_ = [float(np.quantile(w_axis, 0.95)) + 0.1, 0.1]       # rotation only forward, bounded
        trans = float(np.linalg.norm(pose[b - 1, :2] - pose[a, :2]))
        A += [[*tip[:2], 0, 0, 0, 0], [*(-tip[:2]), 0, 0, 0, 0]]; b_ += [float(np.abs(tw[:, :3] @ tip).max()) + 0.02, 0.02]
        res = float(np.mean([np.linalg.norm(np.array(C) @ v) for v in tw])) if C else 0.0
        V = MotionSubspace(A, b_, C, d, axis.round(4).tolist(), float(o.get("angle_rad", abs(o.get("delta_rad", 0.0)))), float(np.abs(w_axis).max()),
                           np.asarray(e).round(4).tolist(), tip.round(4).tolist(), trans, fixed, res).to_dict()
        # ---- W^required from the motion: moment about the pivot the contacts must supply
        I_axis = float(np.abs(axis) @ I) if tumble else float(I[2])
        alpha = np.gradient(w_axis, rec.dt) if n > 2 else np.zeros(n)
        req = I_axis * alpha - tau_g                                   # contact moment needed = I alpha - gravity moment (about the pivot)
        tau_min = float(max(0.0, -tau_g[0])) if tumble else float(0.5 * mass * G * 0.5 * np.hypot(dims[0], dims[1]) / 2)   # yaw: friction moment scale (mu 0.5)
        d1c = min(d1, n)
        drive_q = [float(x) for x in np.quantile(req[d0:d1c], [0.1, 0.5, 0.9])] if d1c > d0 else [tau_min] * 3
        tau_max = float(max(tau_min, drive_q[2]))
        if not tumble:
            tau_max = max(tau_max, 3.0 * tau_min)          # yaw: the demonstration is airborne (no friction moment); the student's requirement is set by its support
        W_req = PhaseWrenchRequired(tau_min, tau_max, drive_q, trans + 0.02, float(0.5 * mass * G), "motion" if tumble else "task-geometry",
                                    "tumble: static onset = gravity moment about the pivot edge; dynamic upper end from I*alpha of the demonstrated twist" if tumble else
                                    "yaw: the student's object rests on a table, so the moment about z must exceed the table friction moment (mu 0.5); the airborne demonstration itself needs ~0").to_dict()
        # ---- M: requirements for the student + teacher schedule as diagnostic
        sched = {}
        for i in ids:
            on = act[i][sl]
            if not on.any():
                continue
            roles = [f["function"] for f in p.functions if f["contact_id"] == i]
            md = [mode[i][j] for j in range(a, b) if act[i][j]]
            sched[i] = dict(mode=max(set(md), key=md.count) if md else "stick", t_on=float(ts[a + int(np.argmax(on))]), t_off=float(ts[a + len(on) - 1 - int(np.argmax(on[::-1]))]),
                            role=("drive" if "drive_rotation" in roles else "pivot" if "maintain_pivot" in roles else "support" if "support_weight" in roles else "resist" if "resist_translation" in roles or "resist_rotation" in roles else "release" if "permit_slip_release" in roles else "other"))
        n_sim = int(np.median([sum(1 for i in active_ids if act[i][j]) for j in range(a, b)]))
        events = o.get("events", [])
        required_support = ["pivot_stick"] if tumble else ["support"]
        invariants = ["drive_contact_during_drive"] + (["pivot_contact_during_drive"] if tumble else []) + (["translation_bounded"])
        M = ContactRequirements(required_support, 1, len(events) + 2, invariants, dict(contacts=sched, n_simultaneous_median=n_sim)).to_dict()
        out.append(WVMPhase(p.phase_id, float(p.t_start), float(p.t_end), W_demo if level == "WVM" else None, W_req if level == "WVM" else {}, V, M if level in ("VM", "WVM") else {}).to_dict())
    return WVMSpec(name or rec.name, "teacher", level, dims, mass, I.tolist(), out)


def wvm_from_task(goal_type: str, goal_axis_signed, goal_angle_rad: float, dims, mass: float, fixture: str, level: str = "WVM", inertia_diag=None) -> WVMSpec:
    """Task-only constraints: the same schema written from the goal and the geometry alone (no demonstration)."""
    L, W, H = dims
    I = np.asarray(inertia_diag) if inertia_diag is not None else mass / 12 * np.array([W ** 2 + H ** 2, L ** 2 + H ** 2, L ** 2 + W ** 2])
    axis = np.asarray(goal_axis_signed, float); axis /= np.linalg.norm(axis) + 1e-9
    tumble = goal_type == "flip"
    tip = np.cross(axis, [0, 0, 1.0]); tip = tip / (np.linalg.norm(tip) + 1e-9) if tumble else np.array([1.0, 0, 0])
    e = (tip * (np.abs(tip[:2]) @ np.array([L / 2, W / 2]))).tolist() if tumble else [0.0, 0.0, 0.0]
    tau_g0 = float(np.cross(np.array([0, 0, H / 2]) - np.array(e), [0, 0, -mass * G]) @ axis) if tumble else 0.0
    tau_min = max(0.0, -tau_g0) if tumble else 0.5 * mass * G * 0.5 * np.hypot(L, W) / 2
    tau_max = 3.0 * max(tau_min, 1e-3)
    fixed = ["vz", "wx", "wy"] if not tumble else ["vx" if abs(tip[0]) < 0.5 else "vy"]
    C = [[1.0 if DOF[k] == f else 0.0 for k in range(6)] for f in fixed]
    A = [[0, 0, 0, *axis], [0, 0, 0, *(-axis)], [*tip[:2], 0, 0, 0, 0], [*(-tip[:2]), 0, 0, 0, 0]]; b_ = [3.0, 0.1, 0.15 if tumble else 0.05, 0.02]
    V = MotionSubspace(A, b_, C, [0.0] * len(fixed), axis.round(4).tolist(), float(abs(goal_angle_rad)), 3.0, e, tip.round(4).tolist(), 0.0, fixed, 0.0).to_dict()
    W_req = PhaseWrenchRequired(float(tau_min), float(tau_max), [float(tau_min), float(tau_min), float(tau_max)], 0.06 if tumble else 0.08, float(0.5 * mass * G), "task", "written from the goal and the box geometry").to_dict()
    M = ContactRequirements(["pivot_stick"] if tumble else ["support"], 1, 4, ["drive_contact_during_drive"] + (["pivot_contact_during_drive"] if tumble else []) + ["translation_bounded"],
                            dict(contacts={}, n_simultaneous_median=1)).to_dict()
    ph = WVMPhase(0, 0.0, 1.0, None, W_req if level == "WVM" else {}, V, M if level in ("VM", "WVM") else {}).to_dict()
    return WVMSpec(f"task_{goal_type}", "task", level, list(dims), float(mass), I.tolist(), [ph])


def shuffle_wvm(spec: WVMSpec, mode: str = "mirror") -> WVMSpec:
    """Mismatched teacher: mirror the rotation axis / tipping direction (the demonstration of the opposite tumble or turn)."""
    import copy
    s = copy.deepcopy(spec); s.source = "shuffled"; s.name = spec.name + "_shuffled"
    for ph in s.phases:
        V = ph["V"]; V["axis_world"] = (-np.asarray(V["axis_world"])).tolist(); V["tip_world"] = (-np.asarray(V["tip_world"])).tolist()
        V["A"] = [[*(-np.asarray(r)).tolist()] if k < 2 else r for k, r in enumerate(V["A"])]
    return s


def summarize_wvm(spec: WVMSpec) -> str:
    out = [f"{spec.name} ({spec.source}, level {spec.level}) dims {np.round(spec.object_dims, 3).tolist()} mass {spec.mass:.3f}"]
    for ph in spec.rotating():
        V = ph.V; W = ph.W_required; M = ph.M
        line = f"phase {ph.phase_id} [{ph.t_start:.2f}-{ph.t_end:.2f}s] V: axis {V['axis_world']} angle {np.degrees(V['angle_rad']):.0f} deg omega_max {V['omega_max']:.2f} fixed {V['fixed_dofs']} trans {V['translation_m'] * 100:.1f} cm"
        if W:
            line += f" | W_req: tau_pivot in [{W['tau_min']:.4f}, {W['tau_max']:.4f}] N m, drift <= {W['translation_bound_m'] * 100:.1f} cm ({W['source']})"
        if ph.W_demo:
            for s in ph.W_demo["segments"]:
                line += f"\n    W_demo {s['name']:7s} tau_pivot q50 {s['tau_pivot_q'][1]:+.4f} |f| q50 {s['f_mag_q'][1]:.2f} N dir {s['f_dir_obj']} cone {s['f_cone_deg']:.0f} deg active {s['n_active_median']}"
        if M:
            line += f"\n    M: support {M['required_support']} min_active {M['min_active']} transitions <= {M['allowed_transitions']} invariants {M['invariants']} (teacher: {len(M['teacher_schedule']['contacts'])} contacts, median {M['teacher_schedule']['n_simultaneous_median']} simultaneous)"
        out.append(line)
    return "\n".join(out)
