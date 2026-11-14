import sys, numpy as np, gymnasium as gym, sapien, trimesh
from PIL import Image
from scipy.spatial.transform import Rotation as R
import opportunistic_play.envs.cube_scene  # noqa
from opportunistic_play.objdecomp import asset_dir
a = sys.argv[1]; out = sys.argv[2]; s = 1.1
hull = trimesh.load(asset_dir(a) / "collision.ply", force="mesh").convex_hull; hull.apply_scale(s)
qg = R.from_euler("x", 90, degrees=True); zg = -qg.apply(np.asarray(hull.vertices))[:, 2].min() + 0.0006
env = gym.make("OPlayCube-v0", object_spec=dict(kind="mesh", asset=a, scale=s, mass=0.15, mu=0.6, name=f"{a}@gh"), num_envs=1, obs_mode="state",
               sim_backend="physx_cpu", render_mode="rgb_array", render_backend="sapien_cpu", render_size=(640, 480), cam=([0.32, 0.45, 0.32], [0.14, 0.22, 0.03]),
               ghosts=[dict(q_xyzw=qg.as_quat().tolist(), p=[0.20, 0.17, zg], color=[0.15, 0.9, 0.4, 1.0], emission=[0.1, 0.6, 0.25, 1.0])])
env.reset(seed=0); u = env.unwrapped; zmin = np.asarray(hull.vertices)[:, 2].min()
u.cube.set_pose(sapien.Pose(p=[0.08, 0.26, -zmin + 0.002]))
for _ in range(30):
    env.step(np.zeros(env.action_space.shape, np.float32))
img = env.render(); img = img[0].cpu().numpy() if hasattr(img, "cpu") else np.asarray(img)[0]
Image.fromarray(img.astype(np.uint8)).save(out); print("saved", out)
