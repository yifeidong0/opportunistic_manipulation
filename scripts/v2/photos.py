"""Rendered photographs for the page: every target object of benchmark v2 with its own texture in a resting pose beside the step, and every held tool in the gripper. Rendering only, no trial runs.  OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V2.json python scripts/v2/photos.py"""
import json
from pathlib import Path
import numpy as np, torch
from PIL import Image
from scipy.spatial.transform import Rotation as R
from opportunistic_play.common import R_to_wxyz
from opportunistic_play.envs.cube_scene import make_env
from opportunistic_play.objects import ObjectModel
from opportunistic_play.planning.eval28 import STEP_SPEC, object_spec
S = json.load(open("docs/cross_object_2_8b/SPLIT_V2.json")); B = json.load(open("docs/cross_object_2_8b/SPLIT_V2B.json")); S["objects"] = {**B["objects"], **S["objects"]}; A = Path("artifacts/cross-object-2-8/assets"); (A / "objects").mkdir(parents=True, exist_ok=True); (A / "tools").mkdir(parents=True, exist_ok=True); rows = []


def shot(env):
    env.step(torch.zeros(1, 7)); im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); return Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8))


for g, L in (("train", S["train"]), ("test", S["test"]), ("development", S["dev_exposed"]), ("reserve", B["test"])):
    for j, a in enumerate(L):
        o = S["objects"][a]; tr = next(t for t in o["trials"] if t["goal"] == "yaw90"); Rs = R.from_quat(tr["q_start_xyzw"]); x, y = tr["origin_xy"]; f = f"objects/{g}_{j:02d}.jpg"; row = dict(src=f"assets/{f}", name=a, group=g, source=o["source"], extents=[round(1000 * v) for v in o["extents"]], mass=round(1000 * o["mass"]), kind=B["test_kind"].get(a) if g == "reserve" else S.get("test_kind", {}).get(a)); rows.append(row)
        if (A / f).exists() and Image.open(A / f).size[0] == 640: continue
        V = ObjectModel.from_spec(object_spec(S, a)).world_vertices(Rs, [x, y, 0.0]); V[:, 2] -= V[:, 2].min(); lo, hi = V.min(0), V.max(0); c = (lo + hi) / 2; d = 0.07 + 0.85 * np.linalg.norm(hi - lo); eye = c + d * np.array([0.55, -0.72, 0.62])
        env = make_env("ycb:013_apple", step=True, render=True, render_size=(640, 480), cam=[eye.tolist(), c.tolist()], step_spec=STEP_SPEC, object_spec=object_spec(S, a)); u = env.unwrapped; u.set_start(np.array([x, y, 0.03]), R_to_wxyz(Rs), 0.0); env.reset(seed=0); [env.step(torch.zeros(1, 7)) for _ in range(8)]; im = shot(env); im.save(A / f, quality=88); env.close(); print(a, flush=True)
a = S["train"][0]; tr = next(x for x in S["objects"][a]["trials"] if x["goal"] == "yaw90"); env = make_env(S["tools"][0], step=True, step_spec=STEP_SPEC, object_spec=object_spec(S, a)); env.reset(seed=0); tcp = np.asarray(env.unwrapped.measure()["tcp_p"], float); env.close(); CT = [(tcp + np.array([0.17, -0.21, 0.08])).tolist(), (tcp + np.array([0, 0, 0.06])).tolist()]; T = []
for i, t in enumerate(S["tools"]):
    env = make_env(t, step=True, render=True, render_size=(640, 480), cam=CT, step_spec=STEP_SPEC, object_spec=object_spec(S, a)); u = env.unwrapped; u.set_start(np.array([*tr["origin_xy"], 0.03]), R_to_wxyz(R.from_quat(tr["q_start_xyzw"])), 0.0); env.reset(seed=0); im = shot(env); f = f"tools/tool_{i}.jpg"; im.save(A / f, quality=88); T.append(dict(src=f"assets/{f}", name=t.split(":")[1])); env.close(); print(t, flush=True)
N = json.load(open("docs/cross_object_2_8b/MESH_PARTS.json"))
for r in rows:
    r["pieces"] = N[r["name"]]["n_big"]
Path("artifacts/cross-object-2-8/data/photos.json").write_text(json.dumps(dict(objects=rows, tools=T))); print("done", len(rows), len(T), flush=True)
