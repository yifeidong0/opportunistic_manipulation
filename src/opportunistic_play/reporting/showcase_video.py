"""One composite showcase video: a grid of successful closed-loop trials, one per effector (training effectors first, then the five
unseen ones), each cell = simulator view + goal / current cube panel. Trials are chosen from measured evaluation cells only
(success = goal error <= 30 deg held 3 ticks); flips are preferred, then yaw180, then yaw90. Clips end 1 s after success.
  python -m opportunistic_play.reporting.showcase_video out.mp4 [--res results/oplay24] [--groups g1,g2,...] [--extra eff1,eff2]  (Phase 2.4: --extra adds new effectors as a third group)"""
from __future__ import annotations

import glob, json, sys
from pathlib import Path

import numpy as np

from opportunistic_play.common import REPO, wxyz_to_R
from opportunistic_play.objects import BoxObject
from opportunistic_play.reporting.eval_video import _cube_poly, _obj_poly, object_for_eval

RES = REPO / "results" / "oplay22"
TRAIN = ["013_apple", "040_large_marker", "004_sugar_box", "030_fork", "005_tomato_soup_can", "031_spoon", "061_foam_brick", "017_orange", "044_flat_screwdriver",
         "065-a_cups", "008_pudding_box", "056_tennis_ball", "042_adjustable_wrench", "010_potted_meat_can", "015_peach"]
UNSEEN = ["009_gelatin_box", "057_racquetball", "043_phillips_screwdriver", "007_tuna_fish_can", "037_scissors"]
GROUPS = ["eval30/hyb_g2wide_a600", "eval30/hyb_g2wide_a400", "eval30/hyb_g2wide_a300", "eval_ood/hyb_g2wide_a600", "eval_ood/hyb_g2wide_a400", "eval_ood/hyb_g2wide_a300",
          "eval_show/hyb_g2wide_a400"]
PRI = dict(flip90=0, yaw180=1, yaw90=2)
MIN_T_SUCCESS = 16          # successes within the first 15 ticks are start-state settling (no contact is possible yet): never shown as a success
CELL_W, CELL_H, COLS = 440, 240, 4


def pick(effector, groups=None):
    best = None
    for g in groups or GROUPS:
        ej = RES / g / effector / "eval.json"
        if not ej.exists():
            continue
        e = json.loads(ej.read_text())
        for t in e["trials"]:
            if not t.get("success30") or "video" not in t or not Path(t["video"]).exists():
                continue
            key = (PRI[t["goal_class"]], t["t_success30"])
            if best is None or key < best[0]:
                best = (key, t, g)
    return best


def panel(Rg, Rc, h, w=240, obj=None):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    obj = obj if obj is not None else BoxObject([0.057] * 3)
    fig = plt.figure(figsize=(w / 100, h / 100), dpi=100); fig.patch.set_facecolor("#ffffff")
    for pos, Rm, lab in ((0.52, Rg, "goal"), (0.04, Rc, "current")):
        ax = fig.add_axes([0.0, pos, 1.0, 0.38], projection="3d"); ax.set_axis_off(); ax.set_facecolor("#ffffff")
        _obj_poly(ax, Rm, obj); ax.view_init(elev=28, azim=-55)
        fig.text(0.5, pos + 0.40, lab, color="#444444", ha="center", fontsize=10)
    fig.canvas.draw(); im = np.asarray(fig.canvas.buffer_rgba())[..., :3].copy(); plt.close(fig)
    return im


