"""Monocular tracker for the in-hand ball reorientation video (video/inhand-reorient.mp4).

Per frame: ball circle (blue HSV mask, RANSAC circle on rim points that border background, not skin), 3-D ball
rotation (LK tracks on the ball, orthographic back-projection to the unit sphere, Kabsch + RANSAC against a keyframe,
SIFT loop closure on the logo), MediaPipe fingertips with a distance-to-centre contact rule plus an identity-free
rim-skin proxy, and the Newton-Euler wrench of the tracked motion. Assumes a camera looking straight down the world z
axis (z toward the camera) and an orthographic sphere.

  PYTHONPATH=src python scripts/gct/track_ball.py          (conda env bball)
Outputs: results/gct/teachers/ball_video/{reference.npz, meta.json, overlay.mp4, rotation.png}
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import median_filter
from scipy.signal import savgol_filter
from scipy.spatial.transform import Rotation as Rot

R_BALL, M_BALL, G = 0.0325, 0.25, np.array([0.0, 0.0, -9.81])
I_BALL = 0.4 * M_BALL * R_BALL ** 2                      # solid sphere
TIPS, NAMES = [4, 8, 12, 16, 20], ["thumb", "index", "middle", "ring", "pinky"]
C_LO, C_HI = 0.75, 1.2                                   # contact rule: tip within [0.75 r, 1.2 r] of the centre
N_ARC = 72                                               # rim-skin proxy: 5-degree bins
RNG = np.random.default_rng(0)


def frames(path):
    cap = cv2.VideoCapture(path)
    while (r := cap.read())[0]:
        yield r[1]


def masks(fr):
    """Blue ball mask (hue 90-130) and skin mask (orange hue, high saturation; the beige wall has S < 90)."""
    h, s, v = cv2.split(cv2.cvtColor(fr, cv2.COLOR_BGR2HSV))
    blue = ((h > 90) & (h < 130) & (s > 30) & (v > 40)).astype(np.uint8)
    blue = cv2.morphologyEx(blue, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    blue = cv2.morphologyEx(blue, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    skin = (((h < 25) | (h > 165)) & (s > 95) & (v > 50)).astype(np.uint8)
    return blue, skin


def circle_3pt(p):
    A = np.c_[2 * p, np.ones(len(p))]
    sol, *_ = np.linalg.lstsq(A, (p ** 2).sum(1), rcond=None)    # Kasa fit (exact for 3 points)
    c = sol[:2]
    return c, float(np.sqrt(max(sol[2] + c @ c, 0.0)))


def fit_circle(blue, skin, r_prior=None, thr=3.0):
    """RANSAC circle on the outer contour of the largest blue component, dropping contour points next to skin or the
    image border (finger occlusions); least-squares refit on the inliers. Returns (cx, cy, r, inlier count)."""
    cnts, _ = cv2.findContours(blue, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cnts:
        return None
    pts = max(cnts, key=cv2.contourArea)[:, 0, :]          # outer contour of the largest blue blob
    near_skin = cv2.dilate(skin, np.ones((21, 21), np.uint8))[pts[:, 1], pts[:, 0]] > 0
    H, W = blue.shape
    border = (pts[:, 0] < 3) | (pts[:, 1] < 3) | (pts[:, 0] > W - 4) | (pts[:, 1] > H - 4)
    pts = pts[~near_skin & ~border].astype(float)
    if len(pts) < 30:
        return None
    best, best_n = None, 0
    for _ in range(300):
        c, r = circle_3pt(pts[RNG.choice(len(pts), 3, replace=False)])
        if r_prior is not None and abs(r - r_prior) > 0.1 * r_prior:
            continue
        nin = int((np.abs(np.linalg.norm(pts - c, axis=1) - r) < thr).sum())
        if nin > best_n:
            best, best_n = (c, r), nin
    if best is None:
        return None
    c, r = circle_3pt(pts[np.abs(np.linalg.norm(pts - best[0], axis=1) - best[1]) < thr])
    return c[0], c[1], r


def sphere(p, circ):
    """Orthographic back-projection of pixels onto the unit sphere, world axes (x right, y up, z toward camera)."""
    u, v = (p[:, 0] - circ[0]) / circ[2], (p[:, 1] - circ[1]) / circ[2]
    return np.c_[u, -v, np.sqrt(np.clip(1 - u ** 2 - v ** 2, 0, None))]


def kabsch(a, b):
    """Rotation R minimising |R a_i - b_i|."""
    U, _, Vt = np.linalg.svd(a.T @ b)
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    return Vt.T @ np.diag([1, 1, d]) @ U.T


def ransac_rotation(s0, s1, r_px, thr_px=2.0, iters=200):
    thr = thr_px / r_px
    best = np.zeros(len(s0), bool)
    for _ in range(iters):
        idx = RNG.choice(len(s0), 3, replace=False)
        inl = np.linalg.norm((kabsch(s0[idx], s1[idx]) @ s0.T).T - s1, axis=1) < thr
        if inl.sum() > best.sum():
            best = inl
    return kabsch(s0[best], s1[best]), best


def detect(g, circ, blue, skin, existing, n_max=200, iso=0.3):
    """Shi-Tomasi corners on the eroded ball disc (< 0.8 r, away from skin). iso > 0 additionally keeps only
    corners whose structure-tensor eigenvalue ratio exceeds iso (drops edge-like points on the logo's concentric
    rings, which slide along the edge under rotation about the centre: aperture problem)."""
    m = np.zeros_like(blue)
    cv2.circle(m, (int(circ[0]), int(circ[1])), int(0.8 * circ[2]), 1, -1)
    m &= cv2.erode(blue, np.ones((15, 15), np.uint8)) & (cv2.dilate(skin, np.ones((25, 25), np.uint8)) == 0)
    for p in existing:
        cv2.circle(m, (int(p[0]), int(p[1])), 8, 0, -1)
    new = cv2.goodFeaturesToTrack(g, n_max, 0.01, 8, mask=m * 255, blockSize=7)
    if new is None:
        return np.zeros((0, 2), np.float32)
    new = new[:, 0, :]
    if iso > 0:
        ev = cv2.cornerEigenValsAndVecs(g, 7, 3)[new[:, 1].astype(int), new[:, 0].astype(int)]
        new = new[np.minimum(ev[:, 0], ev[:, 1]) > iso * np.maximum(ev[:, 0], ev[:, 1])]
    return new


def logo_rotation(g0, g1, c0, c1):
    """In-plane rotation (deg, CCW positive, modulo 360) of the ball texture between two frames: SIFT on the central
    disc + RANSAC similarity. Independent of the tracker; only reliable when the lighting of the embossed logo is
    similar (orientations close modulo 360), so it is used as a loop-closure check on the first vs last frame."""
    sift, out = cv2.SIFT_create(), []
    for g, c in ((g0, c0), (g1, c1)):
        m = np.zeros_like(g)
        cv2.circle(m, (int(c[0]), int(c[1])), int(0.6 * c[2]), 255, -1)
        out.append(sift.detectAndCompute(g, m))
    (k0, d0), (k1, d1) = out
    mt = [p for p, q in cv2.BFMatcher().knnMatch(d0, d1, k=2) if p.distance < 0.8 * q.distance]
    if len(mt) < 8:
        return None, len(mt)
    p0 = np.float32([k0[m.queryIdx].pt for m in mt]) - c0[:2]
    p1 = np.float32([k1[m.trainIdx].pt for m in mt]) - c1[:2]
    M, inl = cv2.estimateAffinePartial2D(p0, p1, method=cv2.RANSAC, ransacReprojThreshold=4.0)
    return (None, 0) if M is None else (float(-np.degrees(np.arctan2(M[1, 0], M[0, 0]))), int(inl.sum()))


def smooth_quat(Rs):
    """wxyz quaternions of Rs made sign-continuous (raw) and lightly Savitzky-Golay smoothed (renormalised)."""
    q = Rot.from_matrix(Rs).as_quat()[:, [3, 0, 1, 2]]
    for k in range(1, len(q)):
        q[k] *= np.sign(q[k] @ q[k - 1]) or 1.0
    qs = savgol_filter(q, 9, 2, axis=0)
    return q, qs / np.linalg.norm(qs, axis=1, keepdims=True)


def twist_tilt(R):
    q = Rot.from_matrix(R).as_quat()                     # xyzw
    return 2 * np.arctan2(q[2], q[3]), np.arccos(np.clip(R[2, 2], -1, 1))


def track_rotation(video, C, kf_age=60, iso=0.3):
    """3-D ball rotation. LK tracks t-1 -> t; each track keeps its sphere point at the current keyframe and the
    rotation keyframe -> t is fitted (Kabsch + RANSAC), so R(t) = R_rel R(kf) (kf_age=1: plain frame-to-frame
    accumulation R(t) = dR R(t-1)). The longer baseline stops near-static tracks from passing the 2-px inlier test
    when the per-frame motion is only ~1-3 px. Also returns the rim-skin proxy and the first/last grey frames."""
    T = len(C)
    Rs, n_tracks, inl_frac, rot_ok = [np.eye(3)], np.zeros(T, int), np.zeros(T), np.ones(T, bool)
    rim_skin, g_first = np.zeros((T, N_ARC), bool), None
    prev_g, pts, anc, R_kf, R_rel, kf = None, np.zeros((0, 2), np.float32), np.zeros((0, 3)), np.eye(3), np.eye(3), 0
    lk = dict(winSize=(21, 21), maxLevel=3, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01))
    ang = np.radians(np.arange(0, 360, 360 / N_ARC))[:, None]
    for k, fr in enumerate(frames(video)):
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        blue, skin = masks(fr)
        rad = C[k, 2] * np.linspace(1.02, 1.12, 5)[None, :]
        xs = np.clip((C[k, 0] + rad * np.cos(ang)).astype(int), 0, g.shape[1] - 1)
        ys = np.clip((C[k, 1] - rad * np.sin(ang)).astype(int), 0, g.shape[0] - 1)
        rim_skin[k] = skin[ys, xs].any(1)                # skin just outside the rim, per world-frame image angle
        if k > 0:
            R_k, ok = (Rs[-1] @ Rs[-2].T if k > 1 else np.eye(3)) @ Rs[-1], False   # constant-velocity fallback
            if len(pts) >= 8:
                p1, s1, _ = cv2.calcOpticalFlowPyrLK(prev_g, g, pts.reshape(-1, 1, 2), None, **lk)
                p0b, s2, _ = cv2.calcOpticalFlowPyrLK(g, prev_g, p1, None, **lk)
                p1, p0b = p1[:, 0, :], p0b[:, 0, :]
                good = (s1[:, 0] == 1) & (s2[:, 0] == 1) & (np.linalg.norm(p0b - pts, axis=1) < 1.0)
                rr = np.linalg.norm(p1 - C[k, :2], axis=1) / C[k, 2]
                xi, yi = np.clip(p1[:, 0].astype(int), 0, g.shape[1] - 1), np.clip(p1[:, 1].astype(int), 0, g.shape[0] - 1)
                good &= (rr < 0.85) & (skin[yi, xi] == 0)
                pts, anc = p1[good], anc[good]
                n_tracks[k] = len(pts)
                if len(pts) >= 8:
                    R_c, inl = ransac_rotation(anc, sphere(pts, C[k]), C[k, 2])
                    inl_frac[k] = inl.mean()
                    if inl.sum() >= 6 and inl.mean() >= 0.3:
                        R_rel, R_k, ok = R_c, R_c @ R_kf, True
                        pts, anc = pts[inl], anc[inl]
            rot_ok[k] = ok
            Rs.append(R_k)
        if k == 0 or len(pts) < 60 or k - kf >= kf_age or np.degrees(Rot.from_matrix(R_rel).magnitude()) > 30:
            pts = np.vstack([pts, detect(g, C[k], blue, skin, pts, iso=iso)]).astype(np.float32)
            anc, R_kf, R_rel, kf = sphere(pts, C[k]), Rs[-1], np.eye(3), k     # new keyframe
        prev_g, g_first = g, (g if k == 0 else g_first)
    return np.array(Rs), n_tracks, inl_frac, rot_ok, rim_skin, g_first, prev_g


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", default="video/inhand-reorient.mp4")
    ap.add_argument("--model", default="assets/models/hand_landmarker.task")
    ap.add_argument("--out", default="results/gct/teachers/ball_video")
    ap.add_argument("--win", type=int, default=15, help="Savitzky-Golay window (frames) for derivatives")
    ap.add_argument("--kf-age", type=int, default=60, help="max frames per rotation keyframe (1 = frame-to-frame)")
    ap.add_argument("--iso", type=float, default=0.3, help="min structure-tensor eigenvalue ratio of tracked corners")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    fps = cv2.VideoCapture(a.video).get(cv2.CAP_PROP_FPS)
    dt = 1.0 / fps

    # pass 1: circles + MediaPipe fingertips
    import mediapipe as mp
    from mediapipe.tasks.python import vision
    lm = vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=a.model), running_mode=vision.RunningMode.VIDEO, num_hands=1,
        min_hand_detection_confidence=0.3, min_tracking_confidence=0.3))
    circ_raw, tips, hand_lab = [], [], []
    for k, fr in enumerate(frames(a.video)):
        blue, skin = masks(fr)
        prior = float(np.median([c[2] for c in circ_raw if c is not None])) if sum(c is not None for c in circ_raw) >= 15 else None
        circ_raw.append(fit_circle(blue, skin, prior))
        res = lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)), int(k * dt * 1000))
        H, W = fr.shape[:2]
        tips.append(np.array([[res.hand_landmarks[0][j].x * W, res.hand_landmarks[0][j].y * H] for j in TIPS]) if res.hand_landmarks else np.full((5, 2), np.nan))
        hand_lab.append(res.handedness[0][0].category_name if res.hand_landmarks else "none")
    T = len(circ_raw)
    circ_ok = np.array([c is not None for c in circ_raw])
    C = np.array([c if c is not None else (np.nan,) * 3 for c in circ_raw])
    idx = np.arange(T)
    for j in range(3):                                   # fill gaps, then median(5) + Savitzky-Golay(9, 2)
        C[~circ_ok, j] = np.interp(idx[~circ_ok], idx[circ_ok], C[circ_ok, j])
        C[:, j] = savgol_filter(median_filter(C[:, j], 5, mode="nearest"), 9, 2)
    r_med = float(np.median(C[:, 2]))
    scale, finger_px = 0.065 / (2 * r_med), np.array(tips)

    Rs, n_tracks, inl_frac, rot_ok, rim_skin, g_first, g_last = track_rotation(a.video, C, a.kf_age, iso=a.iso)
    dRs = np.concatenate([np.eye(3)[None], Rs[1:] @ np.transpose(Rs[:-1], (0, 2, 1))])
    loop_deg, loop_inl = logo_rotation(g_first, g_last, C[0], C[-1])
    n_arcs = np.array([int((r & ~np.roll(r, 1)).sum()) if not r.all() else 1 for r in rim_skin])

    # orientation summaries
    tw, tilt = np.array([twist_tilt(R) for R in Rs]).T
    angle_z = np.degrees(np.unwrap(tw))
    theta = np.cumsum(Rot.from_matrix(dRs).as_rotvec(), axis=0)  # integrated world-frame rotation increments (rad)
    dth = np.diff(theta, axis=0)
    z_frac = float(np.abs(dth[:, 2]).sum() / np.linalg.norm(dth, axis=1).sum())   # share of rotation path about z
    quat_raw, quat = smooth_quat(Rs)
    # loop closure: the last frame's logo is registered to frame 0 (SIFT, modulo 360); the residual twist is spread
    # over the frames in proportion to the tracked |d angle_z| (the tracker under-counts during fast phases)
    lc = (loop_deg - angle_z[-1] + 180) % 360 - 180 if loop_deg is not None and loop_inl >= 30 else 0.0
    w_lc = np.r_[0, np.cumsum(np.abs(np.diff(angle_z)))]
    delta = lc * w_lc / max(w_lc[-1], 1e-9)
    angle_lc = angle_z + delta
    quat_lc = smooth_quat(Rot.from_euler("z", delta[:, None], degrees=True).as_matrix() @ Rs)[1]

    # Newton-Euler wrench of the tracked motion
    pos = np.c_[(C[:, 0] - C[0, 0]) * scale, -(C[:, 1] - C[0, 1]) * scale, np.full(T, R_BALL)]
    sg = lambda x, d: savgol_filter(x, a.win, 3, deriv=d, delta=dt, axis=0)
    pos_s, acc = sg(pos, 0), sg(pos, 2)
    omega, alpha = sg(theta, 1), sg(theta, 2)
    F = M_BALL * acc - M_BALL * G
    tau = I_BALL * alpha + np.cross(omega, I_BALL * omega)   # gyroscopic term is zero for an isotropic sphere
    W_man = np.c_[F, tau]
    w_norm = np.linalg.norm(omega, axis=1)
    ax_tilt = np.degrees(np.arccos(np.clip(np.abs(omega[:, 2]) / np.maximum(w_norm, 1e-9), 0, 1)))
    moving = w_norm > 0.3

    # contacts
    d_c = np.linalg.norm(finger_px - C[:, None, :2], axis=2) / C[:, 2:3]
    contact = (d_c >= C_LO) & (d_c <= C_HI)              # nan (no hand) compares False
    contact_obj = np.full((T, 5, 3), np.nan)
    for k in range(T):
        for i in np.where(contact[k])[0]:
            u, v = (finger_px[k, i] - C[k, :2]) / C[k, 2]
            s = np.array([u, -v, np.sqrt(1 - u * u - v * v)]) if u * u + v * v <= 1 else np.array([u, -v, 0.0]) / np.hypot(u, v)
            contact_obj[k, i] = Rs[k].T @ s * R_BALL
    n_contacts = contact.sum(1)
    valid = circ_ok & rot_ok

    t = np.arange(T) * dt
    np.savez(out / "reference.npz", t=t, pos=pos_s, quat=quat, quat_raw=quat_raw, valid=valid, center_px=C[:, :2], radius_px=C[:, 2],
             scale_m_per_px=scale, angle_z_deg=angle_z, angle_z_deg_loopclosed=angle_lc, quat_loopclosed=quat_lc, tilt_deg=np.degrees(tilt), finger_contact=contact, finger_px=finger_px,
             contact_obj=contact_obj, W_man=W_man, omega=omega, alpha=alpha, n_tracks=n_tracks, inlier_frac=inl_frac,
             rim_skin=rim_skin, n_rim_arcs=n_arcs)
    meta = dict(
        source=a.video, object=dict(kind="ball (solid rubber lacrosse ball)", radius_m=R_BALL, mass_kg=M_BALL, inertia_kgm2=I_BALL),
        fps=fps, n_frames=T, duration_s=float(T * dt), scale_m_per_px=scale, radius_px_median=r_med,
        radius_px_rel_std=float(np.std(C[:, 2]) / r_med),
        assumptions=["camera looks straight down the world z axis (z = toward camera = up); image x right = world x, image up = world y",
                     "orthographic projection of a sphere; disc centre = ball centre; ball height fixed at r (pos z = 0.0325 m)",
                     "palm = support under the ball (occluded, far side from the camera); gravity along -z",
                     "R(0) = identity; LK tracks (t-1 -> t) back-projected to the sphere; Kabsch+RANSAC from the current keyframe, "
                     "R(t) = R_rel R(kf), dR = R(t) R(t-1)^T; quat = Savitzky-Golay(9,2)-smoothed R(t), quat_raw unsmoothed"],
        total_angle_z_deg=float(angle_z[-1]), angle_z_range_deg=[float(angle_z.min()), float(angle_z.max())],
        tilt_deg=dict(mean_abs=float(np.degrees(tilt).mean()), max=float(np.degrees(tilt).max()), final=float(np.degrees(tilt[-1]))),
        omega_axis_tilt_deg_when_moving=dict(median=float(np.median(ax_tilt[moving])) if moving.any() else None, frac_moving=float(moving.mean())),
        rotation_path_fraction_about_z=z_frac, keyframe_max_age=a.kf_age,
        loop_closure=dict(logo_rotation_last_vs_first_deg_mod360=loop_deg, sift_inliers=loop_inl,
                          tracked_mod360=float((angle_z[-1] + 180) % 360 - 180), correction_deg=float(lc), total_loopclosed_deg=float(angle_lc[-1]),
                          note="SIFT similarity of the logo disc, frame 0 vs last frame (independent of the tracker, modulo 360); "
                               "angle_z_deg_loopclosed / quat_loopclosed spread the residual over the frames in proportion to |d angle_z|"),
        contact_rule=f"fingertip landmark (MediaPipe 4,8,12,16,20) is in contact when its image distance to the fitted ball centre is in "
                     f"[{C_LO} r, {C_HI} r]; contact point = unit-sphere point in the tip direction (visible hemisphere if inside the disc, "
                     "else equator at that image angle), rotated into the ball frame with R(t)^T, times 0.0325 m",
        contacts=dict(mean=float(n_contacts.mean()), median=float(np.median(n_contacts)), hist={int(c): int((n_contacts == c).sum()) for c in range(6)},
                      per_finger_frac={nm: float(contact[:, i].mean()) for i, nm in enumerate(NAMES)}, hand_detected_frac=float(np.isfinite(finger_px[:, 0, 0]).mean()),
                      handedness_counts={h: hand_lab.count(h) for h in set(hand_lab)},
                      reliability="LOW: the hand is seen palm-side with fingers wrapped behind the ball; on inspected frames MediaPipe "
                                  "returns anatomically implausible skeletons and flips handedness, so finger_contact is a weak signal",
                      rim_skin_proxy=dict(rule="skin pixels at 1.02-1.12 r in 5-deg bins (identity-free; includes palm/hand behind the rim)",
                                          median_arcs=float(np.median(n_arcs)), mean_frac_of_rim=float(rim_skin.mean()))),
        tracking=dict(frames_circle_failed=int((~circ_ok).sum()), frames_rotation_failed=int((~rot_ok).sum()), frames_invalid=int((~valid).sum()),
                      median_tracks=float(np.median(n_tracks[1:])), median_inlier_frac=float(np.median(inl_frac[1:]))),
        wrench=dict(note="W_man = [F, tau] (world axes, about the ball centre) is the Newton-Euler wrench of the tracked motion: F = m a - m g, "
                         "tau = I alpha + omega x (I omega). It is the TOTAL contact wrench the hand must supply; its distribution over fingers "
                         "and palm is unobservable from video.", smoothing=f"Savitzky-Golay window {a.win}, order 3",
                    max_abs_F_N=float(np.linalg.norm(F, axis=1).max()), max_abs_F_dynamic_N=float(np.linalg.norm(M_BALL * acc, axis=1).max()),
                    max_abs_tau_Nm=float(np.linalg.norm(tau, axis=1).max()), max_abs_tau_z_Nm=float(np.abs(tau[:, 2]).max()),
                    max_omega_rad_s=float(w_norm.max()), max_alpha_rad_s2=float(np.linalg.norm(alpha, axis=1).max())))
    (out / "meta.json").write_text(json.dumps(meta, indent=1))

    # overlay (half resolution)
    import imageio
    wr = imageio.get_writer(str(out / "overlay.mp4"), fps=round(fps), codec="libx264", quality=7, macro_block_size=1)
    for k, fr in enumerate(frames(a.video)):
        cx, cy, r = C[k]
        cv2.circle(fr, (int(cx), int(cy)), int(r), (0, 220, 255) if valid[k] else (0, 0, 255), 3)
        for b in np.where(rim_skin[k])[0]:              # rim-skin proxy (world angle -> image angle is negated)
            cv2.ellipse(fr, (int(cx), int(cy)), (int(1.07 * r),) * 2, 0, -(b + 0.5) * 360 / N_ARC - 2.5, -(b + 0.5) * 360 / N_ARC + 2.5, (0, 140, 255), 6)
        bx = Rs[k][:, 0]                                 # body x axis, projected (image y is down)
        cv2.line(fr, (int(cx), int(cy)), (int(cx + r * bx[0]), int(cy - r * bx[1])), (0, 0, 230), 5)
        cv2.circle(fr, (int(cx), int(cy)), 6, (0, 0, 230), -1)
        for i in range(5):
            if np.isfinite(finger_px[k, i, 0]):
                cv2.circle(fr, tuple(int(x) for x in finger_px[k, i]), 12, (40, 200, 40) if contact[k, i] else (160, 160, 160), -1)
        txt = f"t {t[k]:5.2f} s  angle_z {angle_z[k]:+6.1f} deg  tilt {np.degrees(tilt[k]):4.1f}  MP contacts {n_contacts[k]}"
        cv2.rectangle(fr, (10, 10), (20 + 19 * len(txt), 60), (255, 255, 255), -1)
        cv2.putText(fr, txt, (20, 48), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (20, 20, 20), 2)
        wr.append_data(cv2.cvtColor(cv2.resize(fr, (fr.shape[1] // 2, fr.shape[0] // 2)), cv2.COLOR_BGR2RGB))
    wr.close()

    # diagnostics figure
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(4, 1, figsize=(8, 9), sharex=True)
    series = [([(angle_z, "tracked"), (angle_lc, "loop-closed")], "rotation about world z (deg, unwrapped)"),
              ([(np.degrees(tilt), None)], "tilt of body z from world z (deg)"), ([(np.abs(tau[:, 2]) * 1e3, None)], "|tau_z| Newton-Euler (mN m)"),
              ([(n_contacts, "MediaPipe tips in [0.75r, 1.2r]"), (n_arcs, "skin arcs at the rim")], "contacts")]
    for ax, (ys, title) in zip(axs, series):
        for (y, lab), col in zip(ys, ("#2a6fb0", "#c8643c")):
            ax.plot(t, y, color=col, lw=1.4, label=lab, drawstyle="steps-post" if title == "contacts" else "default")
        if len(ys) > 1:
            ax.legend(frameon=False, fontsize=8)
        ax.set_title(title, loc="left", fontsize=10)
        ax.grid(alpha=0.25, lw=0.6)
        ax.spines[["top", "right"]].set_visible(False)
    axs[-1].set_xlabel("time (s)")
    fig.tight_layout()
    fig.savefig(out / "rotation.png", dpi=130)
    print(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
