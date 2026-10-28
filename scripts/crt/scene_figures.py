"""Scene figure per benchmark task: start state with the task fixtures (and, faded, the student fixture variants) and the
goal state, rendered in the teacher scene (hand moved out of view).
  python scripts/crt/scene_figures.py  ->  results/crt/fig/scene_<task>.png
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial.transform import Rotation as R

from bdex.crt.hand import HandSim
from bdex.crt.render import font, projector
from bdex.crt.tasks import TASKS, start_pose
from bdex.gct.motion import R_to_wxyz, wxyz_to_R
from bdex.gct.objects import REPO, load_object

OUT = REPO / "results" / "crt" / "fig"
GOAL_TXT = dict(box_tip="goal: body -x up (tipped 90 deg onto the far face), within 10 cm of the shown spot",
                box_flip="goal: upside down (body -z up), within 22 cm", box_turn_air="goal: as box_tip, within 13 cm of the start",
                ball_stairs="goal: ball resting on the 10 cm landing", tile_slot="goal: upside down and >= 5 of 7 cm inside the other slot",
                plate_flip="goal: upside down, resting on the platform", bar_insert="goal: upright (body x up) inside the 4.4 cm receptacle")


def goal_pose(task, obj, p0, q0):
    from bdex.crt.teacher import climb_path
    R0 = wxyz_to_R(q0); g = TASKS[task]["goal"]
    if task == "ball_stairs":
        P, Q = climb_path(obj, p0, R0, (1, 0, 0), TASKS[task]["fixtures"], 50); return P[-1], Q[-1]
    up = np.asarray(g["up"], float); u = R0.apply(up); ax = np.cross(u, [0, 0, 1.0])
    Rg = (R.from_rotvec(ax / np.linalg.norm(ax) * np.arccos(np.clip(u[2], -1, 1))) if np.linalg.norm(ax) > 1e-6 else R.from_rotvec([np.pi, 0, 0])) * R0
    if task == "bar_insert":
        xy = np.asarray(g["center"]); return np.array([xy[0], xy[1], -(Rg.apply(obj.hull_pts)[:, 2]).min()]), R_to_wxyz(Rg)
    if "center" in g:
        xy = np.asarray(g["center"])
    elif "y_max" in g:
        xy = np.array([0.5 * sum(g["x_range"]), g["y_max"] - 0.02])
    else:
        xy = np.array([p0[0] - 0.08, p0[1]])
    z = -(Rg.apply(obj.hull_pts)[:, 2]).min() + (0.06 if task == "plate_flip" else 0.0)
    return np.array([xy[0], xy[1], z]), R_to_wxyz(Rg)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for task, T in TASKS.items():
        obj = load_object(T["object"]); p0, q0 = start_pose(task, obj); pg, qg = goal_pose(task, obj, p0, q0)
        ims = []
        for title, (p, q) in (("start", (p0, q0)), ("goal", (pg, qg))):
            s = HandSim(T["object"], T["fixtures"], render=True, render_size=(640, 460))
            s.reset([p[0], p[1], p[2]], q, [2.0, 2.0, 2.0], R.identity(), np.zeros(len(s.J)))
            c = 0.5 * (np.asarray(p0) + np.asarray(pg)); eye = c + np.array([-0.30, -0.48, 0.38]); s.look_at(eye, c + [0, 0, 0.02])
            im = Image.fromarray(s.render()); d = ImageDraw.Draw(im)
            d.rectangle([0, 0, im.width, 30], fill=(255, 255, 255)); d.text((8, 6), f"{task}: {title}", fill=(30, 30, 30), font=font(17, True))
            ims.append(im)
        W, H = ims[0].size; g = Image.new("RGB", (2 * W + 8, H + 34), (255, 255, 255))
        g.paste(ims[0], (0, 0)); g.paste(ims[1], (W + 8, 0))
        ImageDraw.Draw(g).text((8, H + 8), T["desc"] + ".  " + GOAL_TXT[task], fill=(50, 50, 50), font=font(15))
        g.save(OUT / f"scene_{task}.png"); print("wrote", OUT / f"scene_{task}.png")


if __name__ == "__main__":
    main()
