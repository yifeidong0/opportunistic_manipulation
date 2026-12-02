"""Paper method-figure stills (user 12-02): five clean renders of REAL logged evaluation rollouts (render-only replay of the per-tick log
root_XXXXX_log.npz written with --log, exactly as scripts/v61/mpcvid61.py render_trial does: robot qpos, object pose, tool pose set from the
log, nothing staged or re-simulated). Only robot + held tool + target object + fixture + a cropped table top are kept (segmentation mask);
everything else (backdrop, tool nest, the rest of the 2 m table) is transparent. Fixtures are rendered at their logged true size.
Ticks were chosen by a fixed rule (README): fixture pivots = tick of a successful trial's hpivot skill with tool-object AND fixture-object
contact impulse > 0 whose rotation since the skill started is closest to 45 deg; table edge = LIFT phase of the edge-flip skill (eflip5).
Rendered at 2x (supersampling), cropped to the content bounding box + margin, downsampled.
  P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=2 \
    ~/miniconda3/envs/opman/bin/python scripts/v62/stills62.py [--only 1,3]          # method-figure scenes 1-5
    ... same env ... scripts/v62/stills62.py --set flips [--only 6,17]            # face-flip close-ups 06-25 (FLIPS)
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


AZ_CANDIDATES = (0, 25, 50, 75, 100)                                            # close-up views: azimuths tried (deg from -y toward +x), robot base stays left / behind
GRIP = {"xarm_gripper_base_link", "link_tcp", "left_outer_knuckle", "left_finger", "left_inner_knuckle", "right_outer_knuckle", "right_finger", "right_inner_knuckle"}
EDGE_AZ = (0, 20, 40, 60)                                                       # table-edge flips: views from the -y side so the edge faces the camera and the arm is seen above the table
FLIPS = [                                                                       # (k, root json, tick, azimuth: None = automatic over AZ_CANDIDATES, tuple = automatic over these, what happens)
    (6, "SEL64_SEL_F62m_s0/s64box@step8/003g2_N09/reorient/W61/root_980039.json", 74, None, "face flip over the 8 mm step (step8)"),
    (7, "E31h1_F62t3_ours_L100_s1/unseen_combination/016g0_T06/reorient/W61/root_941012.json", 284, None, "face flip against the 15 mm ledge (ledge15)"),
    (8, "E16h1_F62m_s1/ood_object/030g0_X06/reorient/W61/root_943057.json", 629, None, "face flip against the 15 mm rail (rail15)"),
    (9, "E16h1_O62_s0/ood_tool/072-cg0_T10/reorient/W61/root_942024.json", 135, None, "face flip against the 10 mm rail (rail10)"),
    (10, "E31h1_F62t3_ours_L100_s2/in_domain/043g3_N07/repose/W61/root_940044.json", 259, None, "face flip against the 15 mm rail (rail15)"),
    (11, "SEL64_SEL_F62m_s0/s64box@step8/006g0_T02/reorient/W61/root_980027.json", 178, None, "face flip over the 8 mm step (step8)"),
    (12, "E16h1_F62m_s0/ood_object/013g0_X08/repose/W61/root_943008.json", 33, None, "face flip against the 15 mm ledge (ledge15)"),
    (13, "E31h1_F62t3_ours_L100_s0/ood_tool/021g0_T07/repose/W61/root_942080.json", 443, None, "face flip over the 8 mm step (step8)"),
    (14, "E16h1_O62_s0/in_domain/016g4_N05/reorient/W61/root_940042.json", 443, None, "face flip against the 10 mm rail (rail10)"),
    (15, "SEL62_EXEC_F62m_s0/tool_cross@rail15/005g1_N08/reorient/W61/root_975024.json", 31, None, "face flip against the 15 mm rail (rail15)"),
    (16, "E31h1_F62t3_ours_L100_s0/ood_tool/055g0_T01/repose/W61/root_942083.json", 843, EDGE_AZ, "face flip over the table edge"),
    (17, "E31h1_F62t3_ours_L100_s1/in_domain/026g4_T10/reorient/W61/root_940018.json", 269, EDGE_AZ, "face flip over the table edge"),
    (18, "E31h1_F62t3_ours_L100_s1/in_domain/073-bg1_T09/repose/W61/root_940017.json", 1102, 40, "face flip over the table edge"),
    (19, "E16h1_F62m_s2/ood_tool/044g0_T06/repose/W61/root_942002.json", 867, EDGE_AZ, "face flip over the table edge"),
    (20, "E31h1_F62t3_ours_L300_s0/ood_object/006g0_X04/reposition/W61/root_943013.json", 276, EDGE_AZ, "face flip over the table edge"),
    (21, "E31h1_F62t3_cov_L100_s0/ood_object/043g0_X03/repose/W61/root_943020.json", 1154, EDGE_AZ, "face flip over the table edge"),
    (22, "E31h1_F62t3_ours_L300_s0/ood_object/011g0_X05/reorient/W61/root_943021.json", 526, EDGE_AZ, "face flip over the table edge"),
    (23, "E31h1_F62t3_ours_L100_s1/ood_tool/072-cg0_T05/reorient/W61/root_942087.json", 59, EDGE_AZ, "face flip over the table edge"),
    (24, "SEL62_EXEC_F62m_s0/joint_percat@none/037g0_T04/repose/W61/root_978041.json", 637, EDGE_AZ, "face flip over the table edge (no fixture in the scene)"),
    (25, "SEL64_SEL_F62m_s0/s64box@step8/005g2_N09/reorient/W61/root_980039.json", 882, EDGE_AZ, "face flip over the table edge"),
]


def _lighting(self, options):
    """Figure lighting (replaces ManiSkill's default two lights for these stills only): soft ambient, one shadow-casting key light from the
    upper left-front, one weak fill light."""
    s = self.scene; s.set_ambient_light([0.38, 0.38, 0.38])
    s.add_directional_light([0.35, 0.55, -1.0], [1.3, 1.3, 1.3], shadow=True, shadow_scale=1.5, shadow_map_size=4096)
    s.add_directional_light([-0.6, -0.4, -1.0], [0.55, 0.55, 0.55])


def render(k, rel, tick, az, el, dist, style="wide"):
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
    if style == "wide":
        tgt = 0.5 * (obj_p + base) + np.array([0.0, 0.0, 0.10])
    else:                                                                        # close-up: centred on the tool-object contact region
        tgt = 0.65 * obj_p + 0.35 * np.asarray(L["tool_p"][tick], float); tgt[2] = max(float(tgt[2]), 0.02)
    eye_of = lambda az_: tgt + dist * np.array([np.sin(np.radians(az_)) * np.cos(np.radians(el)), -np.cos(np.radians(az_)) * np.cos(np.radians(el)), np.sin(np.radians(el))])
    azs = list(AZ_CANDIDATES) if az is None else (list(az) if isinstance(az, (tuple, list)) else [az]); eye = eye_of(azs[0])
    env = P38.make_rigid_env(C.a.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx, render=True, render_size=(W, H),
                             cam=(eye.tolist(), tgt.tolist()), human_render_camera_configs=dict(shader_pack="default"), enable_shadow=True)
    try:
        u = env.unwrapped; env.reset(seed=int(sc["seed"])); edge_y = float(getattr(u, "table_edge_y", X.EDGE_Y))
        T = lambda x: torch.as_tensor(np.asarray(x, np.float32))[None]
        u.nest_actor.set_pose(Pose.create_from_pq(T([0.5, 0.5, -3.0]), T([1, 0, 0, 0])))   # tool nest (empty after pickup) out of view
        u.agent.robot.set_qpos(T(L["qpos"][tick])); u.cube.set_pose(Pose.create_from_pq(T(L["cube_p"][tick]), T(L["cube_q"][tick]))); u.tool.set_pose(Pose.create_from_pq(T(L["tool_p"][tick]), T(L["tool_q"][tick])))
        fxp = [[round(float(x), 4) for x in np.asarray(f_.pose.p).reshape(-1)] for f_ in u.fixture_actors]
        cam = u.scene.human_render_cameras["render_camera"]; ids = lambda a_: {int(i) for i in np.asarray(a_.per_scene_id).reshape(-1)}
        from mani_skill.utils import sapien_utils
        def shoot(az_):
            cam.camera.set_local_pose(sapien_utils.look_at(eye=eye_of(az_).tolist(), target=tgt.tolist()).sp)
            u.scene.update_render(update_sensors=False, update_human_render_cameras=True); cam.capture()
        vis = {}
        if len(azs) > 1:                                                         # automatic view: the candidate azimuth that shows the most object pixels (least occlusion by gripper / tool)
            for az_ in azs:
                shoot(az_); sg = cam.camera.get_picture(["Segmentation"])[0][0, ..., 1].cpu().numpy(); vis[az_] = int(np.isin(sg, list(ids(u.cube))).sum())
            az = max(azs, key=lambda z: (vis[z], -abs(z - 45)))
        eye = eye_of(az); shoot(az)
        rgb, pos, seg = cam.camera.get_picture(["Color", "Position", "Segmentation"])
        rgb = (rgb[0, ..., :3].clamp(0, 1) * 255).to(torch.uint8).cpu().numpy(); pos = pos[0].cpu().numpy(); seg = seg[0, ..., 1].cpu().numpy().astype(np.int64)
        Mw = cam.camera.get_model_matrix()[0].cpu().numpy(); Pw = pos[..., :3] @ Mw[:3, :3].T + Mw[:3, 3]
        keep = set().union(*[ids(l) for l in u.agent.robot.get_links()], ids(u.tool), ids(u.cube), *[ids(f_) for f_ in u.fixture_actors])
        xs = [obj_p[0]] + [f_["center"][0] for f_ in sc["fixtures"]]
        if style == "wide":
            x0, x1, y1 = -0.70, max(xs) + 0.24, 0.22; y0 = edge_y
        else:                                                                    # small slab around the contact region and the whole fixture
            P = [obj_p[:2] - 0.16, obj_p[:2] + 0.16]
            for f_ in sc["fixtures"]:
                c_, h_, yw = np.asarray(f_["center"][:2]), np.asarray(f_["half"][:2]), float(f_.get("yaw", 0.0)); Rz = np.array([[np.cos(yw), -np.sin(yw)], [np.sin(yw), np.cos(yw)]])
                cor = np.array([c_ + Rz @ (h_ * sg_) for sg_ in ([1, 1], [1, -1], [-1, 1], [-1, -1])]); P += [cor.min(0) - 0.03, cor.max(0) + 0.03]
            P = np.array(P); x0, y0 = P.min(0); x1, y1 = P.max(0); y0 = max(y0, edge_y)
        grip = set().union(*[ids(l) for l in u.agent.robot.get_links() if l.name in GRIP])
        focus = np.isin(seg, list(ids(u.tool) | ids(u.cube) | grip))
        if style == "wide":
            box = None                                                           # wide: cropped to the masked content below
        else:                                                                    # crop: gripper + tool + object bounding box widened by 25 % per side, 4:3, inside the frame
            ys, xs_ = np.where(focus); cx, cy = 0.5 * (xs_.min() + xs_.max()), 0.5 * (ys.min() + ys.max()); w_ = 1.5 * (xs_.max() - xs_.min()); h_ = 1.5 * (ys.max() - ys.min())
            w_ = max(w_, 4 / 3 * h_, 1800); h_ = 0.75 * w_; w_, h_ = min(w_, W), min(h_, H); bx0 = int(np.clip(cx - w_ / 2, 0, W - w_)); by0 = int(np.clip(cy - h_ / 2, 0, H - h_)); box = (bx0, by0, int(bx0 + w_), int(by0 + h_))
            basepx = np.isin(seg[box[1]:box[3], box[0]:box[2]], list(set().union(*[ids(l) for l in u.agent.robot.get_links() if l.name in ("link_base", "link1", "link2")])))
            if basepx.any():                                                     # robot base inside the crop: extend the slab under it so the arm never floats
                x0 = min(x0, -0.66); y0 = max(min(y0, -0.12), edge_y); y1 = max(y1, 0.12)
        tab = np.isin(seg, list(ids(u.table))) & (Pw[..., 0] > x0) & (Pw[..., 0] < x1) & (Pw[..., 1] > y0 - 1e-3) & (Pw[..., 1] < y1) & (Pw[..., 2] > -0.025)
        alpha = ((np.isin(seg, list(keep)) | tab) * 255).astype(np.uint8)
    finally:
        env.close()
    if style == "wide":
        ys, xs_ = np.where(alpha > 0); m = 60; box = (max(xs_.min() - m, 0), max(ys.min() - m, 0), min(xs_.max() + m, W), min(ys.max() + m, H))
    im = Image.fromarray(np.dstack([rgb, alpha])).crop(box); im = im.resize((round(im.width / SS), round(im.height / SS)), Image.LANCZOS)
    OUT.mkdir(parents=True, exist_ok=True)
    nm = f"scene_{k}" if k < 6 else f"scene_{k:02d}"
    for name, img in ((f"{nm}.png", im), (f"{nm}_white.png", Image.alpha_composite(Image.new("RGBA", im.size, (255, 255, 255, 255)), im).convert("RGB"))):
        tmp = OUT / (name + ".tmp.png"); img.save(tmp); os.replace(tmp, OUT / name)
    info = dict(k=k, root=CK + rel, tick=tick, sim_time_s=round(tick * 0.1, 1), phase=str(L["phase"][tick]), family=str(L["family"][tick]), decision=int(L["decision"][tick]) + 1, agg_J_tool_table_fixture=[round(float(x), 2) for x in L["agg_J"][tick]],
                fixture_center_rendered=fxp, fixture_center_logged=[f_["center"] for f_ in sc["fixtures"]], object=sysd["asset"], system=r["system57"]["id"], tool=grasp["tool"], grasp=r["system57"]["grasp_id"], fixture=v["fixture"]["kind"], suite=p.parents[3].name, task=p.parents[1].name, success=bool(r.get("success")),
                cam=dict(eye=[round(float(x), 3) for x in eye], target=[round(float(x), 3) for x in tgt], fov_rad=0.85, render=[W, H], crop=list(map(int, box)), out=list(im.size), style=style, az_candidates_object_px=vis or None, az_deg=az, el_deg=el, dist_m=dist))
    print(json.dumps(info), flush=True); return info


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--set", default="method", choices=["method", "flips"]); ap.add_argument("--only", default=None); ap.add_argument("--view", default=None, help="az,el,dist override (exploration)"); a = ap.parse_args(); only = {int(x) for x in a.only.split(",")} if a.only else None
    import mpc61 as X
    X.inject_grasps(); meta = OUT / "scenes.json"; M = json.loads(meta.read_text()) if meta.exists() else {}
    jobs = [(k, rel, tick, az, el, dist, what, "wide") for k, rel, tick, az, el, dist, what in SCENES] if a.set == "method" else [(k, rel, tick, az, 38, 0.75, what, "close") for k, rel, tick, az, what in FLIPS]
    for k, rel, tick, az, el, dist, what, style in jobs:
        if only and k not in only:
            continue
        if a.view:
            az, el, dist = [None if x == "auto" else float(x) for x in a.view.split(",")]
        M[str(k)] = dict(render(k, rel, tick, az, el, dist, style), what=what); OUT.mkdir(parents=True, exist_ok=True); t = meta.with_suffix(".tmp"); t.write_text(json.dumps(M, indent=1)); os.replace(t, meta)
