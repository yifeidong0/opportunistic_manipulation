"""Teacher overlay for the ball video: fitted ball circle, tracked orientation (projected body x axis, loop-closed rotation) and
the finger contacts.
Contacts (default): per-finger annotation configs/gct/ball_contacts_annotated.json (keyframes every 8 frames, by eye; status of
the nearer keyframe, positions interpolated). Filled dot = contact, hollow = uncertain, letter = digit (T thumb, I index, M middle,
R ring, L little). --rim: the earlier heuristic (skin pixels touching the rim, runs <= 40 deg = fingertip), which marked the thumb
as palm and flickered on fingers behind the ball. Also writes the per-frame contact directions (world image-plane angles) for the
reference (contacts.npz; only status "c").
  python scripts/gct/ball_overlay.py [--rim]  ->  results/gct/teachers/ball_video/overlay.mp4 (+ contacts.npz)
"""
from pathlib import Path

import json
import sys

import cv2
import imageio.v2 as imageio
import numpy as np
from scipy.spatial.transform import Rotation as R

REPO = Path(__file__).resolve().parents[2]
D = REPO / "results/gct/teachers/ball_video"
N_ARC = 72; FINGER_MAX_DEG = 40
ANN = REPO / "configs/gct/ball_contacts_annotated.json"


def annotated(k, K, keys):
    """Contacts at frame k from the keyframe annotation: [(digit, clock, status)]."""
    i = int(np.searchsorted(keys, k, side="right")) - 1; i = max(0, min(i, len(keys) - 1))
    ka = keys[i]; kb = keys[min(i + 1, len(keys) - 1)]
    near = K[str(ka)] if (k - ka) <= (kb - k) or kb == ka else K[str(kb)]
    out = []
    for d, (clk, st) in near.items():
        a, b = K[str(ka)].get(d), K[str(kb)].get(d)
        if a is not None and b is not None and kb > ka:
            da = (b[0] - a[0] + 6) % 12 - 6                                   # shortest way around the clock
            clk = (a[0] + da * (k - ka) / (kb - ka)) % 12
        out.append((d, clk, st))
    return out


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


RIM = "--rim" in sys.argv


def main():
    global K, keys
    doc = json.loads(ANN.read_text()); K = doc["keyframes"]; keys = np.array(sorted(int(x) for x in K))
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
        if not RIM:
            for d, clk, st in annotated(k, K, keys):
                th = np.deg2rad(30.0 * clk); p = (int(cx + 1.02 * r * np.sin(th)), int(cy - 1.02 * r * np.cos(th)))
                if st == "c":
                    cv2.circle(im, p, 15, (40, 200, 60), -1); cv2.circle(im, p, 15, (255, 255, 255), 3); angs.append(np.deg2rad(90.0 - 30.0 * clk))
                else:
                    cv2.circle(im, p, 15, (255, 255, 255), 4)
                q = (int(cx + 1.17 * r * np.sin(th)) - 11, int(cy - 1.17 * r * np.cos(th)) + 11)
                cv2.putText(im, d, q, cv2.FONT_HERSHEY_SIMPLEX, 1.0, (20, 20, 20), 6, cv2.LINE_AA)
                cv2.putText(im, d, q, cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2, cv2.LINE_AA)
        for s, L in (runs(z["rim_skin"][k]) if RIM else []):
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
        rot = z["angle_z_deg_loopclosed"][k] if "angle_z_deg_loopclosed" in z.files else z["angle_z_deg"][k]
        if RIM:
            cv2.putText(im, "t %.2f s   rotation %+.0f deg   fingertip contacts %d (green)   grey: palm" % (z["t"][k], rot, len(angs)),
                        (12, 36), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (30, 30, 30), 2, cv2.LINE_AA)
        else:
            cv2.rectangle(im, (0, 54), (im.shape[1], 96), (255, 255, 255), -1)
            cv2.putText(im, "t %.2f s   rotation %+.0f deg   contacts annotated by eye (every 8th frame)" % (z["t"][k], rot),
                        (12, 36), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (30, 30, 30), 2, cv2.LINE_AA)
            cv2.putText(im, "T thumb  I index  M middle  R ring  L little   |   filled green = contact, hollow = uncertain",
                        (12, 82), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (30, 30, 30), 2, cv2.LINE_AA)
        w.append_data(cv2.resize(im, (im.shape[1] // 2, im.shape[0] // 2), interpolation=cv2.INTER_AREA))
    w.close()
    n = max(len(a) for a in finger_angles); A = np.full((len(finger_angles), max(n, 1)), np.nan)
    for i, a in enumerate(finger_angles):
        A[i, :len(a)] = a
    np.savez(D / "contacts.npz", finger_angle_world=A)
    print("wrote", D / "overlay.mp4", "median fingertip contacts", np.median([len(a) for a in finger_angles]))


if __name__ == "__main__":
    main()
