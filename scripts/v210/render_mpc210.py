"""The planner at work, from one trial run with eval210 --record (exact kinematic replay, as render210.py): left, the scene with every proposal of the
current decision drawn as its tool path (colour by cost rank, best dark green, worst light grey), the chosen one thick blue, the world model's predicted
end pose of the chosen proposal as a blue outline and, for orientation goals, the goal orientation outlined in magenta at the measured position; right, the
measured masked goal error over time (black) with the world model's predicted error curves of the current decision (chosen thick blue).
  python scripts/v210/render_mpc210.py --rec results/oplay210/clips/mpc/<ctrl>/<id>.json --manifest dev --out x.mp4 --title "..." """
import argparse, json, os
from pathlib import Path

import imageio
import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import wxyz_to_R
from opportunistic_play.reporting.mosaic import FONT, project, short

import sys
sys.path.insert(0, str(Path(__file__).parent))
from render210 import cam_for, disc  # noqa: E402


def rank_col(r, n):
    a = np.array([30, 120, 60]); b = np.array([215, 215, 210]); f = r / max(n - 1, 1); return tuple(int(v) for v in a + (b - a) * f)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--rec", required=True); ap.add_argument("--manifest", required=True); ap.add_argument("--out", required=True); ap.add_argument("--title", default=""); ap.add_argument("--size", type=int, nargs=2, default=[960, 720])
    a = ap.parse_args(); r = json.loads(Path(a.rec).read_text()); M = json.loads(Path(f"docs/cross_effector_wm_2_10/MANIFEST_{a.manifest}.json").read_text()); t = next(x for c in M["cells"].values() for x in c["trials"] if x["id"] == r["id"])
    from opportunistic_play.envs.cube_scene import make_env
    from opportunistic_play.planning.eval28 import object_spec
    from mani_skill.utils.structs.pose import Pose
    split = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); boxes = t.get("boxes") or None; fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(boxes)] if boxes else None; cam = cam_for(t); W, H = a.size
    env = make_env(t["tool"], step=fx is not None, render=True, render_size=(W, H), cam=cam, object_spec=object_spec(split, t["asset"]), fixtures=fx, markers=([dict(xy=r["p_goal"], color=[0.86, 0.16, 0.67, 1.0])] if r["p_goal"] else None)); u = env.unwrapped; q0 = R.from_quat(t["q_start_xyzw"]); u.set_start(np.array([*t["origin_xy"], 0.03]), np.r_[q0.as_quat()[3], q0.as_quat()[:3]], 0.0); env.reset(seed=1)
    obj = u.obj; com_b = np.asarray(obj.hull.center_mass, float); L = r["log"]; n = len(L["q"]); e = np.array(L["eR"]) * (r["q_goal"] is not None) + 600 * np.array(L["ep"]) * (r["p_goal"] is not None)
    HZ = max(300, int(np.ceil(n / 100.0)) * 100)                                # time axis: the 300-tick budget, or longer for longer runs
    dec = [x for x in r.get("trace", []) if "viz" in x]; f1 = ImageFont.truetype(FONT, 20); f2 = ImageFont.truetype(FONT, 15); PW = 560
    def outline(dr, Rm, com, col, w=3):
        p = np.asarray(com) - Rm.apply(com_b); P = np.array([project(v, cam, (W, H)) for v in obj.world_vertices(Rm, p)]); h = ConvexHull(P); Lh = [tuple(P[i]) for i in h.vertices]; dr.line(Lh + [Lh[0]], fill=col, width=w)
    tmp = str(Path(a.out).with_suffix(".tmp.mp4")); wr = imageio.get_writer(tmp, fps=10, codec="libx264", pixelformat="yuv420p", quality=8, macro_block_size=2); cur = None; curves = []
    for k in range(n):
        new = [x for x in dec if x["tick"] <= k and (cur is None or x["tick"] > cur["tick"])]
        if new:
            cur = new[-1]
            if "th_pred" in cur["viz"]:
                curves.append((cur["tick"], cur["viz"]["th_pred"][cur["k"]]))
        u.agent.robot.set_qpos(torch.as_tensor(np.asarray(L["qpos"][k], np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(L["p"][k], np.float32))[None], torch.as_tensor(np.asarray(L["q"][k], np.float32))[None]))
        im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); fr = Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8)); dr = ImageDraw.Draw(fr)
        if r["q_goal"]:
            outline(dr, wxyz_to_R(r["q_goal"]), L["com"][k], (220, 40, 170), 2)
        if cur is not None:
            v = cur["viz"]; Jv = np.asarray(v["J"]); order = np.argsort(np.argsort(Jv)); nc = len(Jv)
            for i in np.argsort(-order):
                P = [project(p, cam, (W, H)) for p in v["paths"][i][v["n_nav"][i]:]]
                if len(P) > 1:
                    dr.line([tuple(p) for p in P], fill=(30, 90, 200) if i == cur["k"] else rank_col(order[i], nc), width=5 if i == cur["k"] else 2)
            if "end_R" in v:
                outline(dr, R.from_matrix(np.asarray(v["end_R"][cur["k"]])), v["end_com"][cur["k"]], (30, 90, 200), 3)
        pl = Image.new("RGB", (PW, H), (250, 250, 247)); d2 = ImageDraw.Draw(pl); x0, y0, x1, y1 = 52, 40, PW - 16, H - 60; X = lambda tt: x0 + (x1 - x0) * tt / HZ; Y = lambda ee: y1 - (y1 - y0) * min(ee, 180) / 180.0
        d2.rectangle([x0, y0, x1, y1], outline=(200, 200, 195)); [d2.text((8, Y(vv) - 8), f"{vv}", font=f2, fill=(90, 90, 90)) for vv in (0, 30, 90, 180)]; d2.line([(x0, Y(30)), (x1, Y(30))], fill=(120, 190, 120), width=1); d2.text((x0 + 4, Y(30) - 18), "tolerance (30 deg or 5 cm)", font=f2, fill=(80, 150, 80)); d2.text((x0, 10), "goal error (deg; 6 deg per cm of position)", font=f2, fill=(40, 40, 40)); d2.text((x0, y1 + 10), f"control ticks (0-{HZ})", font=f2, fill=(90, 90, 90))
        for (tt, cv) in curves[:-1]:
            d2.line([(X(tt + i), Y(vv)) for i, vv in enumerate(cv)], fill=(160, 190, 220), width=2)
        if cur is not None and "th_pred" in cur["viz"]:
            Jv = np.asarray(cur["viz"]["J"]); order = np.argsort(np.argsort(Jv)); nc = len(Jv)
            for i in np.argsort(-order):
                cv = cur["viz"]["th_pred"][i]; d2.line([(X(cur["tick"] + j), Y(vv)) for j, vv in enumerate(cv)], fill=(30, 90, 200) if i == cur["k"] else rank_col(order[i], nc), width=4 if i == cur["k"] else 1)
        d2.line([(X(i), Y(vv)) for i, vv in enumerate(e[:k + 1])], fill=(20, 20, 20), width=3)
        can = Image.new("RGB", (W + PW, H + 56), (18, 20, 24)); can.paste(fr, (0, 56)); can.paste(pl, (W, 56)); dc = ImageDraw.Draw(can)
        dc.text((12, 6), a.title, font=f1, fill=(245, 245, 245)); dc.text((12, 32), f"{short(r['asset'])} · held {short(r['tool'])} · {r['family']} · fixtures {r['n_fix']} · tick {k} · {'SUCCESS' if r['success'] else 'FAILURE'} (measured) · paths: proposals by predicted cost, blue = chosen, magenta = goal", font=f2, fill=(200, 200, 200))
        wr.append_data(np.asarray(can))
    wr.close(); env.close(); os.replace(tmp, a.out); print(a.out, n)


if __name__ == "__main__":
    main()
