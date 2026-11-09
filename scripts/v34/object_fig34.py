"""Phase 3.4 object thumbnails (figure only): each catalog object at the start pose of its first dev task, video camera, tool moved out of view.
-> results/phase_3_4/figures/objects/<asset>.png"""
import json, sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from scipy.spatial.transform import Rotation as R
sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v33")
import video33 as V3
from mani_skill.utils.structs.pose import Pose
from opportunistic_play.envs.physical_tool import make_phys_env
from opportunistic_play.planning.eval28 import object_spec

D4 = Path("docs/cross_effector_wm_3_4"); M = json.load(open(D4 / "MANIFEST_34.json")); X = json.load(open(D4 / "XFER_34.json"))["tasks"] if (D4 / "XFER_34.json").exists() else []
OUT = Path("results/phase_3_4/figures/objects"); OUT.mkdir(parents=True, exist_ok=True)


def main():
    seen = {}
    for t in M["tasks"] + X:
        seen.setdefault(t["asset"], t)
    for asset, t in seen.items():
        f = OUT / f"{asset}.png"
        if f.exists():
            continue
        cam = V3.v.cam_of(dict(t, tool="ycb:048_hammer")); env = make_phys_env("ycb:048_hammer", tool_collision="coacd", render=True, render_size=(480, 360), cam=cam, object_spec=object_spec(V3.v.TB, asset), fixtures=None); u = env.unwrapped
        try:
            q0 = R.from_quat(t["q_start_xyzw"]); u.set_start(np.array([*t["origin_xy"], 0.03]), np.r_[q0.as_quat()[3], q0.as_quat()[:3]], 0.0); env.reset(seed=1); u.park_nest()
            u.tool.set_pose(Pose.create_from_pq(torch.tensor([[0.9, 0.9, 0.05]], dtype=torch.float32), torch.tensor([[1.0, 0.0, 0.0, 0.0]], dtype=torch.float32)))
            for _ in range(15):
                env.step(torch.zeros(1, 7))
            im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); im = Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8))
            tmp = f.with_suffix(".tmp.png"); im.save(tmp); tmp.replace(f); print("wrote", f)
        finally:
            env.close()


if __name__ == "__main__":
    main()
