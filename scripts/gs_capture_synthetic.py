"""Render a benchmark scene from many known viewpoints (RGB + depth + intrinsics/extrinsics) for a Gaussian-splatting
toolchain test. Runs in the `opman` env.

  python scripts/gs_capture_synthetic.py --task slot_extract_align --seed 2 --n 96 --out results/gs/slot_s2
Writes frames/NNN.png, depth/NNN.npy and cameras.json (OpenCV convention: x right, y down, z forward; world->camera).
"""
import argparse, json, sys
from pathlib import Path

import imageio
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bdex.envs.base import make_env  # noqa: E402
from bdex.envs.tasks import TASKS  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--task", default="slot_extract_align"); ap.add_argument("--seed", type=int, default=2)
ap.add_argument("--n", type=int, default=96); ap.add_argument("--out", default="results/gs/slot_s2")
a = ap.parse_args()
spec = TASKS[a.task][0](a.seed)
ctr = np.array(spec.cameras[0][2], float)
rng = np.random.default_rng(0)
cams = []
for i in range(a.n):                           # hemisphere shell around the task area (a walk-around capture)
    az = 2 * np.pi * i / a.n + rng.uniform(-0.05, 0.05)
    el = np.radians(rng.uniform(25, 65))
    r = rng.uniform(0.45, 0.65)
    eye = ctr + r * np.array([np.cos(az) * np.cos(el), np.sin(az) * np.cos(el), np.sin(el)])
    cams.append((f"v{i:03d}", tuple(eye), tuple(ctr)))
spec.cameras = cams
spec.params["cam_size"] = (400, 300)
spec.params["cam_fov"] = 1.0
env = make_env(spec)
env.reset(seed=a.seed)
u = env.unwrapped
for _ in range(5):
    env.step(np.concatenate([u.agent.robot.get_qpos()[0, :7].numpy(), [0.0]]))
out = Path(a.out)
(out / "frames").mkdir(parents=True, exist_ok=True)
(out / "depth").mkdir(exist_ok=True)
meta = []
u.scene.update_render()
for name, cam in u._human_render_cameras.items():
    cam.capture()
    obs = cam.get_obs(rgb=True, depth=True, segmentation=False, position=False)
    rgb = obs["rgb"][0].numpy().astype(np.uint8)
    dep = obs["depth"][0, ..., 0].numpy().astype(np.float32) / 1000.0     # mm -> m
    K = cam.camera.get_intrinsic_matrix()[0].numpy()
    E = cam.camera.get_extrinsic_matrix()[0].numpy()                      # 3x4 world -> camera (OpenCV)
    imageio.imwrite(out / "frames" / f"{name}.png", rgb)
    np.save(out / "depth" / f"{name}.npy", dep)
    meta.append(dict(name=name, K=K.tolist(), w2c=E.tolist(), w=rgb.shape[1], h=rgb.shape[0]))
(out / "cameras.json").write_text(json.dumps(meta))
print("wrote", len(meta), "views to", out)
