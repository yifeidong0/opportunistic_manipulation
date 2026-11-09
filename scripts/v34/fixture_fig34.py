"""Phase 3.4 fixture-option figure: one dev task scene rendered with each fixture option (none, wall on the +x side, wall on the -y side) as placed by
the catalog rule (gap 1 cm from the start footprint, widened to clear the goal footprint). -> results/phase_3_4/figures/fixture_options.png"""
import json, sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.transform import Rotation as R
sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v33"); sys.path.insert(0, "scripts/v34")
import video33 as V3
from opportunistic_play.envs.physical_tool import make_phys_env
from opportunistic_play.planning.eval28 import object_spec

D4 = Path("docs/cross_effector_wm_3_4"); T = {t["id"]: t for t in json.load(open(D4 / "MANIFEST_34.json"))["tasks"]}; FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def main():
    tid = sys.argv[1] if len(sys.argv) > 1 else "v34d_02_face"; t = T[tid]; W, H = 640, 480; ims = []; cam = V3.v.cam_of(dict(t, tool="ycb:048_hammer"))
    for opt, lab in (("none", "no fixture"), ("wall_px", "wall, +x side (far from robot)"), ("wall_my", "wall, -y side")):
        fo = t["fixture_options"][opt]; fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(fo["boxes"] or [])] or None
        env = make_phys_env("ycb:048_hammer", tool_collision="coacd", render=True, render_size=(W, H), cam=cam, object_spec=object_spec(V3.v.TB, t["asset"]), fixtures=fx); u = env.unwrapped
        try:
            from mani_skill.utils.structs.pose import Pose
            q0 = R.from_quat(t["q_start_xyzw"]); u.set_start(np.array([*t["origin_xy"], 0.03]), np.r_[q0.as_quat()[3], q0.as_quat()[:3]], 0.0); env.reset(seed=1); u.park_nest()
            u.tool.set_pose(Pose.create_from_pq(torch.tensor([[0.9, 0.9, 0.05]], dtype=torch.float32), torch.tensor([[1.0, 0.0, 0.0, 0.0]], dtype=torch.float32)))   # figure only: the tool is not part of this view
            for _ in range(20):
                env.step(torch.zeros(1, 7))
            im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); im = Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8))
        finally:
            env.close()
        d = ImageDraw.Draw(im); f = ImageFont.truetype(FONT, 20); d.rectangle([0, 0, W, 34], fill=(20, 20, 24)); d.text((10, 6), lab + ("" if fo["ok"] else " (inadmissible)"), font=f, fill=(255, 255, 255)); ims.append(im)
    can = Image.new("RGB", (3 * W, H), (255, 255, 255))
    for i, im in enumerate(ims):
        can.paste(im, (i * W, 0))
    out = Path("results/phase_3_4/figures/fixture_options.png"); out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_suffix(".tmp.png"); can.save(tmp); tmp.replace(out); print("wrote", out)


if __name__ == "__main__":
    main()
