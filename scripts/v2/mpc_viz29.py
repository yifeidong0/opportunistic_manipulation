"""The planner at work, from one recorded trial: left, the rendered simulation with every proposal of the current decision drawn as its tool path (colour by the planner's cost rank, best dark green, worst light grey), the chosen one thick blue, and the world model's predicted end pose of the chosen proposal as a blue outline; right, the measured goal error over time (black) with, at the current decision, the world model's predicted goal error of every proposal and the chosen one in blue, earlier choices faded.
Inputs: eval.json and candidate_traces.json of a re-run with --record 1 --video-every 1. Nothing is re-simulated.
  python scripts/v2/mpc_viz29.py results/oplay29/clips/mpcviz/r0 <panel A|B> <cell or -> <title> out.mp4"""
import json, sys
from pathlib import Path
import imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation as R
from opportunistic_play.common import wxyz_to_R
from opportunistic_play.envs.cube_scene import DEFAULT_CAM
from opportunistic_play.objects import ObjectModel
from opportunistic_play.planning.eval28 import object_spec
from opportunistic_play.reporting.mosaic import project, short
d = Path(sys.argv[1]); panel = sys.argv[2]; cell = sys.argv[3]; title = sys.argv[4]; out = sys.argv[5]
E = json.load(open(d / "eval.json")); t = E["trials"][0]; TR = json.load(open(d / "candidate_traces.json"))[0]["decisions"]; S = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json"))
cam = DEFAULT_CAM
if panel == "B":
    x, y = t["origin_xy"] if "origin_xy" in t else json.load(open("docs/cross_effector_wm_2_9/PANELS.json"))["cells"][cell]["trials"][0]["origin_xy"]; cam = ([x + 0.24, y - 0.42, 0.34], [x, y, 0.03])
obj = ObjectModel.from_spec(object_spec(S, t["asset"])); com_b = np.asarray(obj.hull.center_mass, float); frames = imageio.mimread(t["video"], memtest=False); W, H = frames[0].shape[1], frames[0].shape[0]; PW = 640
F1 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16); F2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13); th = np.asarray(t["th_hist"]); T = len(frames)
def rank_col(r, n):
    a = np.array([30, 120, 60]); b = np.array([215, 215, 210]); f = r / max(n - 1, 1); return tuple(int(v) for v in a + (b - a) * f)
GOAL_C = (220, 40, 170)
def goal_outline(dr, k):
    """Goal pose: the goal orientation drawn at the object's measured position of this tick (the goal fixes orientation only)."""
    j = min(k + 1, len(t["q_hist"]) - 1); Rn = wxyz_to_R(t["q_hist"][j]); com = np.asarray(t["p_hist"][j], float) + Rn.apply(com_b); outline(dr, wxyz_to_R(t["q_goal"]), com, GOAL_C, 3)
def outline(dr, Rm, com, col, w=3):
    p = np.asarray(com) - Rm.apply(com_b); V = obj.world_vertices(Rm, p); P = np.array([project(v, cam, (W, H)) for v in V]); h = ConvexHull(P); L = [tuple(P[i]) for i in h.vertices]; dr.line(L + [L[0]], fill=col, width=w)
dec = [x for x in TR if "viz" in x]; out_frames = []; chosen_curves = []
from opportunistic_play.reporting.mosaic import Thumb
TW, TS = 230, 196; TH = Thumb(obj.hull, TS); GOAL_IM = TH.draw(wxyz_to_R(t["q_goal"]).as_matrix())        # same flat-shaded views as the overview mosaic: facets coloured by body axis
def plot(k, cur):
    im = Image.new("RGB", (PW, H), (250, 250, 247)); dr = ImageDraw.Draw(im); x0, y0, x1, y1 = 52, 30, PW - 16, H - 46; X = lambda tt: x0 + (x1 - x0) * tt / 300.0; Y = lambda e: y1 - (y1 - y0) * min(e, 180) / 180.0
    dr.rectangle([x0, y0, x1, y1], outline=(200, 200, 195)); [dr.text((8, Y(v) - 7), f"{v}", font=F2, fill=(90, 90, 90)) for v in (0, 30, 90, 180)]; dr.line([(x0, Y(30)), (x1, Y(30))], fill=(120, 190, 120), width=1); dr.text((x0 + 4, Y(30) - 16), "success band, 30 deg", font=F2, fill=(80, 150, 80)); dr.text((x0, y1 + 8), "control ticks (0 to 300)", font=F2, fill=(90, 90, 90)); dr.text((x0, 8), "goal error, deg: measured (black) and predicted by the world model", font=F2, fill=(60, 60, 60))
    for (tt, cv) in chosen_curves[:-1] if cur is not None else chosen_curves:
        dr.line([(X(tt + i), Y(v)) for i, v in enumerate(cv)], fill=(160, 190, 220), width=2)
    if cur is not None and "th_pred" in cur["viz"]:
        Jv = np.asarray(cur["viz"]["J"]); order = np.argsort(np.argsort(Jv)); n = len(Jv)
        for i in np.argsort(-order):
            cv = cur["viz"]["th_pred"][i]; dr.line([(X(cur["tick"] + j), Y(v)) for j, v in enumerate(cv)], fill=rank_col(order[i], n) if i != cur["k"] else (30, 90, 200), width=1 if i != cur["k"] else 4)
    dr.line([(X(i), Y(v)) for i, v in enumerate(th[:k + 1])], fill=(20, 20, 20), width=3); dr.ellipse([X(k) - 4, Y(th[k]) - 4, X(k) + 4, Y(th[k]) + 4], fill=(20, 20, 20))
    for x in dec:
        if x["tick"] < k:
            dr.line([(X(x["tick"]), y1), (X(x["tick"]), y1 - 8)], fill=(30, 90, 200), width=2)
    return im
