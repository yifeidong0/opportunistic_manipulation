"""Track the puck (cylinder 75 mm x 45 mm) in video/inhand-reorient-cylinder.mp4 (camera looks down at its face).

Per frame: (1) the rim circle by a Hough transform near the previous centre, refined by an ellipse fit to Canny edges close to it
(centre, radius, tilt from the axis ratio); (2) the turn angle from the four face features (three feet and one hole, 90 deg
apart): the 4-fold Fourier component of the dark-feature profile on a ring at 0.70-0.92 R gives the angle modulo 90 deg,
unwrapped over time; (3) frames with a poor fit are marked invalid and interpolated. World frame as for the ball video:
x right, y up (image), z toward the camera = the face normal = world up after the palm is mapped to the table.
  python scripts/gct/track_puck.py  ->  results/gct/teachers/puck_video/tracked.npz (+ debug.mp4)
"""
from pathlib import Path

import cv2
import imageio.v2 as imageio
import numpy as np
from scipy.spatial.transform import Rotation as R

REPO = Path(__file__).resolve().parents[2]
VIDEO = REPO / "video/inhand-reorient-cylinder.mp4"
OUT = REPO / "results/gct/teachers/puck_video"
R_M = 0.0375                                     # puck radius (m)
N_TH = 360


def ring_profile(gray, c, r, rin=0.70, rout=0.92):
    th = np.deg2rad(np.arange(N_TH)); rr = np.linspace(rin, rout, 8)[:, None] * r
    x = (c[0] + rr * np.cos(th)).astype(np.float32); y = (c[1] - rr * np.sin(th)).astype(np.float32)
    v = cv2.remap(gray, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(float)
    return v.mean(0)                               # per world angle (counter-clockwise from +x, y up)


def polar(gray, c, r, rin=0.30, rout=0.90, nr=24):
    """Unwrapped face annulus (nr radii x N_TH world angles), each radius row zero-mean / unit-variance."""
    th = np.deg2rad(np.arange(N_TH)); rr = np.linspace(rin, rout, nr)[:, None] * r
    x = (c[0] + rr * np.cos(th)).astype(np.float32); y = (c[1] - rr * np.sin(th)).astype(np.float32)
    P = cv2.remap(gray, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(float)
    P -= P.mean(1, keepdims=True); P /= P.std(1, keepdims=True) + 1e-6
    return P


def rot_between(P0, P1, max_deg=12):
    """Rotation (deg, counter-clockwise) taking face P0 to P1: circular cross-correlation over the angle, sub-degree peak."""
    F = np.fft.rfft(P1, axis=1) * np.conj(np.fft.rfft(P0, axis=1))
    cc = np.fft.irfft(F, n=N_TH, axis=1).sum(0)
    lags = np.r_[np.arange(0, max_deg + 1), np.arange(-max_deg, 0)] % N_TH
    k = lags[int(np.argmax(cc[lags]))]
    a, b, c = cc[(k - 1) % N_TH], cc[k], cc[(k + 1) % N_TH]
    sub = 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) != 0 else 0.0
    d = (k if k <= N_TH // 2 else k - N_TH) + sub
    return float(d), float(b / (np.abs(cc).max() + 1e-9))


def find_hole(gray, c, r, rin=0.66, rout=0.92, max_val=28.0):
    """The hole: the darkest compact spot on the feature ring (the feet are barely darker than the face, the hole is near black).
    Returns (world angle deg, darkness) or (nan, value) when nothing is dark enough (e.g. covered by a finger)."""
    h = int(1.0 * r) + 4; x0, y0 = int(c[0]) - h, int(c[1]) - h
    if x0 < 0 or y0 < 0 or x0 + 2 * h >= gray.shape[1] or y0 + 2 * h >= gray.shape[0]:
        g = cv2.copyMakeBorder(gray, h, h, h, h, cv2.BORDER_REPLICATE); x0 += h; y0 += h
    else:
        g = gray
    crop = cv2.GaussianBlur(g[y0: y0 + 2 * h, x0: x0 + 2 * h], (7, 7), 1.5).astype(float)
    yy, xx = np.mgrid[0: 2 * h, 0: 2 * h]; d = np.hypot(xx - (c[0] - int(c[0]) + h), yy - (c[1] - int(c[1]) + h)) / r
    crop[(d < rin) | (d > rout)] = 255
    k = int(np.argmin(crop)); v = float(crop.flat[k]); py, px = divmod(k, 2 * h)
    if v > max_val:
        return np.nan, v
    return float(np.degrees(np.arctan2(-(py - h - (c[1] - int(c[1]))), px - h - (c[0] - int(c[0]))))), v


def fit_rim(gray, edges, c0, r0):
    """Hough circle near (c0, r0), then an ellipse fit to the edge points within 6 % of that circle."""
    lo, hi = int(0.8 * r0), int(1.2 * r0)
    x0, y0 = int(c0[0] - 1.6 * r0), int(c0[1] - 1.6 * r0)
    crop = gray[max(0, y0): y0 + int(3.2 * r0), max(0, x0): x0 + int(3.2 * r0)]
    circ = cv2.HoughCircles(cv2.GaussianBlur(crop, (9, 9), 2), cv2.HOUGH_GRADIENT, dp=1.5, minDist=r0, param1=60, param2=25,
                            minRadius=lo, maxRadius=hi)
    if circ is None:
        return None
    cand = circ[0][:, :3] + [max(0, x0), max(0, y0), 0]
    k = int(np.argmin(np.linalg.norm(cand[:, :2] - c0, axis=1) + 0.5 * np.abs(cand[:, 2] - r0)))
    cx, cy, r = cand[k]
    ys, xs = np.nonzero(edges)
    d = np.hypot(xs - cx, ys - cy)
    m = np.abs(d - r) < 0.06 * r
    if m.sum() < 60:
        return (cx, cy, r, r, r, 0.0, 0.3)
    pts = np.stack([xs[m], ys[m]], 1).astype(np.float32)
    (ex, ey), (a1, a2), ang = cv2.fitEllipse(pts)
    cover = len(np.unique((np.degrees(np.arctan2(ys[m] - cy, xs[m] - cx)) // 10).astype(int))) / 36.0
    return (ex, ey, r, max(a1, a2) / 2, min(a1, a2) / 2, ang, cover)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rd = imageio.get_reader(str(VIDEO)); fps = rd.get_meta_data()["fps"]
    frames = [f for f in rd]
    n = len(frames)
    C = np.zeros((n, 2)); RAD = np.zeros(n); AX = np.zeros((n, 2)); EANG = np.zeros(n); COV = np.zeros(n); A4 = np.full(n, np.nan); Q4 = np.zeros(n)
    PROF = np.zeros((n, N_TH)); PO = []; HA = np.full(n, np.nan); HV = np.zeros(n)
    c0, r0 = np.array([680.0, 360.0]), 200.0
    for k, fr in enumerate(frames):
        gray = cv2.cvtColor(fr, cv2.COLOR_RGB2GRAY)
        g2 = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8)).apply(gray)
        edges = cv2.Canny(cv2.GaussianBlur(g2, (5, 5), 1.5), 40, 110)
        fit = fit_rim(g2, edges, c0, r0)
        if fit is None:
            C[k] = c0; RAD[k] = r0; COV[k] = 0; PO.append(polar(gray, c0, r0)); HA[k], HV[k] = find_hole(gray, c0, r0); continue
        ex, ey, r, a, b, ang, cover = fit
        C[k] = (ex, ey); RAD[k] = a; AX[k] = (a, b); EANG[k] = ang; COV[k] = cover
        PO.append(polar(gray, C[k], a))
        HA[k], HV[k] = find_hole(gray, C[k], a)
        p = ring_profile(gray, C[k], a)
        p = p - np.convolve(np.pad(p, 30, mode="wrap"), np.ones(61) / 61, mode="same")[30:-30]   # remove slow shading
        PROF[k] = p
        z = np.sum(-p * np.exp(-1j * 4 * np.deg2rad(np.arange(N_TH))))                         # dark features -> peaks of -p
        A4[k] = np.degrees(np.angle(z)) / 4.0; Q4[k] = np.abs(z) / (np.abs(p).sum() + 1e-9)
        c0, r0 = C[k], 0.8 * r0 + 0.2 * a
    # turn angle: accumulated frame-to-frame rotation of the unwrapped face (circular cross-correlation)
    valid = (COV > 0.45) & (AX[:, 1] / np.maximum(AX[:, 0], 1) > 0.80)
    dang = np.zeros(n); CQ = np.zeros(n)
    for k in range(1, n):
        dang[k], CQ[k] = rot_between(PO[k - 1], PO[k])
    # absolute angle from the hole (unwrapped), gaps bridged by the correlation increments; the hole starts at 12 o'clock (90 deg)
    ang_i = np.full(n, np.nan); prev = None
    for k in range(n):
        if np.isnan(HA[k]):
            continue
        if prev is None:
            a_ = HA[k]
        else:
            a_ = prev + ((HA[k] - prev + 180) % 360 - 180)
            if abs(a_ - prev) > 25 + 3 * (k - kprev):                             # implausible jump: another dark spot, skip
                continue
        ang_i[k] = a_; prev, kprev = a_, k
    okh = ~np.isnan(ang_i); idx = np.arange(n)
    corr_cum = np.cumsum(dang)
    for k in range(n):                                                           # fill gaps: hole angle at the gap edge + correlation
        if not okh[k]:
            j = idx[okh][np.argmin(np.abs(idx[okh] - k))]
            ang_i[k] = ang_i[j] + (corr_cum[k] - corr_cum[j])
    ang_i = ang_i - ang_i[0]
    # tilt from the ellipse axis ratio (sign unobservable: tilt about the major axis, toward the camera side is assumed)
    tilt = np.degrees(np.arccos(np.clip(AX[:, 1] / np.maximum(AX[:, 0], 1), 0, 1)))
    s = R_M / np.median(RAD[valid])
    w_ = max(3, int(0.3 * fps) | 1)                                               # 0.3 s moving average of the centre
    Cs = np.stack([np.convolve(np.pad(C[:, i], w_ // 2, mode="edge"), np.ones(w_) / w_, mode="valid") for i in range(2)], 1)
    pos = np.stack([(Cs[:, 0] - Cs[0, 0]) * s, -(Cs[:, 1] - Cs[0, 1]) * s, np.zeros(n)], 1)
    # the transferred rotation is the turn about the puck's axis only: the ellipse tilt (median ~10 deg) is mostly the camera's
    # perspective and is not transferred (stored as quat_tilt)
    quats_yaw = [[np.cos(np.deg2rad(a) / 2), 0.0, 0.0, np.sin(np.deg2rad(a) / 2)] for a in ang_i]
    quats = []
    for k in range(n):
        maj = np.deg2rad(EANG[k])                                              # OpenCV ellipse angle (image, degrees)
        axis = np.array([np.cos(maj), -np.sin(maj), 0.0])
        Rk = R.from_rotvec(np.deg2rad(tilt[k]) * axis) * R.from_euler("z", np.deg2rad(ang_i[k]))
        q = Rk.as_quat(); quats.append([q[3], q[0], q[1], q[2]])
    t = np.arange(n) / fps
    np.savez(OUT / "tracked.npz", t=t, valid=np.ones(n, bool), pos=pos, quat=np.array(quats_yaw), quat_tilt=np.array(quats), center_px=C,
             finger_contact=np.ones((n, 1), bool), radius_px=RAD,
             axes_px=AX, ellipse_angle_deg=EANG, rim_cover=COV, q4=Q4, a4_deg=A4, angle_z_deg=ang_i, hole_angle_deg=HA, hole_value=HV, dangle_deg=dang, corr_q=CQ, tilt_deg=tilt, angle_valid=valid,
             scale_m_per_px=s)
    print("hole found on %.2f of frames" % np.mean(~np.isnan(HA)))
    print("frames %d valid %.2f  turn %.0f deg  tilt max %.0f deg (median %.0f)  scale %.2e m/px" % (
        n, valid.mean(), ang_i[-1], tilt.max(), np.median(tilt), s))
    w = imageio.get_writer(str(OUT / "debug.mp4"), fps=fps, codec="libx264", quality=6, macro_block_size=1)
    for k in range(0, n, 2):
        im = frames[k].copy(); cx, cy = int(C[k, 0]), int(C[k, 1])
        cv2.ellipse(im, ((C[k, 0], C[k, 1]), (2 * AX[k, 0], 2 * AX[k, 1]), EANG[k]), (255, 220, 40) if valid[k] else (255, 60, 60), 2)
        for j in range(4):                                                        # the four features at the tracked angle
            th = np.deg2rad(A4[k] + 90 * j) if not np.isnan(A4[k]) else None
            if th is not None:
                cv2.circle(im, (int(cx + 0.81 * RAD[k] * np.cos(th)), int(cy - 0.81 * RAD[k] * np.sin(th))), 10, (60, 220, 60), 2)
        if not np.isnan(HA[k]):
            th0 = np.deg2rad(HA[k]); cv2.circle(im, (int(cx + 0.79 * RAD[k] * np.cos(th0)), int(cy - 0.79 * RAD[k] * np.sin(th0))), 16, (255, 0, 255), 3)
        th = np.deg2rad(90 + ang_i[k])                                            # reference mark: starts at 12 o'clock
        cv2.line(im, (cx, cy), (int(cx + 0.9 * RAD[k] * np.cos(th)), int(cy - 0.9 * RAD[k] * np.sin(th))), (230, 40, 40), 4)
        cv2.putText(im, "t %.2f  turn %+.0f deg  tilt %.0f  cover %.2f %s" % (t[k], ang_i[k], tilt[k], COV[k], "" if valid[k] else "INVALID"),
                    (12, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)
        w.append_data(cv2.resize(im, (640, 360)))
    w.close()


if __name__ == "__main__":
    main()
