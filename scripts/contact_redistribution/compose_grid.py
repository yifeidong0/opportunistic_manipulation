"""One demonstration, many strategies: compose a teacher replay (left, large) with a grid of student clips (right), from the side-by-side
clips written by demo_video.py (each 1920x1080 with the teacher on the left half and the student on the right half, 240 frames).
  python scripts/contact_redistribution/compose_grid.py --out results/wvm/grid_turn.mp4 --title "..." clip1.mp4:label1 clip2.mp4:label2 ...
The teacher half is taken from the first clip; the student halves are cropped from every clip (same frame count -> phase-aligned grid).
"""
import argparse
from pathlib import Path

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont

VIEW_W, VIEW_H, HEAD_H = 960, 760, 64


def font(sz, bold=False):
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if bold else ""), sz)
    except Exception:
        return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("clips", nargs="+", help="path.mp4:label"); ap.add_argument("--out", required=True)
    ap.add_argument("--title", default="One demonstration, many student strategies"); ap.add_argument("--fps", type=int, default=24); ap.add_argument("--cols", type=int, default=3)
    a = ap.parse_args()
    items = [(c.split(":", 1)[0], c.split(":", 1)[1] if ":" in c else Path(c).stem) for c in a.clips]
    readers = [imageio.get_reader(p) for p, _ in items]; n = min(r.count_frames() for r in readers)
    k = len(items); cols = min(a.cols, k); rows = int(np.ceil(k / cols))
    cell_w = 640; cell_h = int(cell_w * VIEW_H / VIEW_W); grid_w = cols * cell_w; grid_h = rows * cell_h
    left_w = 960; left_h = int(left_w * VIEW_H / VIEW_W)
    W = left_w + grid_w + 48; H = HEAD_H + max(left_h, grid_h) + 48
    frames = []
    for i in range(n):
        fr = [r.get_data(i) for r in readers]
        canvas = Image.new("RGB", (W, H), (247, 246, 242)); dr = ImageDraw.Draw(canvas)
        dr.rectangle([0, 0, W, HEAD_H], fill=(29, 28, 25)); dr.text((20, 16), a.title, fill=(255, 255, 255), font=font(26, True))
        teacher = Image.fromarray(fr[0][HEAD_H:HEAD_H + VIEW_H, :VIEW_W]).resize((left_w, left_h)); canvas.paste(teacher, (16, HEAD_H + 16))
        dr.rectangle([16, HEAD_H + 16, 16 + 420, HEAD_H + 54], fill=(255, 255, 255)); dr.text((26, HEAD_H + 22), "TEACHER  one human demonstration", fill=(235, 105, 50), font=font(22, True))
        for j, ((p, label), f) in enumerate(zip(items, fr)):
            r_, c_ = divmod(j, cols); x = 32 + left_w + c_ * cell_w; y = HEAD_H + 16 + r_ * cell_h
            student = Image.fromarray(f[HEAD_H:HEAD_H + VIEW_H, VIEW_W:]).resize((cell_w - 8, cell_h - 8)); canvas.paste(student, (x, y))
            fnt = font(19, True); tw = dr.textlength(label, font=fnt)
            dr.rectangle([x, y, x + 14 + tw, y + 30], fill=(255, 255, 255)); dr.text((x + 7, y + 5), label, fill=(40, 120, 214), font=fnt)
        frames.append(np.asarray(canvas))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    imageio.mimwrite(a.out, frames, fps=a.fps, codec="libx264", quality=8, macro_block_size=1)
    Image.fromarray(frames[int(0.6 * n)]).save(str(a.out).replace(".mp4", "_poster.jpg"), quality=85); print("wrote", a.out, n, "frames", W, "x", H)


if __name__ == "__main__":
    main()
