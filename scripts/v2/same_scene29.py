"""Side-by-side video: the same counted trial under the Phase 2.8 controller (left) and the frozen Phase 2.9 controller (right), from single-trial re-runs with rendering. A clip is used only if both re-runs reproduce the counted outcome and action count; otherwise the next clip of the same rule is taken and the miss is recorded.
  python scripts/v2/same_scene29.py"""
import glob, json, os
from pathlib import Path
import imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from opportunistic_play.reporting.mosaic import project, short
from scipy.spatial import ConvexHull
from opportunistic_play.common import wxyz_to_R
from opportunistic_play.objects import ObjectModel
from opportunistic_play.planning.eval28 import object_spec
SPL = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); GOAL_C = (220, 40, 170)
def goal_outline(im, tr, obj, cam, k):
    """Goal orientation drawn at the object's measured position of this tick; frame k comes after tick k + 1."""
    j = min(k + 1, len(tr["q_hist"]) - 1); Rn = wxyz_to_R(tr["q_hist"][j]); com_b = np.asarray(obj.hull.center_mass, float); com = np.asarray(tr["p_hist"][j], float) + Rn.apply(com_b); Rg = wxyz_to_R(tr["q_goal"]); V = obj.world_vertices(Rg, com - Rg.apply(com_b)); P = np.array([project(v, cam, (im.width, im.height)) for v in V]); h = ConvexHull(P); L = [tuple(P[i]) for i in h.vertices]; ImageDraw.Draw(im).line(L + [L[0]], fill=GOAL_C, width=3)
F1 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 17); F2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15); O = Path("results/oplay29/clips/same"); C = json.load(open("docs/cross_effector_wm_2_9/CLIPS.json")); nxt = json.load(open(O / "rule2_next.json"))
P = json.load(open("docs/cross_effector_wm_2_9/PANELS.json"))["cells"]
def counted(m, k):
    return [x for x in json.load(open(f"results/oplay29/final/B/{m}/{k[0]}/eval.json"))["trials"] if x["k"] == k[1] and x["goal"] == k[2]][0]
items = []; log = []
for i, c in enumerate(C):
    cands = [(str(i), (c["cell"], c["k"], c["goal"]))] + ([(f"1{j}", tuple(k)) for j, k in enumerate(nxt)] if i == 1 else [])
    for tag, k in cands:
        ok = True; R = {}
        for m in ("ours28", "ours29"):
            f = O / f"{tag}_{m}" / "eval.json"
            if not f.exists():
                ok = False; break
            r = json.load(open(f))["trials"][0]; q = counted(m, k); R[m] = r
            if r["success30"] != q["success30"] or r["n_actions"] != q["n_actions"]:
                ok = False; log.append(dict(rule=c["kind"], trial=list(k), method=m, counted=[q["success30"], q["n_actions"]], rerun=[r["success30"], r["n_actions"]]))
        if ok:
            items.append((c["kind"], tag, k, R)); break
W, H = 640, 480; frames_all = []; man = []
LAB = {"one fixture helps": "1 fixture: 2.9 succeeds and touched the fixture, 2.8 fails", "several fixtures help": "2-3 fixtures: 2.9 succeeds and touched a fixture, 2.8 fails", "no fixture, failure": "no fixture: 2.9 fails", "fixtures hurt": "2-3 fixtures, most fixture contact: both fail", "reorient never tips": "reorient goal: 2.9 fails, the object never tips"}      # measured facts only, no causal claim
def bar(im, a, b):
    d = ImageDraw.Draw(im); d.rectangle([0, 0, im.width, 50], fill=(20, 22, 26)); d.text((10, 5), a, font=F1, fill=(240, 240, 236)); d.text((10, 28), b, font=F2, fill=(210, 210, 205))
for kind, tag, k, R in items:
    cell = P[k[0]]; V = {}
    for m in ("ours28", "ours29"):
        v = glob.glob(str(O / f"{tag}_{m}" / "video" / "*.mp4"))[0]; V[m] = [np.asarray(Image.fromarray(f).resize((W, H))) for f in imageio.mimread(v, memtest=False)]
    obj = ObjectModel.from_spec(object_spec(SPL, cell["asset"])); tr0 = [x for x in cell["trials"] if x["k"] == k[1] and x["goal"] == k[2]][0]; x_, y_ = tr0["origin_xy"]; cam = ([x_ + 0.24, y_ - 0.42, 0.34], [x_, y_, 0.03])
    n = max(len(V["ours28"]), len(V["ours29"])); head = f"{LAB[kind]}  |  {short(cell['asset'])}, tool: {short(cell['tool'])}, {cell['n']} fixtures ({cell['scene']['arrangement']}), goal {k[2]}"
    for t in range(n):
        im = Image.new("RGB", (2 * W, H + 50), (20, 22, 26))
        for j, (m, lab) in enumerate((("ours28", "Phase 2.8 controller"), ("ours29", "Phase 2.9 controller (frozen)"))):
            fr = Image.fromarray(V[m][min(t, len(V[m]) - 1)]); r = R[m]; goal_outline(fr, r, obj, cam, min(t, len(V[m]) - 1)); res = f"success at tick {r['t_success30']}" if r["success30"] else f"failed, best error {r['th_best_deg']:.0f} deg"; bar(fr, lab, f"measured: {res}  |  magenta: goal pose"); im.paste(fr, (j * W, 50))
        d = ImageDraw.Draw(im); d.text((10, 14), head, font=F1, fill=(240, 240, 236)); frames_all.append(np.asarray(im))
    frames_all += [frames_all[-1]] * 8 + [np.full_like(frames_all[-1], 255)] * 4; man.append(dict(rule=kind, caption=LAB[kind], cell=k[0], k=k[1], goal=k[2], asset=cell["asset"], tool=cell["tool"], n_fixtures=cell["n"], ours28=dict(success=R["ours28"]["success30"], t=R["ours28"]["t_success30"]), ours29=dict(success=R["ours29"]["success30"], t=R["ours29"]["t_success30"])))
tmp = str(O / "same_scene.tmp.mp4"); imageio.mimwrite(tmp, frames_all, fps=10, codec="libx264", quality=6, macro_block_size=2); os.replace(tmp, O / "same_scene.mp4")
json.dump(dict(clips=man, not_reproduced=log), open(O / "same_scene.json", "w"), indent=1); print(len(man), "clips", len(frames_all), "frames", log)
