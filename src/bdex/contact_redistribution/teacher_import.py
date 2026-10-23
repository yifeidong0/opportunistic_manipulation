"""Teacher records: (T0) a clearly labelled SYNTHETIC multifinger reference built from quasi-static force balance,
(T1) the human-video annotation importer, plus the contact-flow overlay renderer.

T0 synthetic teacher (not a learned or recorded dexterous policy): a palm-up hand holds the cuboid in the air, three
fingertips (thumb on the -y face, index and middle on the +y face) and the palm (bottom face) are the contacts. The
object yaw follows a smooth profile; at every step the contact forces are the minimum-squeeze solution of a linear
program: force/torque balance with gravity and the inertial torque, linearized Coulomb cones (8 facets), unilateral
normals, and a minimum thumb/index squeeze (internal force) during the airborne phase. Phases: (A) rest on the palm,
fingers close; (B) palm releases, fingers carry and rotate the object; (C) palm support returns, fingers open.
All quantities are marked `source = "synthetic"`.

T1 human video: manual keyframe annotations (JSON schema in docs/contact_redistribution/VIDEO_ANNOTATION.md) with a
metric calibration; cuboid pose and fingertip contact pixels are mapped to cuboid-local coordinates (top-down view:
contact height on vertical faces is unobservable -> h = 0.5 with the `unknown` flag), forces are unknown, missing
frames are interpolated conservatively and flagged.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
from scipy.optimize import linprog

from bdex.contact_redistribution.schemas import ContactSample, TeacherRecord
from bdex.geometry import quat_to_mat, yaw_quat

G = 9.81
CONE_FACETS = 8


def _cone_rows(n: np.ndarray, mu: float):
    """Linearized friction cone for force f (on the object) with inward normal -n: returns (A_ub, b_ub) rows so that
    A f <= 0 encodes  f_t_k <= mu * f_n  for 8 tangent directions, and -f_n <= 0 (unilateral)."""
    n = n / np.linalg.norm(n)
    a = np.array([1.0, 0, 0]) if abs(n[0]) < 0.9 else np.array([0, 1.0, 0])
    t1 = np.cross(n, a); t1 /= np.linalg.norm(t1)
    t2 = np.cross(n, t1)
    inward = -n                                    # force on the object points into the object
    rows = [-inward]                               # -(f . inward) <= 0
    for k in range(CONE_FACETS):
        th = 2 * np.pi * k / CONE_FACETS
        tk = np.cos(th) * t1 + np.sin(th) * t2
        rows.append(tk - mu * inward)              # f.tk - mu f.inward <= 0
    return np.array(rows)


def solve_contact_forces(points, normals, mus, active, f_ext, tau_ext, min_normal=None):
    """Minimum-sum-of-normal-forces contact forces (object frame) balancing external wrench (f_ext, tau_ext) on the
    object: sum f_i = -f_ext, sum p_i x f_i = -tau_ext. Returns (forces (k,3), ok)."""
    k = len(points)
    idx = [i for i in range(k) if active[i]]
    if not idx:
        return np.zeros((k, 3)), False
    nv = 3 * len(idx)
    A_eq = np.zeros((6, nv)); b_eq = np.concatenate([-f_ext, -tau_ext])
    A_ub, b_ub, c = [], [], np.zeros(nv)
    for j, i in enumerate(idx):
        sl = slice(3 * j, 3 * j + 3)
        A_eq[:3, sl] = np.eye(3)
        px = np.array([[0, -points[i][2], points[i][1]], [points[i][2], 0, -points[i][0]], [-points[i][1], points[i][0], 0]])
        A_eq[3:, sl] = px
        rows = _cone_rows(np.asarray(normals[i]), mus[i])
        blk = np.zeros((len(rows), nv)); blk[:, sl] = rows
        A_ub.append(blk); b_ub.append(np.zeros(len(rows)))
        inward = -np.asarray(normals[i]) / np.linalg.norm(normals[i])
        c[sl] = inward                              # objective: sum of normal forces
        if min_normal is not None and min_normal[i] > 0:
            blk = np.zeros((1, nv)); blk[0, sl] = -inward
            A_ub.append(blk); b_ub.append(np.array([-min_normal[i]]))
    res = linprog(c, A_ub=np.concatenate(A_ub), b_ub=np.concatenate(b_ub), A_eq=A_eq, b_eq=b_eq, bounds=[(None, None)] * nv,
                  method="highs")
    f = np.zeros((k, 3))
    if res.success:
        for j, i in enumerate(idx):
            f[i] = res.x[3 * j:3 * j + 3]
    return f, bool(res.success)


def synthetic_teacher(dims=(0.12, 0.10, 0.06), mass=0.25, goal_yaw=np.pi / 2, dt=0.02, name="synthetic_cuboid_01",
                      z_hold=0.15, mu_finger=0.8, mu_palm=0.6, squeeze=1.5) -> TeacherRecord:
    L, W, H = dims
    I = mass / 12.0 * np.array([W ** 2 + H ** 2, L ** 2 + H ** 2, L ** 2 + W ** 2])
    tA, tB, tC = 0.6, 2.4, 3.0
    T = int(round(tC / dt)) + 1
    ts = np.arange(T) * dt
    # yaw profile: smooth-step over [tA, tB]
    s = np.clip((ts - tA) / (tB - tA), 0, 1)
    yaw = goal_yaw * (s ** 2 * (3 - 2 * s))
    wz = np.gradient(yaw, dt)
    az = np.gradient(wz, dt)
    z = z_hold + 0.01 * np.sin(np.pi * s)                 # slight lift while carried by the fingers
    # contacts in the object frame (point, outward normal)
    contacts = {
        "palm": (np.array([0.0, 0.0, -H / 2]), np.array([0, 0, -1.0]), mu_palm),
        "thumb": (np.array([-0.15 * L, -W / 2, 0.2 * H]), np.array([0, -1.0, 0]), mu_finger),
        "index": (np.array([0.30 * L, W / 2, 0.2 * H]), np.array([0, 1.0, 0]), mu_finger),
        "middle": (np.array([-0.10 * L, W / 2, 0.1 * H]), np.array([0, 1.0, 0]), mu_finger),
    }
    ids = list(contacts)
    pts = [contacts[i][0] for i in ids]
    nrm = [contacts[i][1] for i in ids]
    mus = [contacts[i][2] for i in ids]
    pose, twist, samples = [], [], []
    for k, t in enumerate(ts):
        q = yaw_quat(yaw[k])
        R = quat_to_mat(q)
        pose.append([0.0, 0.0, z[k], *q])
        vz = (z[min(k + 1, T - 1)] - z[max(k - 1, 0)]) / (2 * dt)
        twist.append([0.0, 0.0, vz, 0.0, 0.0, wz[k]])
        # external wrench on the object in the object frame: gravity + inertia (az about z, vertical accel ignored)
        g_obj = R.T @ np.array([0, 0, -mass * G])
        tau_ext = -np.array([0, 0, I[2] * az[k]])         # balance: sum torques = I alpha  ->  sum = -tau_ext
        palm_on = t < tA or t >= tB
        fingers_on = t >= 0.3 and t < tC - 0.2
        active = [palm_on, fingers_on, fingers_on, fingers_on]
        mn = [0, squeeze if (fingers_on and not palm_on) else 0.3, squeeze if (fingers_on and not palm_on) else 0.3, 0]
        f, ok = solve_contact_forces(pts, nrm, mus, active, g_obj, tau_ext, mn)
        for i, cid in enumerate(ids):
            fi = f[i]
            inward = -nrm[i]
            fn = float(fi @ inward)
            ft = float(np.linalg.norm(fi - fn * inward))
            mode = "off" if not active[i] else ("slide" if ft > 0.95 * mus[i] * max(fn, 1e-9) else "stick")
            samples.append(ContactSample(t=float(t), contact_id=cid, active=bool(active[i]), p_obj=pts[i].tolist(),
                                         n_obj=nrm[i].tolist(), f_obj=fi.round(5).tolist(), f_known=bool(ok and active[i]),
                                         v_rel=0.0, mode=mode, confidence=0.9 if ok else 0.3, source="synthetic",
                                         unknown=[] if ok else ["f_obj"]).to_dict())
    rec = TeacherRecord(name=name, source="synthetic", dt=dt, object_dims=list(dims), object_dims_sigma=[0.0, 0.0, 0.0], mass=mass,
                        inertia_diag=I.tolist(), t=ts.tolist(), pose=pose, twist=twist,
                        target_pose=[0.0, 0.0, z_hold, *yaw_quat(goal_yaw)], contacts=samples,
                        supports=[dict(name="palm", t_on=0.0, t_off=tA, kind="support"), dict(name="palm", t_on=tB, t_off=tC, kind="support")],
                        notes="SYNTHETIC teacher: quasi-static LP contact forces, airborne in-hand yaw rotation. Not a recorded dexterous demonstration.",
                        frames=dict(world="z up, table at z=0", object="x along L, y along W, z along H, origin at centroid",
                                    forces="N, ON the object BY the contact, object frame"))
    return rec


# ----------------------------------------------------------------------------------------------- human video (T1)

def load_video_annotation(path) -> dict:
    return json.loads(Path(path).read_text())


def _px_to_m(ann: dict):
    """Top-down metric calibration: px_per_m from a known reference (ruler) or explicit value; origin pixel."""
    cal = ann["calibration"]
    if "px_per_m" in cal:
        ppm = float(cal["px_per_m"])
    else:
        p0, p1 = np.array(cal["reference_px"][0], float), np.array(cal["reference_px"][1], float)
        ppm = float(np.linalg.norm(p1 - p0) / cal["reference_length_m"])
    origin = np.array(cal.get("origin_px", [0, 0]), float)
    flip_y = -1.0 if cal.get("image_y_down", True) else 1.0
    return ppm, origin, flip_y


def human_video_record(ann: dict, name=None) -> tuple[TeacherRecord, dict]:
    """Keyframe annotations -> TeacherRecord in cuboid-local coordinates + diagnostics (reprojection error, coverage)."""
    ppm, origin, flip_y = _px_to_m(ann)
    dims = ann["cuboid"]["dims_m"]
    sig = ann["cuboid"].get("dims_sigma_m", [0.01, 0.01, 0.02])
    L, W, H = dims
    kf = sorted(ann["keyframes"], key=lambda k: k["t"])
    fps = float(ann["video"]["fps"])
    dt = 1.0 / fps
    t0, t1 = kf[0]["t"], kf[-1]["t"]
    ts = np.arange(t0, t1 + 1e-9, dt)
    kt = np.array([k["t"] for k in kf])
    cx = np.array([k["cube"]["center_px"][0] for k in kf]); cy = np.array([k["cube"]["center_px"][1] for k in kf])
    yaw_k = np.unwrap(np.deg2rad([k["cube"]["yaw_deg"] for k in kf]))
    cxi, cyi, yawi = np.interp(ts, kt, cx), np.interp(ts, kt, cy), np.interp(ts, kt, yaw_k)
    ids = sorted({c["id"] for k in kf for c in k.get("contacts", [])})
    pose, twist, samples, reproj = [], [], [], []
    for i, t in enumerate(ts):
        xm = (cxi[i] - origin[0]) / ppm
        ym = flip_y * (cyi[i] - origin[1]) / ppm
        q = yaw_quat(yawi[i])
        pose.append([xm, ym, H / 2, *q])
        wz = (yawi[min(i + 1, len(ts) - 1)] - yawi[max(i - 1, 0)]) / (2 * dt)
        twist.append([0, 0, 0, 0, 0, wz])
        is_key = np.any(np.abs(kt - t) < dt / 2)
        kidx = int(np.argmin(np.abs(kt - t)))
        R = quat_to_mat(q)
        for cid in ids:
            # contact pixel: annotated at keyframes, linearly interpolated between
            tr = [(k["t"], c) for k in kf for c in k.get("contacts", []) if c["id"] == cid]
            tt = np.array([a for a, _ in tr]); on = np.array([bool(c.get("active", True)) for _, c in tr])
            px = np.array([c["px"] for _, c in tr], float)
            j = int(np.searchsorted(tt, t, side="right") - 1)
            j0, j1 = max(j, 0), min(j + 1, len(tt) - 1)
            a = 0.0 if tt[j1] == tt[j0] else float(np.clip((t - tt[j0]) / (tt[j1] - tt[j0]), 0, 1))
            p_px = (1 - a) * px[j0] + a * px[j1]
            active = bool(on[j0] and on[j1])
            occl = bool(tr[j0][1].get("occluded", False) or tr[j1][1].get("occluded", False))
            pw = np.array([(p_px[0] - origin[0]) / ppm, flip_y * (p_px[1] - origin[1]) / ppm, 0.0])
            p_obj = R.T @ (pw - np.array([xm, ym, 0.0]))
            # snap to the nearest vertical face; height unobservable
            cand = [(abs(p_obj[0] - L / 2), [1, 0, 0]), (abs(p_obj[1] - W / 2), [0, 1, 0]), (abs(p_obj[0] + L / 2), [-1, 0, 0]), (abs(p_obj[1] + W / 2), [0, -1, 0])]
            d, n_obj = min(cand, key=lambda c: c[0])
            p_snap = p_obj.copy(); p_snap[2] = 0.0
            if n_obj[0] != 0:
                p_snap[0] = n_obj[0] * L / 2
            else:
                p_snap[1] = n_obj[1] * W / 2
            p_snap[0] = np.clip(p_snap[0], -L / 2, L / 2); p_snap[1] = np.clip(p_snap[1], -W / 2, W / 2)
            conf = (0.8 if is_key else 0.5) * (0.5 if occl else 1.0) * float(np.exp(-d / 0.02))
            if is_key and active:
                reproj.append(dict(t=float(t), contact_id=cid, face_distance_m=float(d)))
            samples.append(ContactSample(t=float(t), contact_id=cid, active=active, p_obj=p_snap.round(4).tolist(), n_obj=n_obj,
                                         f_obj=[0, 0, 0], f_known=False, v_rel=0.0, mode="stick" if active else "off",
                                         confidence=round(conf, 3), source="annotated" if is_key else "interpolated",
                                         unknown=["f_obj", "height_on_face", "v_rel"] + (["occluded"] if occl else [])).to_dict())
    rec = TeacherRecord(name=name or ann["video"]["name"], source="human_video", dt=dt, object_dims=dims, object_dims_sigma=sig, mass=None,
                        inertia_diag=None, t=ts.tolist(), pose=pose, twist=twist,
                        target_pose=pose[-1], contacts=samples,
                        supports=[dict(name="palm", t_on=t0, t_off=t1, kind="support_unknown_occluded")],
                        notes=ann.get("notes", "") + " Forces, contact heights and palm occlusion are UNKNOWN (monocular top-down).",
                        frames=dict(world="table plane, x right / y up in the image after calibration", object="x along L, y along W, z along H"))
    diag = dict(n_keyframes=len(kf), n_frames=len(ts), contacts=ids,
                reprojection_face_distance_m=dict(mean=float(np.mean([r["face_distance_m"] for r in reproj])) if reproj else None,
                                                  max=float(np.max([r["face_distance_m"] for r in reproj])) if reproj else None),
                px_per_m=ppm, dims_m=dims, dims_sigma_m=sig, calibration=ann["calibration"].get("method", "unspecified"))
    return rec, diag


def export_tracks(rec: TeacherRecord, out_dir):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    rec.save(out / "teacher_record.json")
    tracks = dict(name=rec.name, source=rec.source, dt=rec.dt, object_dims=rec.object_dims, object_dims_sigma=rec.object_dims_sigma,
                  contacts=rec.contacts, pose=rec.pose)
    (out / "contact_tracks.json").write_text(json.dumps(tracks, indent=0))
    with open(out / "contact_tracks.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t", "contact_id", "active", "px_obj", "py_obj", "pz_obj", "nx", "ny", "nz", "fx", "fy", "fz", "f_known", "mode", "confidence", "source"])
        for c in rec.contacts:
            w.writerow([c["t"], c["contact_id"], int(c["active"]), *c["p_obj"], *c["n_obj"], *c["f_obj"], int(c["f_known"]), c["mode"], c["confidence"], c["source"]])
    return out


# ----------------------------------------------------------------------------------------------- overlay rendering

COLORS = {"thumb": (220, 60, 60), "index": (60, 160, 220), "middle": (60, 190, 90), "ring": (230, 170, 40), "palm": (150, 90, 200),
          "pinky": (200, 120, 60)}


def _color(cid):
    return COLORS.get(cid, (120, 120, 120))


def render_overlay(rec: TeacherRecord, frames_fn, out_path, ppm: float, origin, flip_y: float = -1.0, fps=None, trail_s=1.0,
                   title=None):
    """Draw cuboid outline/axes, contact points and contact-flow trails on top of frames.
    frames_fn(i) -> HxWx3 uint8 frame for time index i (None -> blank canvas). Measured/annotated samples: filled
    dots; interpolated: hollow; inactive: faded; confidence -> alpha. Timestamp and source in the corner."""
    from PIL import Image, ImageDraw
    from bdex.contact_redistribution.video import write_mp4
    L, W, H = rec.object_dims
    ts = np.asarray(rec.t)
    by_t = {}
    for c in rec.contacts:
        by_t.setdefault(round(c["t"], 6), []).append(c)
    hist = {}
    out = []
    to_px = lambda x, y: (origin[0] + x * ppm, origin[1] + flip_y * y * ppm)
    for i, t in enumerate(ts):
        f = frames_fn(i)
        if f is None:
            f = np.full((480, 640, 3), 245, np.uint8)
        im = Image.fromarray(f).convert("RGBA")
        d = ImageDraw.Draw(im, "RGBA")
        x, y, z, *q = rec.pose[i]
        R = quat_to_mat(np.array(q))
        corners = [R @ np.array([sx * L / 2, sy * W / 2, 0]) + np.array([x, y, 0]) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        poly = [to_px(c[0], c[1]) for c in corners]
        d.polygon(poly, outline=(30, 30, 30, 255), width=2)
        ax = R @ np.array([L / 2 + 0.02, 0, 0]) + np.array([x, y, 0]); ay = R @ np.array([0, W / 2 + 0.02, 0]) + np.array([x, y, 0])
        d.line([to_px(x, y), to_px(ax[0], ax[1])], fill=(200, 40, 40, 255), width=3)
        d.line([to_px(x, y), to_px(ay[0], ay[1])], fill=(40, 160, 40, 255), width=3)
        for c in by_t.get(round(t, 6), []):
            pw = R @ np.array(c["p_obj"]) + np.array([x, y, 0])
            px = to_px(pw[0], pw[1])
            col = _color(c["contact_id"])
            alpha = int(80 + 175 * float(c["confidence"]))
            if c["active"]:
                hist.setdefault(c["contact_id"], []).append((t, px))
            h = [(tt, p) for tt, p in hist.get(c["contact_id"], []) if t - tt <= trail_s]
            for (t_a, p_a), (t_b, p_b) in zip(h[:-1], h[1:]):
                d.line([p_a, p_b], fill=col + (int(60 + 180 * (1 - (t - t_b) / trail_s)),), width=2)
            r = 6
            if not c["active"]:
                d.ellipse([px[0] - 3, px[1] - 3, px[0] + 3, px[1] + 3], outline=col + (90,), width=1)
            elif c["source"] in ("interpolated",):
                d.ellipse([px[0] - r, px[1] - r, px[0] + r, px[1] + r], outline=col + (alpha,), width=2)
            else:
                d.ellipse([px[0] - r, px[1] - r, px[0] + r, px[1] + r], fill=col + (alpha,))
            d.text((px[0] + 8, px[1] - 6), c["contact_id"], fill=col + (255,))
        lines = [title or rec.name, f"t = {t:5.2f} s   source: {rec.source}", "filled = annotated/measured, hollow = interpolated, faint = inactive; forces " +
                 ("known" if any(cc["f_known"] for cc in by_t.get(round(t, 6), [])) else "UNKNOWN")]
        for k, s in enumerate(lines):
            d.rectangle([6, 6 + 16 * k, 10 + 6.5 * len(s), 20 + 16 * k], fill=(255, 255, 255, 220))
            d.text((9, 7 + 16 * k), s, fill=(20, 20, 20, 255))
        out.append(np.asarray(im.convert("RGB")))
    write_mp4(out_path, out, fps=fps or int(round(1 / rec.dt)))
    return out_path


def crop_to_rotation(rec: TeacherRecord, goal_rad: float, phases=None):
    """Human clips contain several in-hand rotations; the student task is one yaw goal. Return the sub-record over
    the contiguous window of phases whose net yaw change is closest to the goal (window boundaries at phase limits),
    plus the window. The caller re-infers phases on the cropped record."""
    from bdex.contact_redistribution.phase_inference import infer_phases
    phases = phases or infer_phases(rec)
    ts = np.asarray(rec.t)
    best = None
    for i in range(len(phases)):
        tot = 0.0
        for j in range(i, len(phases)):
            tot += phases[j].objective["delta_rad"]
            err = abs(abs(tot) - abs(goal_rad))
            if best is None or err < best[0]:
                best = (err, phases[i].t_start, phases[j].t_end, tot)
    _, t0, t1, tot = best
    m = (ts >= t0 - 1e-9) & (ts <= t1 + 1e-9)
    idx = np.nonzero(m)[0]
    sub = TeacherRecord(name=rec.name + "_crop", source=rec.source, dt=rec.dt, object_dims=rec.object_dims, object_dims_sigma=rec.object_dims_sigma,
                        mass=rec.mass, inertia_diag=rec.inertia_diag, t=(ts[idx] - ts[idx[0]]).tolist(), pose=[rec.pose[k] for k in idx],
                        twist=[rec.twist[k] for k in idx], target_pose=rec.pose[idx[-1]],
                        contacts=[dict(c, t=round(c["t"] - ts[idx[0]], 6)) for c in rec.contacts if t0 - 1e-9 <= c["t"] <= t1 + 1e-9],
                        supports=rec.supports, notes=rec.notes + f" Cropped to [{t0:.2f}, {t1:.2f}] s (net yaw {np.degrees(tot):+.0f} deg) for a {np.degrees(goal_rad):+.0f} deg goal.",
                        frames=rec.frames)
    return sub, dict(t0=float(t0), t1=float(t1), net_yaw_deg=float(np.degrees(tot)))
