"""Paper method-figure stills (user 12-02): five clean renders of REAL logged evaluation rollouts (render-only replay of the per-tick log
root_XXXXX_log.npz written with --log, exactly as scripts/v61/mpcvid61.py render_trial does: robot qpos, object pose, tool pose set from the
log, nothing staged or re-simulated). Only robot + held tool + target object + fixture + a cropped table top are kept (segmentation mask);
everything else (backdrop, tool nest, the rest of the 2 m table) is transparent. Fixtures are rendered at their logged true size.
Ticks were chosen by a fixed rule (README): fixture pivots = tick of a successful trial's hpivot skill with tool-object AND fixture-object
contact impulse > 0 whose rotation since the skill started is closest to 45 deg; table edge = LIFT phase of the edge-flip skill (eflip5).
Rendered at 2x (supersampling), cropped to the content bounding box + margin, downsampled.
  P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=2 \
    ~/miniconda3/envs/opman/bin/python scripts/v62/stills62.py [--only 1,3]
  -> paper/figures/sim_scenes/scene_<k>.png (RGBA, transparent background) and scene_<k>_white.png"""
import argparse, json, os, sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]; os.chdir(ROOT); sys.path.insert(0, "scripts/v61")
OUT = Path("paper/figures/sim_scenes"); CK = "results/phase_6_1/checks/"
W, H, SS = 5200, 3900, 1.5                                                         # render size before crop; SS = supersampling factor of the final image
# (k, root json, tick, view azimuth deg from -y toward +x, elevation deg, distance m, what happens)
SCENES = [
    (1, "E16h1_F62m_s0/ood_object/025g0_X02/repose/W61/root_943047.json", 156, 65, 35, 1.55, "object pivoting on the edge of the 8 mm step (step8)"),
    (2, "E31h1_F62t3_ours_L300_s0/unseen_combination/003g0_T02/repose/W61/root_941083.json", 155, 65, 35, 1.55, "object pivoting against the 15 mm rail (rail15)"),
    (3, "E16h1_F62m_s1/in_domain/030g0_N09/repose/W61/root_940065.json", 396, 65, 35, 1.55, "object pivoting against the 15 mm ledge (ledge15)"),
    (4, "E16h1_F62m_s1/ood_object/005g0_X01/repose/W61/root_943086.json", 268, 65, 35, 1.55, "object pivoting against the 10 mm rail (rail10)"),
    (5, "E16h1_F62m_s1/ood_tool/007g0_T10/reorient/W61/root_942069.json", 1438, 65, 35, 1.55, "object tipped over the table edge (edge flip, lift phase)"),
]


def _lighting(self, options):
    """Figure lighting (replaces ManiSkill's default two lights for these stills only): soft ambient, one shadow-casting key light from the
    upper left-front, one weak fill light."""
    s = self.scene; s.set_ambient_light([0.38, 0.38, 0.38])
    s.add_directional_light([0.35, 0.55, -1.0], [1.3, 1.3, 1.3], shadow=True, shadow_scale=1.5, shadow_map_size=4096)
    s.add_directional_light([-0.6, -0.4, -1.0], [0.55, 0.55, 0.55])