def clip_frames(t, label, tag, obj=None):
    import imageio, PIL.Image as Image, PIL.ImageDraw as ImageDraw
    frames = imageio.mimread(t["video"], memtest=False); ve = int(t.get("video_every", 2)); q = np.array(t["q_hist"]); Rg = wxyz_to_R(t["q_goal"]).as_matrix()
    T = len(t["th_hist"]) - 1; stop = min(T, int(t["t_success30"]) + 10)
    out = []; step = 2 if ve == 1 else 1                              # unify to 5 fps (one frame per 2 ticks)
    for i in range(0, len(frames), step):
        k = min(T, (i + 1) * ve)
        if k > stop + 2:
            break
        fr = np.asarray(frames[i])[..., :3]; h = fr.shape[0]
        pan = panel(Rg, wxyz_to_R(q[k]).as_matrix(), h, obj=obj)
        cell = np.concatenate([fr, pan], 1)
        im = Image.fromarray(cell).resize((CELL_W, CELL_H)); d = ImageDraw.Draw(im)
        txt = f"{label}{' (new effector)' if tag == 'new' else ((' (' + tag + ')') if isinstance(tag, str) else (' (unseen)' if tag else ''))} · {t['goal_class']}" + (f" · success t={t['t_success30']}" if k >= t["t_success30"] else "")
        d.rectangle([0, 0, CELL_W, 16], fill=(255, 255, 255)); d.text((4, 2), txt, fill=(20, 20, 20))
        out.append(np.asarray(im))
    return out


def pick_dir(ev_dir: Path):
    """Best success (flips first, earliest) of one evaluation cell directory."""
    ej = Path(ev_dir) / "eval.json"
    if not ej.exists():
        return None
    best = None
    for t in json.loads(ej.read_text())["trials"]:
        if not t.get("success30") or "video" not in t or not Path(t["video"]).exists() or (t.get("t_success30") or 0) < MIN_T_SUCCESS:
            continue
        key = (PRI[t["goal_class"]], t["t_success30"])
        if best is None or key < best[0]:
            best = (key, t, str(ev_dir))
    return best


def main(out: Path, groups=None, extra=(), cells_spec=None, cols=None):
    """cells_spec: list of dict(label, dir, tag) -> one grid cell per entry (Phase 2.5–2.7 grids); otherwise the effector lists."""
    import imageio
    global COLS
    if cols:
        COLS = cols
    cells = []
    if cells_spec:
        for c in cells_spec:
            b = pick_dir(Path(c["dir"]))
            if b is None:
                print("no success with video for", c["label"]); cells.append(None); continue
            _, t, g = b; print(c["label"], g, t["goal_class"], "t_success", t["t_success30"])
            cells.append(clip_frames(t, c["label"], c.get("tag", False), obj=object_for_eval(Path(c["dir"]))))
    for e in ([] if cells_spec else TRAIN + UNSEEN + list(extra)):
        b = pick(e, groups)
        if b is None:
            print("no success with video for", e); cells.append(None); continue
        _, t, g = b; print(e, g, t["goal_class"], "t_success", t["t_success30"])
        cells.append(clip_frames(t, e.split("_", 1)[1].replace("_", " ").replace("-a", ""), "new" if e in extra else (e in UNSEEN)))
    if not any(cells):
        print("nothing to render"); return
    n_frames = max(len(c) for c in cells if c) + 5
    rows = int(np.ceil(len(cells) / COLS)); W, H = COLS * CELL_W, rows * CELL_H
    out.parent.mkdir(parents=True, exist_ok=True); wr = imageio.get_writer(out, fps=5, codec="libx264", quality=7)
    blank = np.full((CELL_H, CELL_W, 3), 235, np.uint8)
    for f in range(n_frames):
        canvas = np.zeros((H, W, 3), np.uint8)
        for i, c in enumerate(cells):
            r, col = divmod(i, COLS); img = blank if not c else c[min(f, len(c) - 1)]
            canvas[r * CELL_H:(r + 1) * CELL_H, col * CELL_W:(col + 1) * CELL_W] = img
        wr.append_data(canvas)
    wr.close(); print(out, n_frames, "frames", f"{W}x{H}")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("out", nargs="?", default=str(RES / "showcase" / "showcase_20.mp4")); ap.add_argument("--res", default=None); ap.add_argument("--groups", default=None); ap.add_argument("--extra", default="")
    ap.add_argument("--cells", default=None, help="JSON file: list of {label, dir, tag} grid cells"); ap.add_argument("--cols", type=int, default=None)
    a = ap.parse_args()
    if a.res:
        RES = REPO / a.res
    main(Path(a.out), groups=a.groups.split(",") if a.groups else None, extra=[e for e in a.extra.split(",") if e], cells_spec=json.loads(Path(a.cells).read_text()) if a.cells else None, cols=a.cols)
