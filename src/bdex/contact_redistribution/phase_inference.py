"""Teacher-independent functional contact phases from a TeacherRecord (explainable heuristics; evidence logged).

Phase boundaries: changes of the active-contact set, and transitions between object rest / rotation (|w_z| threshold),
short segments merged. Per phase and contact, functions are assigned from measured (or, for human video, unknown)
forces and motion: support_weight (upward force share), drive_rotation (torque about z with the sign of the motion),
resist_translation (force opposing the other contacts' net force while the object does not translate),
stabilize_orientation (active contact while the object is at rest at the phase end), maintain_pivot (contact fixed in
the world during rotation), permit_slip_release (deactivation or sliding). Internal-force pairs: opposing normals
with both normal forces above a threshold.
"""

from __future__ import annotations

import numpy as np

from bdex.contact_redistribution.schemas import ContactFunction, ContactPhase, TeacherRecord
from bdex.geometry import quat_to_mat

G = 9.81


def _series(rec: TeacherRecord):
    ts = np.asarray(rec.t)
    ids = rec.contact_ids()
    T = len(ts)
    act = {i: np.zeros(T, bool) for i in ids}
    F = {i: np.zeros((T, 3)) for i in ids}
    P = {i: np.zeros((T, 3)) for i in ids}
    N = {i: np.zeros((T, 3)) for i in ids}
    known = {i: np.zeros(T, bool) for i in ids}
    conf = {i: np.ones(T) for i in ids}
    mode = {i: [""] * T for i in ids}
    tidx = {round(t, 6): k for k, t in enumerate(ts)}
    for c in rec.contacts:
        k = tidx.get(round(c["t"], 6))
        if k is None:
            continue
        i = c["contact_id"]
        act[i][k] = c["active"]; F[i][k] = c["f_obj"]; P[i][k] = c["p_obj"]; N[i][k] = c["n_obj"]
        known[i][k] = c["f_known"]; conf[i][k] = c["confidence"]; mode[i][k] = c["mode"]
    return ts, ids, act, F, P, N, known, conf, mode


def segment(rec: TeacherRecord, w_thresh=0.15, min_len_s=0.15):
    ts, ids, act, *_ = _series(rec)
    wz = np.asarray(rec.twist)[:, 5]
    moving = np.abs(wz) > w_thresh
    sig = np.stack([act[i] for i in ids] + [moving], 1)
    bounds = [0] + [k for k in range(1, len(ts)) if np.any(sig[k] != sig[k - 1])] + [len(ts)]
    segs = [(a, b) for a, b in zip(bounds[:-1], bounds[1:])]
    merged = []
    for a, b in segs:                       # merge too-short segments into the previous one
        if merged and ts[b - 1] - ts[a] < min_len_s:
            merged[-1] = (merged[-1][0], b)
        else:
            merged.append((a, b))
    return merged