def render(k, rel, tick, az, el, dist):
    import argparse as ap_
    import mpc61 as X
    from mani_skill.utils.structs.pose import Pose
    from opportunistic_play.phase35.env35 import OPlayRigidToolEnv
    M7 = X.M7; P5 = X.P5; P38 = X.P38; OPlayRigidToolEnv._load_lighting = _lighting
    p = Path(CK + rel); r = json.loads(p.read_text()); L = dict(np.load(p.parent / r["log"], allow_pickle=True)); v = r["phase61"]["variant"]
    split = json.loads(P38.P31.split_file().read_text()); M7.M52.GOAL["pivot_shift_m"] = M7.PIVOT57["base_m"]
    ns = type("A", (), dict(assets="docs/cross_effector_wm_6_1/ASSETS_61.json", system=r["system57"]["id"], grasp=r["system57"]["grasp_id"]))(); sysd, grasp = M7.load_system57(ns, split)
    args = ap_.Namespace(asset=sysd["asset"], tool=grasp["tool"], seed=5590, pool=30, k=8, decisions=10, settle=14, scene_limit=900, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = P5.Collector5(args, split, grasp, r["system57"]["id"]); X.apply_variant(C, v); M7.P39._cur["phys"] = C.phys5; sc = r["scene"]
    fx = [dict(name=f"fx{q}", center=f_["center"], half=f_["half"], yaw=f_.get("yaw", 0.0), mu=f_.get("mu", 0.6)) for q, f_ in enumerate(sc["fixtures"])]
    obj_p = np.asarray(L["cube_p"][tick], float); base = np.array([-0.56, 0.0, 0.0])
    tgt = 0.5 * (obj_p + base) + np.array([0.0, 0.0, 0.10]); a, e = np.radians(az), np.radians(el)
    eye = tgt + dist * np.array([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)])
    env = P38.make_rigid_env(C.a.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx, render=True, render_size=(W, H),
                             cam=(eye.tolist(), tgt.tolist()), human_render_camera_configs=dict(shader_pack="default"), enable_shadow=True)
    try:
        u = env.unwrapped; env.reset(seed=int(sc["seed"])); edge_y = float(getattr(u, "table_edge_y", X.EDGE_Y))
        T = lambda x: torch.as_tensor(np.asarray(x, np.float32))[None]
        u.nest_actor.set_pose(Pose.create_from_pq(T([0.5, 0.5, -3.0]), T([1, 0, 0, 0])))   # tool nest (empty after pickup) out of view
        u.agent.robot.set_qpos(T(L["qpos"][tick])); u.cube.set_pose(Pose.create_from_pq(T(L["cube_p"][tick]), T(L["cube_q"][tick]))); u.tool.set_pose(Pose.create_from_pq(T(L["tool_p"][tick]), T(L["tool_q"][tick])))
        fxp = [[round(float(x), 4) for x in np.asarray(f_.pose.p).reshape(-1)] for f_ in u.fixture_actors]
        u.scene.update_render(update_sensors=False, update_human_render_cameras=True)
        cam = u.scene.human_render_cameras["render_camera"]; cam.capture()
        rgb, pos, seg = cam.camera.get_picture(["Color", "Position", "Segmentation"])
        rgb = (rgb[0, ..., :3].clamp(0, 1) * 255).to(torch.uint8).cpu().numpy(); pos = pos[0].cpu().numpy(); seg = seg[0, ..., 1].cpu().numpy().astype(np.int64)
        Mw = cam.camera.get_model_matrix()[0].cpu().numpy(); Pw = pos[..., :3] @ Mw[:3, :3].T + Mw[:3, 3]
        ids = lambda a_: {int(i) for i in np.asarray(a_.per_scene_id).reshape(-1)}
        keep = set().union(*[ids(l) for l in u.agent.robot.get_links()], ids(u.tool), ids(u.cube), *[ids(f_) for f_ in u.fixture_actors])
        xs = [obj_p[0]] + [f_["center"][0] for f_ in sc["fixtures"]]
        tab = np.isin(seg, list(ids(u.table))) & (Pw[..., 0] > -0.70) & (Pw[..., 0] < max(xs) + 0.24) & (Pw[..., 1] > edge_y - 1e-3) & (Pw[..., 1] < 0.22) & (Pw[..., 2] > -0.025)
        alpha = ((np.isin(seg, list(keep)) | tab) * 255).astype(np.uint8)
    finally:
        env.close()
    ys, xs_ = np.where(alpha > 0); m = 60; box = (max(xs_.min() - m, 0), max(ys.min() - m, 0), min(xs_.max() + m, W), min(ys.max() + m, H))
    im = Image.fromarray(np.dstack([rgb, alpha])).crop(box); im = im.resize((round(im.width / SS), round(im.height / SS)), Image.LANCZOS)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, img in ((f"scene_{k}.png", im), (f"scene_{k}_white.png", Image.alpha_composite(Image.new("RGBA", im.size, (255, 255, 255, 255)), im).convert("RGB"))):
        tmp = OUT / (name + ".tmp.png"); img.save(tmp); os.replace(tmp, OUT / name)
    info = dict(k=k, root=CK + rel, tick=tick, sim_time_s=round(tick * 0.1, 1), phase=str(L["phase"][tick]), family=str(L["family"][tick]), decision=int(L["decision"][tick]) + 1, agg_J_tool_table_fixture=[round(float(x), 2) for x in L["agg_J"][tick]],
                fixture_center_rendered=fxp, fixture_center_logged=[f_["center"] for f_ in sc["fixtures"]], object=sysd["asset"], system=r["system57"]["id"], tool=grasp["tool"], grasp=r["system57"]["grasp_id"], fixture=v["fixture"]["kind"], suite=p.parents[3].name, task=p.parents[1].name, success=bool(r.get("success")),
                cam=dict(eye=[round(float(x), 3) for x in eye], target=[round(float(x), 3) for x in tgt], fov_rad=0.85, render=[W, H], crop=list(map(int, box)), out=list(im.size), az_deg=az, el_deg=el, dist_m=dist))
    print(json.dumps(info), flush=True); return info


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--only", default=None); ap.add_argument("--view", default=None, help="az,el,dist override (exploration)"); a = ap.parse_args(); only = {int(x) for x in a.only.split(",")} if a.only else None
    import mpc61 as X
    X.inject_grasps(); meta = OUT / "scenes.json"; M = json.loads(meta.read_text()) if meta.exists() else {}
    for k, rel, tick, az, el, dist, what in SCENES:
        if only and k not in only:
            continue
        if a.view:
            az, el, dist = map(float, a.view.split(","))
        M[str(k)] = dict(render(k, rel, tick, az, el, dist), what=what); OUT.mkdir(parents=True, exist_ok=True); t = meta.with_suffix(".tmp"); t.write_text(json.dumps(M, indent=1)); os.replace(t, meta)
