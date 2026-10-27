"""Compose student clips into a labelled grid (clips of different length hold their last frame), and a highlight reel
(per teacher: teacher + three best students, 2 x 2, joined with title cards).
  python scripts/gct/grid.py grid --out grid.mp4 --cols 4 --title "..." a.mp4:label b.mp4:label ...
  python scripts/gct/grid.py reel --out reel.mp4      (reads results/gct/summary.json)
"""
import argparse
import json
import sys
from pathlib import Path

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[2]
MEDIA = REPO / "results/gct/media"


def font(sz, bold=False):
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if bold else ""), sz)
    except Exception:
        return ImageFont.load_default()


class Clip:
    """Sequential reader that keeps returning the last frame once the clip has ended (constant memory)."""

    def __init__(self, path, w, h):
        self.r = imageio.get_reader(str(path)); self.n = self.r.count_frames(); self.it = iter(self.r); self.w, self.h = w, h; self.last = None

    def next(self):
        try:
            self.last = np.asarray(Image.fromarray(next(self.it)).resize((self.w, self.h), Image.BILINEAR))
        except StopIteration:
            pass
        return self.last


def grid_frames(cells, cols, cw, ch, title, head=56, lab=26, max_frames=1200):
    clips = [(Clip(p, cw, ch), l) for p, l in cells]
    rows = (len(clips) + cols - 1) // cols
    W, H = cols * cw, head + rows * (ch + lab)
    n = min(max_frames, max(c.n for c, _ in clips))
    for k in range(n):
        im = Image.new("RGB", (W, H), (250, 250, 248)); d = ImageDraw.Draw(im)
        d.rectangle([0, 0, W, head], fill=(29, 28, 25)); d.text((14, 14), title, fill=(255, 255, 255), font=font(22, True))
        for i, (c, l) in enumerate(clips):
            x, y = (i % cols) * cw, head + (i // cols) * (ch + lab)
            im.paste(Image.fromarray(c.next()), (x, y + lab))
            d.rectangle([x, y, x + cw, y + lab], fill=(235, 233, 228) if i else (250, 225, 205))
            d.text((x + 8, y + 4), l, fill=(30, 30, 30), font=font(15, i == 0))
        yield np.asarray(im)


def write(frames, out, fps=20, w=None):
    own = w is None
    w = w or imageio.get_writer(str(out), fps=fps, codec="libx264", quality=7, macro_block_size=1)
    for f in frames:
        w.append_data(f)
    if own:
        w.close()


def card(text, sub, W, H, n=40):
    im = Image.new("RGB", (W, H), (29, 28, 25)); d = ImageDraw.Draw(im)
    d.text((60, H // 2 - 50), text, fill=(255, 255, 255), font=font(40, True)); d.text((60, H // 2 + 10), sub, fill=(210, 210, 210), font=font(24))
    return [np.asarray(im)] * n


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["grid", "reel"]); ap.add_argument("cells", nargs="*")
    ap.add_argument("--out", required=True); ap.add_argument("--cols", type=int, default=4); ap.add_argument("--title", default="")
    ap.add_argument("--cw", type=int, default=476); ap.add_argument("--ch", type=int, default=268)
    a = ap.parse_intermixed_args()
    if a.mode == "grid":
        cells = [c.rsplit(".mp4:", 1) for c in a.cells]; cells = [(p + ".mp4", l) for p, l in cells]
        write(grid_frames(cells, a.cols, a.cw, a.ch, a.title), a.out); print("wrote", a.out); return
    sys.path.insert(0, str(REPO / "src")); sys.path.insert(0, str(REPO / "scripts/gct"))
    from summarize import TNAME, plan_str
    rows = json.loads((REPO / "results/gct/summary.json").read_text())
    wr = imageio.get_writer(str(a.out), fps=20, codec="libx264", quality=7, macro_block_size=1)
    for t in ("cube_tumble", "ball_spin", "cyl_lift", "bowl_tilt"):
        cand = [r for r in rows if r["teacher"] == t and r["arm"] == "VM" and r["seed"] == 0
                and (MEDIA / f"{t}__{r['student']}__{r['name']}_student.mp4").exists()]
        best = {}
        for r in cand:                               # best execution variant per student
            if r["student"] not in best or (r["succ"], r["V"]) > (best[r["student"]]["succ"], best[r["student"]]["V"]):
                best[r["student"]] = r
        R = sorted(best.values(), key=lambda r: (-r["succ"], -r["V"])); pick, kinds = [], set()
        for r in R:                                  # three best, preferring different contact sequences
            k = plan_str(r["kinds"])
            if k not in kinds or len(R) <= 3:
                pick.append(r); kinds.add(k)
            if len(pick) == 3:
                break
        if not pick:
            continue
        cells = [(MEDIA / f"teacher_{t}.mp4", "TEACHER: " + TNAME[t])] + [
            (MEDIA / f"{t}__{r['student']}__{r['name']}_student.mp4", "%s  (%s, held-out %d/%d)" % (r["label"], plan_str(r["kinds"]), r["succ"], r["n"])) for r in pick]
        W, H = 2 * 952, 56 + 2 * (536 + 26)
        write(card(TNAME[t], "teacher top left; three student strategies found by the same planner", W, H), None, w=wr)
        write(grid_frames(cells, 2, 952, 536, "Same object behaviour, different contacts: %s" % TNAME[t]), None, w=wr)
    wr.close(); print("wrote", a.out)


if __name__ == "__main__":
    main()
