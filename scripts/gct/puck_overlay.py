"""Teacher overlay for the puck video: tracked rim (yellow ellipse), the hole (magenta) and the turn angle (red line from the
centre, starting at 12 o'clock). Finger contacts are not drawn: from this view a fingertip at the rim may or may not touch it;
the user's description (three, sometimes four, of four fingers on the rim) is stated in the header instead.
  python scripts/gct/puck_overlay.py  ->  results/gct/teachers/puck_video/overlay.mp4
"""
from pathlib import Path

import cv2
import imageio.v2 as imageio
import numpy as np

REPO = Path(__file__).resolve().parents[2]
D = REPO / "results/gct/teachers/puck_video"


def main():
    z = np.load(D / "tracked.npz")
    rd = imageio.get_reader(str(REPO / "video/inhand-reorient-cylinder.mp4")); fps = rd.get_meta_data()["fps"]
    w = imageio.get_writer(str(D / "overlay.mp4"), fps=fps, codec="libx264", quality=7, macro_block_size=1)
    C, AX, EA, ANG, HA = z["center_px"], z["axes_px"], z["ellipse_angle_deg"], z["angle_z_deg"], z["hole_angle_deg"]
    for k, fr in enumerate(rd):
        if k >= len(C):
            break
        im = np.ascontiguousarray(fr); cx, cy = C[k]; r = AX[k, 0]
        cv2.ellipse(im, ((cx, cy), (2 * AX[k, 0], 2 * AX[k, 1]), EA[k]), (240, 210, 40), 3)
        th = np.deg2rad(90 + ANG[k])
        cv2.line(im, (int(cx), int(cy)), (int(cx + 0.9 * r * np.cos(th)), int(cy - 0.9 * r * np.sin(th))), (220, 30, 30), 5)
        if not np.isnan(HA[k]):
            h = np.deg2rad(HA[k]); cv2.circle(im, (int(cx + 0.79 * r * np.cos(h)), int(cy - 0.79 * r * np.sin(h))), 22, (255, 0, 255), 3)
        cv2.rectangle(im, (0, 0), (im.shape[1], 96), (255, 255, 255), -1)
        cv2.putText(im, "t %.2f s   turn %+.0f deg (tracked: rim ellipse + the hole, magenta)" % (z["t"][k], ANG[k]),
                    (12, 36), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (30, 30, 30), 2, cv2.LINE_AA)
        cv2.putText(im, "contacts: 3, sometimes 4, of four fingers on the rim (user's description; not drawn per frame)",
                    (12, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (30, 30, 30), 2, cv2.LINE_AA)
        w.append_data(cv2.resize(im, (im.shape[1] // 2, im.shape[0] // 2), interpolation=cv2.INTER_AREA))
    w.close(); print("wrote", D / "overlay.mp4")


if __name__ == "__main__":
    main()
