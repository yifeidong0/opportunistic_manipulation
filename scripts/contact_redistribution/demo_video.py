"""Side-by-side demo: LEFT = DexCanvas demonstration replayed kinematically in SAPIEN (MANO URDF hand, object mesh, contact points, force
arrows, object path, W/V/M panel); RIGHT = the student's plan replayed in the same scene family (same camera), contacts, used passive
sources and the same panel. Phase-aligned (teacher onset/drive/release <-> student approach/push/retreat), slow motion, 1920x1080.
  python scripts/contact_redistribution/demo_video.py --traj results/dexcanvas/traj_00009611 --shard 75 --row 89 --run <plan dir> --method wvm_task_WVM --out results/wvm/demo_tumble.mp4
The teacher side is a kinematic replay (poses from the dataset); it is labelled as such in the frame.
"""
import argparse, json
from pathlib import Path

import numpy as np

from bdex.contact_redistribution.dexcanvas_import import load_row
from bdex.contact_redistribution.wvm import WVMSpec

ROOT = Path("/home/yif/datasets/dexcanvas")
COL = dict(thumb=(0.92, 0.41, 0.2), index=(0.16, 0.47, 0.84), middle=(0.1, 0.69, 0.48), ring=(0.93, 0.63, 0.0), pinky=(0.38, 0.31, 0.84), palm=(0.9, 0.48, 0.64))


def teacher_frames(row, rec, phases_spec, n_out=120, cam=None):
    """Render the DexCanvas trajectory in SAPIEN: MANO URDF (kinematic), object mesh, contact spheres and force arrows (thin boxes)."""
    import sapien, trimesh
    from scipy.spatial.transform import Rotation as R
    hand = row["hands"][0]; obj = row["objects"][0]
    shape = min(json.load(open(ROOT / "assets" / "manifest.json"))["hands"], key=lambda h: np.linalg.norm(np.asarray(h["mano_shape"]) - np.asarray(hand["mano_shape"])))["shape_id"]
    scene = sapien.Scene(); scene.set_timestep(1 / 100)
    scene.set_ambient_light([0.5, 0.5, 0.5]); scene.add_directional_light([0.3, -0.5, -1], [1.6, 1.6, 1.6], shadow=True)
    ground = scene.create_actor_builder(); ground.add_box_visual(half_size=[1, 1, 0.005], material=sapien.render.RenderMaterial(base_color=[0.86, 0.86, 0.84, 1])); ground.initial_pose = sapien.Pose(p=[0, 0, -0.005]); ground.build_static()
    loader = scene.create_urdf_loader(); loader.fix_root_link = True
    art = loader.load(str(ROOT / "assets" / "hands" / shape / "mano_hand.urdf"))
    for l in art.get_links():
        for v in l.get_visual_bodies() if hasattr(l, "get_visual_bodies") else []:
            pass
    mesh_path = ROOT / "assets" / "objects" / obj["category"] / "mesh.stl"
    ob = scene.create_actor_builder(); ob.add_visual_from_file(str(mesh_path), material=sapien.render.RenderMaterial(base_color=[0.85, 0.63, 0.29, 1])); ob.initial_pose = sapien.Pose(); objact = ob.build_kinematic()
    # contact markers (one sphere per finger) and force arrows (thin boxes), re-posed every frame
    marks = {}
    for f, c in COL.items():
        b = scene.create_actor_builder(); b.add_sphere_visual(radius=0.006, material=sapien.render.RenderMaterial(base_color=[*c, 1])); b.initial_pose = sapien.Pose(p=[0, 0, -1]); marks[f] = b.build_kinematic()
    pos = np.asarray(obj["position_world_m"]); rot = R.from_rotvec(np.asarray(obj["rotation_world_rotvec_rad"]))
    centre = pos.mean(0)
    cam = cam or dict(eye=centre + np.array([0.35, -0.45, 0.35]), target=centre + np.array([0, 0, 0.02]))
    from mani_skill.utils import sapien_utils
    camera = scene.add_camera("c", width=960, height=1080, fovy=0.8, near=0.01, far=5)
    camera.set_pose(sapien_utils.look_at(eye=cam["eye"], target=cam["target"]).sp)
    T = len(row["timestamps_s"]); idx = np.linspace(0, T - 1, n_out).astype(int)
    frames, meta = [], []
    from PIL import Image, ImageDraw
    K_ = camera.get_intrinsic_matrix()

    def project(pw):
        E = camera.get_extrinsic_matrix()            # world -> camera (OpenCV convention in SAPIEN 3)
        pc = E[:3, :3] @ pw + E[:3, 3]
        if pc[2] <= 1e-6:
            return None
        uv = K_ @ pc; return (float(uv[0] / uv[2]), float(uv[1] / uv[2]))
    for t in idx:
        q = np.asarray(hand["urdf_dof"][t], float); art.set_qpos(q)
        rq = rot[t].as_quat()      # xyzw
        objact.set_pose(sapien.Pose(p=pos[t], q=[rq[3], rq[0], rq[1], rq[2]]))
        seen = {}
        for cc in row["contacts"][t]:
            f = next((k for k in COL if cc["joint_name"].startswith(k)), None)
            if f is None or f in seen:
                continue
            pts = np.array([p["position_world_m"] for p in cc["points"]]); w = np.array([np.linalg.norm(p["normal_force_world_n"]) for p in cc["points"]]) + 1e-6
            pw = (pts * w[:, None]).sum(0) / w.sum(); fw = np.asarray(cc["total_force_world_n"])
            seen[f] = (pw, fw); marks[f].set_pose(sapien.Pose(p=pw))
        for f in COL:
            if f not in seen:
                marks[f].set_pose(sapien.Pose(p=[0, 0, -1]))
        scene.update_render(); camera.take_picture()
        img = (np.clip(camera.get_picture("Color")[..., :3], 0, 1) * 255).astype(np.uint8)
        im = Image.fromarray(img); dr = ImageDraw.Draw(im)
        for f, (pw, fw) in seen.items():
            a = project(pw); b = project(pw + fw * 0.012)
            if a and b:
                c = tuple(int(255 * x) for x in COL[f]); dr.line([a, b], fill=c, width=5); dr.ellipse([b[0] - 6, b[1] - 6, b[0] + 6, b[1] + 6], fill=c)
                dr.text((a[0] + 8, a[1] - 14), f"{f} {np.linalg.norm(fw):.1f} N", fill=c)
        # object path
        path = [project(pp) for pp in pos[:t + 1:4]]; path = [p_ for p_ in path if p_]
        if len(path) > 1:
            dr.line(path, fill=(60, 60, 60), width=2)
        frames.append(np.asarray(im))
        meta.append(dict(t=float(row["timestamps_s"][t] - row["timestamps_s"][0]), rot=float(np.degrees((rot[t] * rot[0].inv()).magnitude()))))
    return frames, meta


