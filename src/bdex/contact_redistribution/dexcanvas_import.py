"""DexCanvas (Dex-GEM/DexCanvas, HF) -> object-centric TeacherRecord with measured forces.

One Parquet row is one trajectory: object pose (world, rotvec), hand joints (21 x 3 world), per-frame contacts with
per-point object-frame positions and world normal forces (force ON the object BY the hand; verified: normal forces
point into the mesh, |R p_obj + t - p_world| = 0). The object frame is the canonical mesh frame of
assets/objects/<category>/mesh.stl.

Contact identity: contacts are merged per finger (thumb/index/middle/ring/pinky, palm) so one teacher contact is one
finger: point = normal-force-weighted mean of the joint points, force = sum of the joint totals, normal = outward mesh
normal at the merged point (trimesh nearest face). Mode: stick / slide from the drift speed of the object-frame contact
point, off when inactive. The table is not in the DexCanvas contact list: it is added as a passive support contact
whenever the object's lowest mesh point is within 5 mm of z = 0 (force unknown, confidence 0.6).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial.transform import Rotation as R

from bdex.contact_redistribution.schemas import ContactFunction, ContactPhase, ContactSample, TeacherRecord

FINGER = {"thumb": "thumb", "index": "index", "middle": "middle", "ring": "ring", "pinky": "pinky", "palm": "palm"}
G = 9.81
DENSITY = 600.0          # kg/m^3 assumed for the mass (DexCanvas does not publish object masses)


def _debounce(a: np.ndarray, fill: int, drop: int) -> np.ndarray:
    a = a.copy()
    for lo_v, n_max, val in ((False, fill, True), (True, drop, False)):   # first fill short gaps, then drop short blips
        k = 0
        while k < len(a):
            if a[k] == lo_v:
                j = k
                while j < len(a) and a[j] == lo_v:
                    j += 1
                if j - k <= n_max and k > 0 and j < len(a):
                    a[k:j] = val
                k = j
            else:
                k += 1
    return a


def finger_of(joint_name: str) -> str:
    for k, v in FINGER.items():
        if joint_name.startswith(k):
            return v
    return joint_name


def load_row(parquet_path, row: int) -> dict:
    import pyarrow.parquet as pq           # only the importer needs pyarrow (not the planner environments)
    pf = pq.ParquetFile(parquet_path)
    return pf.read_row_group(row).to_pylist()[0]


def mesh_for(category: str, root: Path) -> trimesh.Trimesh:
    return trimesh.load(str(root / "assets" / "objects" / category / "mesh.stl"), force="mesh")


def dexcanvas_record(row: dict, root: Path, name: str | None = None, mass: float | None = None, slide_speed=0.01) -> tuple[TeacherRecord, dict]:
    """Convert one DexCanvas row to a TeacherRecord (object frame = mesh frame). Returns (record, extras) where
    extras holds the hand joints (T,21,3) and per-frame per-finger raw contact data for rendering."""
    o = row["objects"][0]
    cat = o["category"]
    mesh = mesh_for(cat, root)
    prox = trimesh.proximity.ProximityQuery(mesh)
    ts = np.asarray(row["timestamps_s"], float)
    ts = ts - ts[0]
    T = len(ts)
    dt = float(np.median(np.diff(ts)))
    p = np.asarray(o["position_world_m"], float)
    rot = R.from_rotvec(np.asarray(o["rotation_world_rotvec_rad"], float))
    q_xyzw = rot.as_quat()
    pose = np.concatenate([p, q_xyzw[:, [3, 0, 1, 2]]], 1)          # wxyz
    v = np.gradient(p, dt, axis=0)
    dR = rot[1:] * rot[:-1].inv()
    w = np.zeros((T, 3)); w[1:] = dR.as_rotvec() / dt; w[0] = w[1]
    twist = np.concatenate([v, w], 1)
    vol = mesh.volume if mesh.is_watertight else float(np.prod(mesh.extents)) * 0.5
    m = mass if mass is not None else DENSITY * vol
    I = mesh.moment_inertia * (m / vol) if mesh.is_watertight else m / 12 * np.array([mesh.extents[1] ** 2 + mesh.extents[2] ** 2, mesh.extents[0] ** 2 + mesh.extents[2] ** 2, mesh.extents[0] ** 2 + mesh.extents[1] ** 2])
    inertia_diag = np.diag(I).tolist() if np.ndim(I) == 2 else list(I)
    # per-frame per-finger aggregation
    fingers = sorted({finger_of(cc["joint_name"]) for c in row["contacts"] for cc in c})
    # debounce the per-finger activity: fill gaps <= 3 frames, drop blips <= 2 frames
    act0 = {f: np.array([any(finger_of(cc["joint_name"]) == f for cc in c) for c in row["contacts"]]) for f in fingers}
    act = {f: _debounce(a, 3, 2) for f, a in act0.items()}
    samples, raw = [], []
    last_p = {f: None for f in fingers}
    zmin_obj = mesh.vertices[:, 2].min()
    low = np.array([(rot[t].apply(mesh.vertices)[:, 2].min() + p[t, 2]) for t in range(0, T, max(1, T // 60))])
    low_t = np.interp(ts, ts[::max(1, T // 60)][:len(low)], low)
    for t in range(T):
        agg = {}
        for cc in row["contacts"][t]:
            f = finger_of(cc["joint_name"])
            pts = np.array([pp["position_object_m"] for pp in cc["points"]])
            wts = np.array([np.linalg.norm(pp["normal_force_world_n"]) for pp in cc["points"]]) + 1e-6
            a = agg.setdefault(f, dict(p=[], w=[], f=np.zeros(3)))
            a["p"].append(pts); a["w"].append(wts); a["f"] += np.asarray(cc["total_force_object_n"], float)
        frame_raw = {}
        for f in fingers:
            if f in agg and not act[f][t]:
                agg.pop(f)                       # blip removed by the debounce
            if f not in agg and act[f][t] and last_p[f] is not None:
                agg[f] = dict(p=[last_p[f][None]], w=[np.ones(1)], f=np.zeros(3))   # short gap filled: hold the last point, zero force
            if f in agg:
                P_ = np.concatenate(agg[f]["p"]); W_ = np.concatenate(agg[f]["w"])
                pc = (P_ * W_[:, None]).sum(0) / W_.sum()
                _, dist, fid = prox.on_surface(pc[None])
                n = mesh.face_normals[fid[0]]
                drift = 0.0 if last_p[f] is None else float(np.linalg.norm(pc - last_p[f]) / dt)
                mode = "slide" if drift > slide_speed else "stick"
                last_p[f] = pc
                samples.append(ContactSample(t=float(ts[t]), contact_id=f, active=True, p_obj=pc.round(5).tolist(), n_obj=n.round(4).tolist(),
                                             f_obj=agg[f]["f"].round(4).tolist(), f_known=True, v_rel=drift, mode=mode, confidence=1.0, source="sim").to_dict())
                frame_raw[f] = dict(p=pc, n=n, f=agg[f]["f"])
            else:
                last_p[f] = None
                samples.append(ContactSample(t=float(ts[t]), contact_id=f, active=False, p_obj=[0, 0, 0], n_obj=[0, 0, 1], f_obj=[0, 0, 0],
                                             f_known=True, v_rel=0.0, mode="off", confidence=1.0, source="sim").to_dict())
        on_table = bool(low_t[t] < 0.005)
        bottom = rot[t].inv().apply(np.array([0, 0, -1.0]))       # world down in the object frame
        p_bot = mesh.vertices[np.argmax(mesh.vertices @ bottom)]
        samples.append(ContactSample(t=float(ts[t]), contact_id="table", active=on_table, p_obj=p_bot.round(5).tolist() if on_table else [0, 0, 0],
                                     n_obj=bottom.round(4).tolist(), f_obj=[0, 0, 0], f_known=False, v_rel=0.0, mode="stick" if on_table else "off",
                                     confidence=0.6, source="interpolated", unknown=["f_obj"]).to_dict())
        raw.append(frame_raw)
    rec = TeacherRecord(name=name or row["trajectory_id"], source="dexcanvas", dt=dt, object_dims=mesh.extents.tolist(),
                        object_dims_sigma=[0.0, 0.0, 0.0], mass=float(m), inertia_diag=inertia_diag, t=ts.tolist(), pose=pose.tolist(),
                        twist=twist.tolist(), target_pose=pose[-1].tolist(), contacts=samples,
                        supports=[], notes=f"DexCanvas {row['trajectory_id']} category {cat} label {row.get('action_label')}; forces measured in the "
                                          f"source simulation (MANO hand replay); mass assumed from volume x {DENSITY} kg/m^3",
                        frames=dict(world="z up (DexCanvas)", object="canonical mesh frame assets/objects/<category>/mesh.stl",
                                    forces="N, ON the object BY the contact, object frame"))
    extras = dict(joints=np.asarray(row["hands"][0]["joint_positions_world_m"], float), raw=raw, mesh=mesh, category=cat,
                  label=row.get("action_label"), trajectory_id=row["trajectory_id"], fps=float(row["frame_rate_hz"]))
    return rec, extras


# ----------------------------------------------------------------------------------------------- general phases

def _series(rec: TeacherRecord):
    ts = np.asarray(rec.t); ids = rec.contact_ids(); T = len(ts)
    act = {i: np.zeros(T, bool) for i in ids}; F = {i: np.zeros((T, 3)) for i in ids}; P = {i: np.zeros((T, 3)) for i in ids}
    N = {i: np.zeros((T, 3)) for i in ids}; known = {i: np.zeros(T, bool) for i in ids}; mode = {i: [""] * T for i in ids}
    tidx = {round(t, 6): k for k, t in enumerate(ts)}
    for c in rec.contacts:
        k = tidx.get(round(c["t"], 6))
        if k is None:
            continue
        i = c["contact_id"]
        act[i][k] = c["active"]; F[i][k] = c["f_obj"]; P[i][k] = c["p_obj"]; N[i][k] = c["n_obj"]; known[i][k] = c["f_known"]; mode[i][k] = c["mode"]
    return ts, ids, act, F, P, N, known, mode


def segment_general(rec: TeacherRecord, w_thresh=0.5, min_len_s=0.1):
    """Boundaries at changes of the active-contact set and at rotation start/stop (|omega| threshold, any axis)."""
    ts, ids, act, *_ = _series(rec)
    w = np.linalg.norm(np.asarray(rec.twist)[:, 3:], axis=1)
    k = max(1, int(round(0.1 / rec.dt)))
    ws = np.convolve(w, np.ones(k) / k, mode="same")
    moving = ws > w_thresh
    sig = np.stack([act[i] for i in ids] + [moving], 1)
    bounds = [0] + [j for j in range(1, len(ts)) if np.any(sig[j] != sig[j - 1])] + [len(ts)]
    segs = [(a, b) for a, b in zip(bounds[:-1], bounds[1:])]
    merged = []
    for a, b in segs:
        if merged and ts[b - 1] - ts[a] < min_len_s:
            merged[-1] = (merged[-1][0], b)
        else:
            merged.append((a, b))
    return merged


def infer_phases_general(rec: TeacherRecord, min_rot_deg=5.0) -> list[ContactPhase]:
    """Phase functions for rotations about any axis: drive (torque component along the phase rotation axis with the
    sign of the rotation), support (upward world force share), resist_translation (opposes the others' net force
    while the object does not translate), maintain_pivot (world-fixed contact), permit_slip_release (slide / off),
    stabilize_orientation (active at rest). Phase objective: type 'rotation' with axis (world), angle, plus the yaw
    component so the yaw planner can consume it."""
    ts, ids, act, F, P, N, known, mode = _series(rec)
    pose = np.asarray(rec.pose); quat = pose[:, 3:][:, [1, 2, 3, 0]]           # xyzw for scipy
    rot = R.from_quat(quat)
    phases = []
    for pid, (a, b) in enumerate(segment_general(rec)):
        sl = slice(a, b)
        dR = rot[b - 1] * rot[a].inv()
        rv = dR.as_rotvec(); ang = float(np.linalg.norm(rv)); axis_w = (rv / ang) if ang > 1e-6 else np.array([0, 0, 1.0])
        yaw = np.unwrap(rot[a:b].as_euler("zyx")[:, 0]); dyaw = float(yaw[-1] - yaw[0])
        dxy = float(np.linalg.norm(pose[b - 1, :2] - pose[a, :2])); dz = float(pose[b - 1, 2] - pose[a, 2])
        rotating = np.degrees(ang) > min_rot_deg
        funcs = []
        tot = sum(F[i][sl] * act[i][sl, None] for i in ids)
        events = []
        for i in ids:
            on = act[i][sl]
            if on.any():
                # make / break events inside the phase
                d = np.diff(on.astype(int))
                for j in np.where(d == 1)[0]:
                    events.append(dict(t=float(ts[a + j + 1]), contact=i, event="contact"))
                for j in np.where(d == -1)[0]:
                    events.append(dict(t=float(ts[a + j + 1]), contact=i, event="release"))
            if not on.any():
                continue
            f = F[i][sl][on]; p = P[i][sl][on]; n = N[i][sl][on]; kn = known[i][sl][on].any()
            fw = np.array([rot[k].apply(F[i][k]) for k in range(a, b) if act[i][k]])      # world-frame force
            if kn and rec.mass:
                share = float(fw[:, 2].mean() / (rec.mass * G))
                if share > 0.25:
                    funcs.append(ContactFunction(i, "support_weight", "stick", f"mean upward force {fw[:, 2].mean():.2f} N = {share:.0%} of weight", 1.0, float(fw[:, 2].mean()), [0, 0, 1]))
            elif i == "table":
                funcs.append(ContactFunction(i, "support_weight", "stick", "object resting on the table (force not recorded)", 0.6, 0.0, [0, 0, 1]))
            if rotating and kn:
                axis_o = np.array([rot[k].inv().apply(axis_w) for k in range(a, b) if act[i][k]])
                tau = np.cross(p, f); tau_ax = (tau * axis_o).sum(1)
                if tau_ax.mean() > 1e-3:
                    funcs.append(ContactFunction(i, "drive_rotation", "stick", f"mean torque about the rotation axis {tau_ax.mean():+.4f} N m (rotation {np.degrees(ang):.0f} deg)", 1.0, float(tau_ax.mean()), axis_w.round(3).tolist()))
                elif tau_ax.mean() < -1e-3:
                    funcs.append(ContactFunction(i, "resist_rotation", "stick", f"mean torque about the rotation axis {tau_ax.mean():+.4f} N m opposes the rotation", 0.8, float(-tau_ax.mean()), (-axis_w).round(3).tolist()))
            others = tot[on] - f
            if kn and np.linalg.norm(others, axis=1).mean() > 0.2:
                cos = ((f * others).sum(1) / (np.linalg.norm(f, axis=1) * np.linalg.norm(others, axis=1) + 1e-9)).mean()
                if cos < -0.3 and dxy < 0.02:
                    funcs.append(ContactFunction(i, "resist_translation", "stick", f"force opposes the other contacts' net force (cos = {cos:+.2f}); translation {dxy * 100:.1f} cm", 1.0, float(np.linalg.norm(f, axis=1).mean()), (-others.mean(0) / (np.linalg.norm(others.mean(0)) + 1e-9)).round(3).tolist()))
            if rotating:
                pw = np.array([rot[k].apply(P[i][k]) + pose[k, :3] for k in range(a, b) if act[i][k]])
                if len(pw) > 2 and np.linalg.norm(pw - pw.mean(0), axis=1).max() < 0.008:
                    funcs.append(ContactFunction(i, "maintain_pivot", "stick", f"world position fixed within {np.linalg.norm(pw - pw.mean(0), axis=1).max() * 1000:.1f} mm during the rotation", 1.0))
            slid = sum(1 for mm in mode[i][sl] if mm == "slide")
            if (act[i][a] and not act[i][b - 1]) or slid > 0.2 * on.sum():
                funcs.append(ContactFunction(i, "permit_slip_release", "slide" if slid > 0.2 * on.sum() else "off", f"{'sliding ' + str(slid) + ' frames' if slid else 'released inside the phase'}", 1.0))
            if not rotating and act[i][b - 1 - a]:
                funcs.append(ContactFunction(i, "stabilize_orientation", "stick", "active while the object is at rest at the end of the phase", 0.7))
        pairs = []
        for x in ids:
            for y in ids:
                if x < y and act[x][sl].any() and act[y][sl].any() and known[x][sl].any() and known[y][sl].any():
                    nx, ny = N[x][sl][act[x][sl]].mean(0), N[y][sl][act[y][sl]].mean(0)
                    if nx @ ny < -0.7:
                        fnx = (F[x][sl] * -N[x][sl]).sum(1)[act[x][sl]].mean(); fny = (F[y][sl] * -N[y][sl]).sum(1)[act[y][sl]].mean()
                        if min(fnx, fny) > 0.3:
                            pairs.append([x, y, float(min(fnx, fny))])
        airborne = not act["table"][sl].any() if "table" in act else True
        w_ax = np.asarray(rec.twist)[sl, 3:] @ axis_w
        alpha = float(np.gradient(w_ax, rec.dt).mean()) if b - a > 2 else 0.0
        phases.append(ContactPhase(
            phase_id=pid, t_start=float(ts[a]), t_end=float(ts[b - 1]), object_start=pose[a].tolist(), object_end=pose[b - 1].tolist(),
            objective=dict(type="yaw" if (rotating and abs(axis_w[2]) > 0.8) else ("rotation" if rotating else "hold"), delta_rad=dyaw if abs(axis_w[2]) > 0.8 else ang,
                           axis_world=axis_w.round(3).tolist(), angle_rad=ang, tol_rad=np.deg2rad(10), keep_upright=bool(abs(axis_w[2]) > 0.8),
                           translation_m=dxy, lift_m=dz, airborne_in_teacher=airborne, events=events),
            net_wrench_obj=[0, 0, 0] + (np.array(rec.inertia_diag) * alpha * axis_w).round(5).tolist(),
            compatible_wrench_set=dict(type="quasi_static_balance", tol_N=0.5),
            functions=[f.to_dict() for f in funcs],
            constrained_dofs=(["x", "y"] if dxy < 0.01 else []) + (["z"] if abs(dz) < 0.01 else []),
            allowed_dofs=["yaw"] if (rotating and abs(axis_w[2]) > 0.8) else (["rotation"] if rotating else []),
            internal_force_pairs=pairs, confidence=float(np.mean([f.confidence for f in funcs])) if funcs else 0.2, unobserved=["object_mass", "table_force"]))
    return phases


def summarize_general(phases) -> str:
    out = []
    for p in phases:
        o = p.objective
        fl = ", ".join(f'{f["contact_id"]}:{f["function"]}' for f in p.functions)
        ev = "; ".join(f'{e["t"]:.2f}s {e["contact"]} {e["event"]}' for e in o.get("events", []))
        out.append(f"phase {p.phase_id} [{p.t_start:.2f}-{p.t_end:.2f}s] {o['type']} angle={np.degrees(o['angle_rad']):+.0f} deg axis={o['axis_world']} "
                   f"lift={o['lift_m'] * 100:+.1f}cm {'airborne' if o['airborne_in_teacher'] else 'on table'}  {fl}" + (f"  events: {ev}" if ev else ""))
    return "\n".join(out)
