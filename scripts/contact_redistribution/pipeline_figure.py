"""Pipeline schematic with thumbnails: demonstration -> (W, V, M) -> student candidates + LP -> search in physics -> executed strategy.
  python scripts/contact_redistribution/pipeline_figure.py --out results/wvm/fig/pipeline.png
Thumbnails: a teacher frame and a student frame from a side-by-side clip, the atlas figure and the CEM figure of the same case."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

INK, INK2, ACC, C_T, C_S = "#1d1c19", "#5a5852", "#2a5d8f", "#eb6834", "#2a78d6"


def thumb_from_clip(path, frac, half):
    import imageio.v2 as imageio
    r = imageio.get_reader(path); n = r.count_frames(); f = r.get_data(int(frac * n))
    return f[64:64 + 760, :960] if half == "left" else f[64:64 + 760, 960:]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="results/wvm/fig/pipeline.png")
    ap.add_argument("--clip", default="results/wvm/demo_tumble_teacher_s3.mp4"); ap.add_argument("--atlas", default="results/wvm/fig/tumble_jaw_none/atlas.png"); ap.add_argument("--cem", default="results/wvm/fig/tumble_jaw_none/cem.png")
    a = ap.parse_args()
    fig = plt.figure(figsize=(16, 5.2)); gs = fig.add_gridspec(2, 5, height_ratios=[3.2, 1.6], wspace=0.08, hspace=0.05)
    panels = [("1  Demonstration", "dexterous hand, one trajectory\n(DexCanvas: hand + object pose,\ncontacts, forces)", thumb_from_clip(a.clip, 0.45, "left")),
              ("2  Constraints (W, V, M)", "W_required: pivot moment the\ncontacts must produce\nV: allowed motion subspace\nM: pivot sticks, one driver,\n≤ k make/break", None),
              ("3  Student candidates + LP", "contact atlas on the student's\nobject (box grid / mesh patches);\nLP: can this contact + the passive\nsources (table edge, wall, ledge)\nproduce W_required?", np.asarray(Image.open(a.atlas).convert("RGB"))),
              ("4  Search in physics", "CEM over push phases seeded\nfrom the LP-feasible set;\nconstraints as costs;\n32 held-out starts", np.asarray(Image.open(a.cem).convert("RGB"))),
              ("5  Student strategy", "one pad + one passive edge,\na wall reaction, or a grasped\ntool — different contacts,\nsame required effects", thumb_from_clip(a.clip, 0.55, "right"))]
    for i, (title, text, im) in enumerate(panels):
        ax = fig.add_subplot(gs[0, i]); ax.set_axis_off(); ax.set_title(title, fontsize=12, fontweight="bold", color=INK, loc="left")
        if im is not None:
            h, w = im.shape[:2]; s = min(1.0, 1.0); ax.imshow(im); ax.set_xlim(0, w); ax.set_ylim(h, 0)
        else:
            # W/V/M box with a sketch: pivot edge, moment arrow, motion arc
            ax.set_xlim(0, 1); ax.set_ylim(0, 1)
            ax.add_patch(plt.Rectangle((0.3, 0.25), 0.4, 0.4, fill=False, lw=2, color=INK))
            ax.plot([0.3, 0.7], [0.25, 0.25], lw=6, color="#555"); ax.text(0.5, 0.17, "pivot edge (M: sticks)", ha="center", fontsize=9, color=INK2)
            ax.annotate("", xy=(0.52, 0.66), xytext=(0.52, 0.95), arrowprops=dict(arrowstyle="-|>", lw=2.5, color=C_S)); ax.text(0.55, 0.83, "W_required\nτ_pivot ≥ m g d", fontsize=9, color=C_S)
            arc = np.linspace(0.1, 1.3, 30); ax.plot(0.7 + 0.25 * np.cos(arc), 0.25 + 0.25 * np.sin(arc), color=C_T, lw=2); ax.text(0.78, 0.6, "V: axis, angle,\ndrift bound", fontsize=9, color=C_T)
        tx = fig.add_subplot(gs[1, i]); tx.set_axis_off(); tx.text(0.0, 0.95, text, fontsize=10, va="top", color=INK2, linespacing=1.4)
    for i in range(4):
        fig.text(0.205 + i * 0.1955, 0.62, "→", fontsize=26, color=ACC, ha="center", va="center")
    fig.suptitle("Borrowed dexterity: from one dexterous demonstration to a simple gripper's contact strategy", fontsize=13, x=0.01, ha="left", color=INK)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True); fig.savefig(a.out, dpi=120, bbox_inches="tight"); print("wrote", a.out)


if __name__ == "__main__":
    main()
