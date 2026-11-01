"""Rendered demonstration of a rising push against the step: a flat can is pushed to the step, then one straight push with a rising slope tips it over. Writes a 12-frame contact sheet and a clip for the page. Training object only."""
import json, numpy as np, torch, imageio
from pathlib import Path
from PIL import Image, ImageDraw
from scipy.spatial.transform import Rotation as R
from opportunistic_play.common import R_to_wxyz, geodesic_deg, wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX, aggregate_pairs
from opportunistic_play.envs.cube_scene import make_env
from opportunistic_play.envs.effectors import EffectorGeometry
from opportunistic_play.planning.eval28 import SPLIT, STEP_SPEC, object_spec, settle
from opportunistic_play.planning.mpc28 import make_planner
asset, tool = "010_potted_meat_can", "ycb:013_apple"; S = json.loads(SPLIT.read_text()); CAM = [[0.30, -0.40, 0.30], [-0.09, 0.05, 0.03]]; env = make_env(tool, step=True, render=True, render_size=(640, 480), cam=CAM, step_spec=STEP_SPEC, object_spec=object_spec(S, asset)); u = env.unwrapped; g = EffectorGeometry(tool); obj = u.obj; tr = next(t for t in S["objects"][asset]["trials"] if t["goal"] == "reorient" and t["k"] == 0); rng = np.random.default_rng(0); frames = []
u.set_start(np.array([*tr["origin_xy"], 0.03]), R_to_wxyz(R.from_quat(tr["q_start_xyzw"])), 0.0); env.reset(seed=1000); settle(env, u); m = u.measure(); pl = make_planner("oracle", env, u, g, obj, tool, None, None, {"candidates": 8}, rng=rng, mask=g.fixed_aperture is not None); pl.reset(); R0 = wxyz_to_R(m["q"])


def snap():
    im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); frames.append(np.asarray(im)[..., :3].astype(np.uint8).copy())


def run(c, T=120):
    it = dict(wps=c["wps"], until=c["until"], jaw=c["jaw"], family=c["family"], expected=c["expected"], target_patch=c["target_patch"], meta=c["meta"], ticks=0, k=0, trail=[], actions=np.asarray(c["actions"])); m = u.measure()
    while it["ticks"] < T:
        agg = aggregate_pairs(m); pl._progress(it, m, bool(agg["active"][PAIR_IDX["robot"]])); cc = pl.gen.from_waypoints(m, it["wps"][it["k"]:], it["jaw"], it["family"], it["expected"], it["until"], it["target_patch"], it["meta"])
        if cc is None or pl._done(it, m):
            break
        for a in cc["actions"][:2]:
            a = np.asarray(a, np.float32).copy(); a[6] = 0 if pl.mask_jaw else a[6]; env.step(torch.as_tensor(a)[None]); m = u.measure(); it["ticks"] += 1; snap()
    return m


def push(hz, vz, L, ms):
    m = u.measure(); Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); P = Rc.apply(obj.surface_p) + p; N = Rc.apply(obj.surface_n); ok = np.where(N[:, 1] < -0.5)[0]; com = Rc.apply(obj.hull.center_mass) + p; i = ok[np.argmin(np.abs(P[ok, 0] - com[0]) + 3 * np.abs(P[ok, 2] - hz))]; v = np.array([0, 1.0, vz]); v /= np.linalg.norm(v)
    th = dict(s=obj.surface_p[i].copy(), a=Rc.inv().apply(np.array([0, 1.0, -0.1])), v=Rc.inv().apply(v), L=L, delta=0.006, ms=ms, w=np.array([0, 0, 1.0]), phi=0.0, v2=None, L2=0.0, leg2="none", s2=None, psi=0.0, face=None)
    for _ in range(30):
        th["psi"] = float(rng.uniform(-np.pi, np.pi)); c = pl.gen.instantiate(m, th, source="geo")
        if c is not None:
            return run(c)


step = u.step_geometry(); yf = step["center"][1] - step["half"][1]; V = obj.world_vertices(R0, np.asarray(m["p"], float)); push(0.03, 0.0, float(yf - V[:, 1].max() + 0.005), 0.4); push(0.05, 0.3, 0.14, 0.3)
for _ in range(25):
    env.step(torch.zeros(1, 7)); snap()
m = u.measure(); ang = geodesic_deg(wxyz_to_R(m["q"]), R0); print("turned", round(ang, 1), "frames", len(frames), flush=True); out = Path("artifacts/cross-object-2-8/assets"); (out / "videos").mkdir(parents=True, exist_ok=True); (out / "figures").mkdir(exist_ok=True); imageio.mimwrite(out / "videos" / "rising_demo.mp4", frames[::2], fps=10, codec="libx264", quality=7); Image.fromarray(frames[len(frames) // 2]).save(out / "videos" / "rising_demo.jpg", quality=85)
idx = np.linspace(0, len(frames) - 1, 12).astype(int); M = Image.new("RGB", (4 * 320, 3 * 240))
for j, i in enumerate(idx):
    M.paste(Image.fromarray(frames[i]).resize((320, 240)), ((j % 4) * 320, (j // 4) * 240))
M.save(out / "figures" / "rising_sheet.jpg", quality=86); json.dump(dict(turned=float(ang)), open(out / "rising_demo.json", "w"))
