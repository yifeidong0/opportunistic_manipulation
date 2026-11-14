import sys, numpy as np, gymnasium as gym, sapien, trimesh
from PIL import Image
import opportunistic_play.envs.cube_scene  # noqa
from opportunistic_play.objdecomp import asset_dir
assets = sys.argv[1].split(","); out = sys.argv[2]; tiles = []
for a in assets:
    env = gym.make("OPlayCube-v0", object_spec=dict(kind="mesh", asset=a, scale=1.1, mass=0.15, mu=0.6, name=f"{a}@chk"), num_envs=1, obs_mode="state",
                   sim_backend="physx_cpu", render_mode="rgb_array", render_backend="sapien_cpu", render_size=(480, 360), cam=([0.30, 0.42, 0.30], [0.12, 0.22, 0.03]))
    env.reset(seed=0); u = env.unwrapped
    hull = trimesh.load(asset_dir(a) / "collision.ply", force="mesh").convex_hull; hull.apply_scale(1.1); zmin = np.asarray(hull.vertices)[:, 2].min()
    u.cube.set_pose(sapien.Pose(p=[0.12, 0.22, -zmin + 0.002]))
    for _ in range(30):
        env.step(np.zeros(env.action_space.shape, np.float32))
    img = env.render(); img = img[0].cpu().numpy() if hasattr(img, "cpu") else np.asarray(img)[0] if np.asarray(img).ndim == 4 else np.asarray(img)
    tiles.append(img.astype(np.uint8)); env.close()
W = 3; rows = [np.concatenate(tiles[i:i + W] + [np.zeros_like(tiles[0])] * (W - len(tiles[i:i + W])), 1) for i in range(0, len(tiles), W)]
Image.fromarray(np.concatenate(rows, 0)).save(out); print("saved", out)
