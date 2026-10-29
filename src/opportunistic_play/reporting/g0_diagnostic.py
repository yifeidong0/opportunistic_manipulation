"""Gate G0 physical-reachability diagnostic (NOT learning data, NOT an MPC result): hand-written open-loop jaw motions that use the
cube's known pose: (a) an off-centre side push to yaw the cube, (b) a push at the top edge to tip it 90 deg. Reports the realized
cube rotation and renders a clip. Run: python -m opportunistic_play.reporting.g0_diagnostic"""
from __future__ import annotations

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import RESULTS, dump_json, face_up_front, wxyz_to_R
from opportunistic_play.envs.cube_scene import make_env
from opportunistic_play.envs.effectors import EffectorGeometry
from opportunistic_play.envs.robot_controller import delta_action


def run(effector="jaw", render=True):
    out = RESULTS / "g0"; out.mkdir(parents=True, exist_ok=True)
    env = make_env(effector, render=render); u = env.unwrapped; g = EffectorGeometry(effector)
    res = {}
    for name, offset_y, z_push, travel in (("yaw_offcentre_push", 0.022, 0.03, 0.06), ("tip_top_edge_push", 0.0, 0.052, 0.06)):
        env.reset(seed=0); m = u.measure(); R0 = wxyz_to_R(m["q"]); p0 = m["p"].copy(); tcp_R = wxyz_to_R(m["tcp_q"])
        zz = z_push + g.protrusion
        wps = [(np.array([p0[0] - 0.12, p0[1] + offset_y, zz + 0.10]), tcp_R), (np.array([p0[0] - 0.12, p0[1] + offset_y, zz]), tcp_R),
               (np.array([p0[0] - 0.12 + 0.09 + travel, p0[1] + offset_y, zz]), tcp_R)]
        k = 0; frames = []
        for t in range(120):
            m = u.measure(); P, Rt = m["tcp_p"], wxyz_to_R(m["tcp_q"]); gp, gR = wps[min(k, len(wps) - 1)]
            if np.linalg.norm(gp - P) < 0.006 and k < len(wps) - 1:
                k += 1
            a = delta_action(P, Rt, gp, gR, 1.0 if effector == "jaw" else 0.0, gain=0.6)
            env.step(torch.as_tensor(a)[None])
            if render and t % 2 == 0:
                im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); frames.append(np.asarray(im)[..., :3].copy())
        m = u.measure(); R1 = wxyz_to_R(m["q"]); rel = R0.inv() * R1
        res[name] = dict(rotation_deg=float(np.degrees(rel.magnitude())), rotvec_body=rel.as_rotvec().tolist(), displacement_m=float(np.linalg.norm(m["p"][:2] - p0[:2])),
                         faces_after=face_up_front(R1), note="scripted open-loop diagnostic using the known cube pose; not learning data")
        if frames:
            import imageio
            imageio.mimwrite(out / f"g0_{effector}_{name}.mp4", frames, fps=5, codec="libx264", quality=7)
        print(name, res[name])
    dump_json(res, out / f"g0_{effector}_diagnostic.json"); env.close()
    return res


if __name__ == "__main__":
    run()
