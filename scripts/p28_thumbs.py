"""Benchmark contact sheets for the page: every object in its first stable pose next to the step, every held tool in the gripper, and start / goal pairs. Rendering only; no trial runs on sealed objects.
  python scripts/p28_thumbs.py"""
import json, numpy as np, torch
from pathlib import Path
from PIL import Image, ImageDraw
from scipy.spatial.transform import Rotation as R
from opportunistic_play.common import R_to_wxyz
from opportunistic_play.envs.cube_scene import make_env
from opportunistic_play.planning.eval28 import SPLIT, STEP_SPEC, object_spec
S = json.loads(SPLIT.read_text()); out = Path("artifacts/cross-object-2-8/assets/figures"); out.mkdir(parents=True, exist_ok=True); CAM = [[0.32, -0.42, 0.38], [-0.08, 0.0, 0.03]]
short = lambda s: s.split(":")[-1].split("_", 1)[1].replace("_", " ")


def shot(env, u, p, q):
    u.set_start(np.array(p), R_to_wxyz(q), 0.0); env.reset(seed=0); env.step(torch.zeros(1, 7)); im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); return Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8))


def sheet(items, cols, name, w=320, h=240, crop=(120, 110, 520, 410)):
    rows = (len(items) + cols - 1) // cols; M = Image.new("RGB", (cols * w, rows * (h + 22)), (247, 248, 247)); D = ImageDraw.Draw(M)
    for i, (lab, im) in enumerate(items):
        x, y = (i % cols) * w, (i // cols) * (h + 22); M.paste((im.crop(crop) if crop else im).resize((w - 4, h)), (x + 2, y)); D.text((x + 6, y + h + 5), lab, fill=(27, 31, 35))
    M.save(out / name, quality=88); print(name, M.size, flush=True)


items = []; pairs = []
for a in S["train"] + S["test"]:
    env = make_env("ycb:013_apple", step=True, render=True, render_size=(640, 480), cam=CAM, step_spec=STEP_SPEC, object_spec=object_spec(S, a)); u = env.unwrapped; tr = next(t for t in S["objects"][a]["trials"] if t["goal"] == "yaw90"); Rs = R.from_quat(tr["q_start_xyzw"]); im = shot(env, u, [*tr["origin_xy"], 0.03], Rs); items.append(((("sealed: " if a in S["test"] else "") + short(a)), im))
    if a in S["train"]:
        t2 = next(t for t in S["objects"][a]["trials"] if t["goal"] == "reorient"); R0 = R.from_quat(t2["q_start_xyzw"]); Rg = R.from_rotvec(t2["rotvec_goal_w"]) * R0; pairs += [(short(a) + " start", shot(env, u, [*t2["origin_xy"], 0.03], R0)), (short(a) + f" goal, tilt {t2['tilt_deg']:.0f} deg", shot(env, u, [*t2["origin_xy"], 0.06], Rg))]
    env.close()
sheet(items, 5, "objects_20.jpg"); sheet(pairs[:24], 6, "reorient_pairs.jpg", 240, 180); items = []; a = S["train"][0]; tr = next(x for x in S["objects"][a]["trials"] if x["goal"] == "yaw90")
env = make_env(S["tools"][0], step=True, step_spec=STEP_SPEC, object_spec=object_spec(S, a)); env.reset(seed=0); tcp = np.asarray(env.unwrapped.measure()["tcp_p"], float); env.close(); CT = [(tcp + np.array([0.30, -0.36, 0.02])).tolist(), (tcp + np.array([0, 0, -0.04])).tolist()]
for t in S["tools"]:
    env = make_env(t, step=True, render=True, render_size=(640, 480), cam=CT, step_spec=STEP_SPEC, object_spec=object_spec(S, a)); u = env.unwrapped; items.append((short(t), shot(env, u, [*tr["origin_xy"], 0.03], R.from_quat(tr["q_start_xyzw"])))); env.close()
sheet(items, 4, "tools_8.jpg", crop=None)