def student_frames(run_dir, method, n_out=120, backend="physx_cuda", N=32):
    import torch
    from bdex.contact_redistribution.executor import PlanRunner
    from bdex.contact_redistribution.video import frame
    from bdex.envs.cube_contact_transfer import CFG_DIR, load_config, make_env
    d = json.loads((Path(run_dir) / "plans.json").read_text()); r = d["methods"][method]
    kw = dict(cuboid=d["cuboid"], effector=d["effector"], wall=d["wall"]); kw.update({"goal": d["goal"]} if d.get("goal") else {})
    cfg = load_config(); s0 = cfg["eval"]["heldout_seeds_start"]
    pf = Path(run_dir) / f"{method}_{r['best_graph'].replace('+', '_')}.json"; pe = json.loads(pf.read_text())["measured"]["per_env"].get("success", [])
    ok = [i for i, s_ in enumerate(pe) if s_]; idx = ok[0] if ok else 0
    env = make_env(N, backend, render=True, render_size=(960, 1080), **kw); u = env.unwrapped
    fg = json.loads((CFG_DIR / "finger_geometry.json").read_text()); runner = PlanRunner(env, u.dims, fg)
    atlas = Path(run_dir) / "atlas.json"
    if atlas.exists():
        from bdex.contact_redistribution.contacts import ContactAtlas, Contact
        a = json.loads(atlas.read_text()); runner.set_atlas(ContactAtlas([Contact.from_dict(c) for c in a["contacts"]], dims=a["dims"]).runner_dict())
    env.reset(seed=list(range(s0, s0 + N))); runner.set_plans(torch.as_tensor(np.repeat(np.array(r["P"], np.float32)[None], N, 0)))
    steps = d["budget"]["steps"]; frames, meta = [], []
    for t in range(steps):
        obs, rew, term, trunc, info, a_ = runner.step()
        frames.append(frame(env, idx)); meta.append(dict(t=t / 20, err=float(info["yaw_err_deg"][idx]), f=float(info["f_robot"][idx]), phase=int(runner.phase[idx]), tag=int(runner.fol.current_tag()[idx]), success=bool(info["success"][idx])))
    env.close()
    sel = np.linspace(0, len(frames) - 1, n_out).astype(int)
    return [frames[i] for i in sel], [meta[i] for i in sel]