cur = None; nd = 0
shown = set()
for k in range(T):
    j = min(k + 1, len(th) - 1)                                            # frame k shows the state after control tick k + 1; plot, thumbnails and text use the same tick
    new = [x for x in dec if x["tick"] < j and id(x) not in shown]          # a decision made after d ticks drives tick d + 1 onward
    for x in new:
        shown.add(id(x))
    if new:
        cur = new[-1]; nd += 1
        if "th_pred" in cur["viz"]:
            chosen_curves.append((cur["tick"], cur["viz"]["th_pred"][cur["k"]]))
    fr = Image.fromarray(np.asarray(frames[k])[..., :3]); dr = ImageDraw.Draw(fr)
    if cur is not None:
        Jv = np.asarray(cur["viz"]["J"]); order = np.argsort(np.argsort(Jv)); n = len(Jv)
        for i in np.argsort(-order):
            P = cur["viz"]["paths"][i][cur["viz"]["n_nav"][i]:]
            if len(P) >= 2 and i != cur["k"]:
                dr.line([tuple(project(p, cam, (W, H))) for p in P], fill=rank_col(order[i], n), width=2)
        P = cur["viz"]["paths"][cur["k"]][cur["viz"]["n_nav"][cur["k"]]:]
        if len(P) >= 2:
            dr.line([tuple(project(p, cam, (W, H))) for p in P], fill=(30, 90, 200), width=5)
        if "end_R" in cur["viz"]:
            outline(dr, R.from_matrix(np.asarray(cur["viz"]["end_R"][cur["k"]])), cur["viz"]["end_com"][cur["k"]], (30, 90, 200), 3)
    im = Image.new("RGB", (W + PW + TW, H + 58), (20, 22, 26)); im.paste(fr, (0, 58)); im.paste(plot(j, cur), (W, 58)); dd = ImageDraw.Draw(im)
    cx = W + PW + (TW - TS) // 2; dd.text((cx, 64), "goal", font=F1, fill=(225, 225, 225)); im.paste(GOAL_IM, (cx, 86)); y2 = 86 + TS + 10; dd.text((cx, y2), "current", font=F1, fill=(225, 225, 225)); im.paste(TH.draw(wxyz_to_R(t["q_hist"][j]).as_matrix()), (cx, y2 + 22))
    e = th[j]; dd.text((cx, y2 + 30 + TS), f"error {e:.0f} deg", font=F1, fill=(120, 210, 120) if e <= 30 else (240, 240, 236))
    src = cur["viz"]["source"][cur["k"]] if cur is not None else "-"; nn = len(cur["viz"]["J"]) if cur is not None else 0
    dd.text((10, 6), title, font=F1, fill=(240, 240, 236)); dd.text((10, 32), f"decision {nd}: {nn} proposals (green best ... grey worst by planner cost), chosen in blue: {src}  |  blue outline: predicted end pose  |  tick {j}  |  goal error {th[j]:.0f} deg", font=F2, fill=(210, 210, 205))
    out_frames.append(np.asarray(im))
res = f"measured: {'success at tick ' + str(t['t_success30']) if t['success30'] else 'failure, best error ' + format(t['th_best_deg'], '.0f') + ' deg'}"
for _ in range(15):
    im = Image.fromarray(out_frames[-1]); ImageDraw.Draw(im).text((W + 10, H + 30), res, font=F1, fill=(30, 90, 200)); out_frames.append(np.asarray(im))
tmp = out + ".tmp.mp4"; imageio.mimwrite(tmp, out_frames, fps=10, codec="libx264", quality=7, macro_block_size=2); import os; os.replace(tmp, out); print(len(out_frames), "frames", len(dec), "decisions", res)
