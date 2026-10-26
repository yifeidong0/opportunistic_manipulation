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


def load(path, x, y, w, h, out_w, out_h, n=None):
    """decode one clip with ffmpeg (crop + scale in ffmpeg, one process at a time): (frames, out_h, out_w, 3) uint8"""
    import subprocess
    vf = "crop=%d:%d:%d:%d,scale=%d:%d" % (w, h, x, y, out_w, out_h)
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, out_h, out_w, 3)
    return a if n is None else a[:n]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("clips", nargs="+", help="path.mp4:label"); ap.add_argument("--out", required=True)
    ap.add_argument("--title", default="One demonstration, many student strategies"); ap.add_argument("--fps", type=int, default=24); ap.add_argument("--cols", type=int, default=3)
    a = ap.parse_args()
    items = [(c.split(".mp4:", 1)[0] + ".mp4", c.split(".mp4:", 1)[1]) if ".mp4:" in c else (c, Path(c).stem) for c in a.clips]
    k = len(items); cols = min(a.cols, k); rows = int(np.ceil(k / cols))
    cell_w = 640; cell_h = int(cell_w * VIEW_H / VIEW_W); grid_w = cols * cell_w; grid_h = rows * cell_h
    left_w = 960; left_h = int(left_w * VIEW_H / VIEW_W)
    W = left_w + grid_w + 48; H = HEAD_H + max(left_h, grid_h) + 48
    teacher_v = load(items[0][0], 0, HEAD_H, VIEW_W, VIEW_H, left_w, left_h)
    students = [load(p, VIEW_W, HEAD_H, VIEW_W, VIEW_H, cell_w - 8, cell_h - 8) for p, _ in items]
    n = min([len(teacher_v)] + [len(v) for v in students])
    frames = []
    for i in range(n):
        canvas = Image.new("RGB", (W, H), (247, 246, 242)); dr = ImageDraw.Draw(canvas)
        dr.rectangle([0, 0, W, HEAD_H], fill=(29, 28, 25)); dr.text((20, 16), a.title, fill=(255, 255, 255), font=font(26, True))
        teacher = Image.fromarray(teacher_v[i]); canvas.paste(teacher, (16, HEAD_H + 16))
        tl = "TEACHER  one human demonstration"; tw_ = dr.textlength(tl, font=font(22, True))
        dr.rectangle([16, HEAD_H + 16, 36 + tw_, HEAD_H + 54], fill=(255, 255, 255)); dr.text((26, HEAD_H + 22), tl, fill=(235, 105, 50), font=font(22, True))
        for j, ((p, label), sv) in enumerate(zip(items, students)):
            r_, c_ = divmod(j, cols); x = 32 + left_w + c_ * cell_w; y = HEAD_H + 16 + r_ * cell_h
            student = Image.fromarray(sv[i]); canvas.paste(student, (x, y))
            fnt = font(19, True); tw = dr.textlength(label, font=fnt)
            dr.rectangle([x, y, x + 14 + tw, y + 30], fill=(255, 255, 255)); dr.text((x + 7, y + 5), label, fill=(40, 120, 214), font=fnt)
        frames.append(np.asarray(canvas))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    imageio.mimwrite(a.out, frames, fps=a.fps, codec="libx264", quality=8, macro_block_size=1)
    Image.fromarray(frames[int(0.6 * n)]).save(str(a.out).replace(".mp4", "_poster.jpg"), quality=85); print("wrote", a.out, n, "frames", W, "x", H)


if __name__ == "__main__":
    main()