def compose(left, lmeta, right, rmeta, spec_t, spec_s, out, fps=12, title_l="Teacher: DexCanvas (kinematic replay)", title_r="Student: parallel jaw (physics)"):
    from PIL import Image, ImageDraw
    import imageio.v2 as imageio
    n = min(len(left), len(right)); frames = []
    for i in range(n):
        L = Image.fromarray(left[i]).resize((960, 1080)); Rr = Image.fromarray(right[i]).resize((960, 1080))
        canvas = Image.new("RGB", (1920, 1080), (247, 246, 242)); canvas.paste(L, (0, 0)); canvas.paste(Rr, (960, 0))
        dr = ImageDraw.Draw(canvas)
        dr.rectangle([0, 0, 1920, 64], fill=(29, 28, 25)); dr.text((20, 18), title_l, fill=(255, 255, 255)); dr.text((980, 18), title_r, fill=(255, 255, 255))
        lm, rm = lmeta[i], rmeta[i]
        dr.rectangle([0, 1000, 1920, 1080], fill=(29, 28, 25))
        dr.text((20, 1012), f"t = {lm['t']:.2f} s   object rotation {lm['rot']:.0f} deg", fill=(255, 255, 255))
        dr.text((980, 1012), f"t = {rm['t']:.2f} s   orientation error {rm['err']:.0f} deg   contact force {rm['f']:.1f} N   phase {rm['phase']}   {'SUCCESS' if rm['success'] else ''}", fill=(255, 255, 255))
        if spec_t:
            W = spec_t.get("W_required", {}); V = spec_t.get("V", {})
            dr.text((20, 1040), f"W_required: tau_pivot >= {W.get('tau_min', 0):.3f} N m   V: axis {np.round(V.get('axis_world', []), 2).tolist()} angle {np.degrees(V.get('angle_rad', 0)):.0f} deg   M: {spec_t.get('M', {}).get('required_support', [])}", fill=(200, 200, 200))
        if spec_s:
            W = spec_s.get("W_required", {}); dr.text((980, 1040), f"student W_required: tau_pivot >= {W.get('tau_min', 0):.3f} N m (same V, same M; different contacts)", fill=(200, 200, 200))
        frames.append(np.asarray(canvas))
    imageio.mimwrite(out, frames, fps=fps, codec="libx264", quality=8, macro_block_size=1)
    print("wrote", out, n, "frames")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard", type=int, required=True); ap.add_argument("--row", type=int, required=True)
    ap.add_argument("--run", required=True); ap.add_argument("--method", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--teacher-spec", default=None); ap.add_argument("--n", type=int, default=120); ap.add_argument("--backend", default="physx_cuda")
    a = ap.parse_args()
    row = load_row(ROOT / "data" / f"train-{a.shard:05d}.parquet", a.row)
    spec_t = json.loads(Path(a.teacher_spec).read_text())["phases"][0] if a.teacher_spec else None
    d = json.loads((Path(a.run) / "plans.json").read_text()); spec_s = (d.get("wvm_specs") or {}).get(a.method, {}).get("phases", [None])[0]
    left, lmeta = teacher_frames(row, None, spec_t, n_out=a.n)
    right, rmeta = student_frames(a.run, a.method, n_out=a.n, backend=a.backend)
    compose(left, lmeta, right, rmeta, spec_t, spec_s, a.out)


if __name__ == "__main__":
    main()