def infer_phases(rec: TeacherRecord, yaw_tol=np.deg2rad(10)) -> list[ContactPhase]:
    ts, ids, act, F, P, N, known, conf, mode = _series(rec)
    pose = np.asarray(rec.pose)
    wz = np.asarray(rec.twist)[:, 5]
    mass = rec.mass
    phases = []
    for pid, (a, b) in enumerate(segment(rec)):
        sl = slice(a, b)
        q0, q1 = pose[a, 3:], pose[b - 1, 3:]
        yaw0 = np.arctan2(2 * (q0[0] * q0[3] + q0[1] * q0[2]), 1 - 2 * (q0[2] ** 2 + q0[3] ** 2))
        yaw1 = np.arctan2(2 * (q1[0] * q1[3] + q1[1] * q1[2]), 1 - 2 * (q1[2] ** 2 + q1[3] ** 2))
        dyaw = float(np.arctan2(np.sin(yaw1 - yaw0), np.cos(yaw1 - yaw0)))
        dxy = float(np.linalg.norm(pose[b - 1, :2] - pose[a, :2]))
        rotating = abs(dyaw) > np.deg2rad(5)
        funcs, unobserved = [], []
        any_known = any(known[i][sl].any() for i in ids)
        if not any_known:
            unobserved += ["contact_forces", "internal_forces"]
        tot = sum(F[i][sl] * act[i][sl, None] for i in ids)       # net force from contacts (object frame)
        for i in ids:
            if not act[i][sl].any():
                continue
            on = act[i][sl]
            f = F[i][sl][on]; p = P[i][sl][on]; n = N[i][sl][on]
            c_mean = float(conf[i][sl][on].mean())
            kn = known[i][sl][on].any()
            inward = -n
            fn = (f * inward).sum(1)
            # world-frame vertical component via object rotation (yaw only -> z unchanged)
            fz = f[:, 2]
            if kn and mass:
                share = float(fz.mean() / (mass * G))
                if share > 0.25:
                    funcs.append(ContactFunction(i, "support_weight", "stick", f"mean upward force {fz.mean():.2f} N = {share:.0%} of weight", min(1, c_mean), float(fz.mean()), [0, 0, 1]))
            elif not kn and i == "palm":
                funcs.append(ContactFunction(i, "support_weight", "stick", "palm under the object (occluded); weight support assumed, force unknown", 0.4 * c_mean, 0.0, [0, 0, 1]))
            tau_z = (p[:, 0] * f[:, 1] - p[:, 1] * f[:, 0])
            if rotating and kn and np.sign(tau_z.mean()) == np.sign(dyaw) and abs(tau_z.mean()) > 1e-3:
                funcs.append(ContactFunction(i, "drive_rotation", "stick", f"mean torque about z {tau_z.mean():+.4f} N m with the sign of the rotation ({np.degrees(dyaw):+.0f} deg)", c_mean, float(abs(tau_z.mean())), [0, 0, float(np.sign(dyaw))]))
            elif rotating and not kn:
                funcs.append(ContactFunction(i, "drive_rotation", "unknown", "active fingertip during the rotation; torque unknown (no forces in video)", 0.3 * c_mean))
            others = tot[on] - f
            if kn and np.linalg.norm(others, axis=1).mean() > 0.2 and (f * others).sum(1).mean() < -0.1 * np.linalg.norm(others, axis=1).mean() * np.linalg.norm(f, axis=1).mean() and dxy < 0.01:
                funcs.append(ContactFunction(i, "resist_translation", "stick", f"force opposes the other contacts' net force (cos = {((f * others).sum(1) / (np.linalg.norm(f, axis=1) * np.linalg.norm(others, axis=1) + 1e-9)).mean():+.2f}); object translation {dxy * 100:.1f} cm", c_mean, float(np.linalg.norm(f, axis=1).mean()), (-others.mean(0) / (np.linalg.norm(others.mean(0)) + 1e-9)).round(3).tolist()))
            if not rotating and abs(wz[sl]).max() < 0.3 and act[i][b - 1 - a] if (b - 1 - a) < len(act[i][sl]) else False:
                funcs.append(ContactFunction(i, "stabilize_orientation", "stick", "active while the object is at rest at the end of the phase", 0.7 * c_mean))
            if rotating:
                pw = np.array([quat_to_mat(pose[k, 3:]) @ P[i][k] + pose[k, :3] for k in range(a, b) if act[i][k]])
                if len(pw) > 2 and np.linalg.norm(pw - pw.mean(0), axis=1).max() < 0.005:
                    funcs.append(ContactFunction(i, "maintain_pivot", "stick", f"world position fixed within {np.linalg.norm(pw - pw.mean(0), axis=1).max() * 1000:.1f} mm during the rotation", c_mean))
            if act[i][a] and not act[i][b - 1] or any(m == "slide" for m in mode[i][sl]):
                funcs.append(ContactFunction(i, "permit_slip_release", "slide" if any(m == "slide" for m in mode[i][sl]) else "off", "contact released or sliding inside the phase", c_mean))
        pairs = []
        for x in ids:
            for y in ids:
                if x < y and act[x][sl].any() and act[y][sl].any() and known[x][sl].any():
                    nx, ny = N[x][sl][act[x][sl]].mean(0), N[y][sl][act[y][sl]].mean(0)
                    if nx @ ny < -0.8:
                        fnx = (F[x][sl] * -N[x][sl]).sum(1)[act[x][sl]].mean(); fny = (F[y][sl] * -N[y][sl]).sum(1)[act[y][sl]].mean()
                        if min(fnx, fny) > 0.3:
                            pairs.append([x, y, float(min(fnx, fny))])
        airborne = bool(pose[sl, 2].min() > rec.object_dims[2] / 2 + 0.02)
        phases.append(ContactPhase(
            phase_id=pid, t_start=float(ts[a]), t_end=float(ts[b - 1]), object_start=pose[a].tolist(), object_end=pose[b - 1].tolist(),
            objective=dict(type="yaw" if rotating else "hold", delta_rad=dyaw, tol_rad=float(yaw_tol), keep_upright=True, translation_m=dxy,
                           airborne_in_teacher=airborne),
            net_wrench_obj=[0, 0, 0, 0, 0, float(rec.inertia_diag[2] * np.gradient(wz[sl], rec.dt).mean()) if rec.inertia_diag is not None else 0.0],
            compatible_wrench_set=dict(type="quasi_static_balance", tol_N=0.5, note="any contact set whose wrench balances gravity (+ small inertial torque) and realizes the listed functions"),
            functions=[f.to_dict() for f in funcs], constrained_dofs=["roll", "pitch"] + (["x", "y"] if dxy < 0.01 else []),
            allowed_dofs=["yaw"] if rotating else [], internal_force_pairs=pairs,
            confidence=float(np.mean([f.confidence for f in funcs])) if funcs else 0.2,
            unobserved=unobserved + (["palm_underside"] if rec.source == "human_video" else [])))
    return phases


def summarize(phases) -> str:
    lines = []
    for p in phases:
        fs = ", ".join(f"{f['contact_id']}:{f['function']}" for f in p.functions) or "-"
        lines.append(f"phase {p.phase_id} [{p.t_start:.2f}-{p.t_end:.2f}s] {p.objective['type']} dyaw={np.degrees(p.objective['delta_rad']):+.0f} deg  {fs}  pairs={p.internal_force_pairs}")
    return "\n".join(lines)
