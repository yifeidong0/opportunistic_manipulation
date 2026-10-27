"""Teacher overlay for the ball video without MediaPipe fingertips (unreliable on this palm-facing view): fitted ball circle,
tracked orientation (projected body x axis, loop-closed rotation), and contacts from skin pixels touching the rim — runs of
5-degree bins; a run up to 40 deg is a fingertip contact (dot at its centre), a longer run is the palm / hand behind the rim.
Also returns the per-frame fingertip contact directions (world image-plane angles) for the reference.
  python scripts/gct/ball_overlay.py  ->  results/gct/teachers/ball_video/overlay.mp4 (+ contacts.npz)
"""
from pathlib import Path

import cv2
import imageio.v2 as imageio
import numpy as np
from scipy.spatial.transform import Rotation as R

REPO = Path(__file__).resolve().parents[2]
D = REPO / "results/gct/teachers/ball_video"
N_ARC = 72; FINGER_MAX_DEG = 40


def runs(mask):
    """Circular runs of True bins: list of (start, length)."""
    if mask.all():
        return [(0, len(mask))]
    if not mask.any():
        return []
    k0 = int(np.argmin(mask)); m = np.roll(mask, -k0); out = []; i = 0
    while i < len(m):
        if m[i]:
            j = i
            while j < len(m) and m[j]:
                j += 1
            out.append(((i + k0) % len(m), j - i)); i = j
        else:
            i += 1
    return out


def main():
    z = np.load(D / "reference.npz")
    q = z["quat_loopclosed"] if "quat_loopclosed" in z.files else z["quat"]
    Rs = R.from_quat(np.concatenate([q[:, 1:], q[:, :1]], 1))
    rd = imageio.get_reader(str(REPO / "video/inhand-reorient.mp4")); fps = rd.get_meta_data()["fps"]
    w = imageio.get_writer(str(D / "overlay.mp4"), fps=fps, codec="libx264", quality=7, macro_block_size=1)
    finger_angles = []
    for k, fr in enumerate(rd):
        if k >= len(z["t"]):
            break
        im = np.ascontiguousarray(fr); c = z["center_px"][k]; r = float(z["radius_px"][k]); cx, cy = int(c[0]), int(c[1])
        cv2.circle(im, (cx, cy), int(r), (240, 210, 40), 3)
        x = Rs[k].apply([1.0, 0, 0])                                   # body x axis, world (x right, y up, z toward camera)
        cv2.line(im, (cx, cy), (int(cx + 0.9 * r * x[0]), int(cy - 0.9 * r * x[1])), (220, 30, 30), 4)
        angs = []
        for s, L in runs(z["rim_skin"][k]):
            a0 = s * 360.0 / N_ARC; a1 = a0 + L * 360.0 / N_ARC
            finger = L * 360.0 / N_ARC <= FINGER_MAX_DEG
            # bins are world-frame angles (counter-clockwise, y up); image angles are their negatives
            cv2.ellipse(im, (cx, cy), (int(1.07 * r), int(1.07 * r)), 0, -a1, -a0, (255, 140, 30) if finger else (150, 150, 150), 6 if finger else 4)
            if finger:
                am = np.deg2rad(0.5 * (a0 + a1)); angs.append(am)
                cv2.circle(im, (int(cx + 1.07 * r * np.cos(am)), int(cy - 1.07 * r * np.sin(am))), 11, (40, 200, 60), -1)
                cv2.circle(im, (int(cx + 1.07 * r * np.cos(am)), int(cy - 1.07 * r * np.sin(am))), 11, (255, 255, 255), 2)
        finger_angles.append(angs)
        cv2.rectangle(im, (0, 0), (im.shape[1], 54), (255, 255, 255), -1)
        cv2.putText(im, "t %.2f s   rotation %+.0f deg   fingertip contacts %d (green)   grey: palm" % (
            z["t"][k], z["angle_z_deg_loopclosed"][k] if "angle_z_deg_loopclosed" in z.files else z["angle_z_deg"][k], len(angs)),
            (12, 36), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (30, 30, 30), 2, cv2.LINE_AA)
        w.append_data(cv2.resize(im, (im.shape[1] // 2, im.shape[0] // 2), interpolation=cv2.INTER_AREA))
    w.close()
    n = max(len(a) for a in finger_angles); A = np.full((len(finger_angles), max(n, 1)), np.nan)
    for i, a in enumerate(finger_angles):
        A[i, :len(a)] = a
    np.savez(D / "contacts.npz", finger_angle_world=A)
    print("wrote", D / "overlay.mp4", "median fingertip contacts", np.median([len(a) for a in finger_angles]))


if __name__ == "__main__":
    main()
