"""Render DexCanvas trajectories as kinematic replays (SAPIEN, MANO hand URDF + object mesh, no physics): finger contact points with
force arrows (dataset forces), object trail, header with the trajectory's in-hand features. 0.5x speed (50 Hz frames at 25 fps).
  python scripts/dexcanvas/render_gallery.py results/dexcanvas/gallery/selection.json --out results/dexcanvas/gallery [--start 0 --end 25]
"""
import argparse
import json
from pathlib import Path

import imageio.v2 as imageio
import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.transform import Rotation as R

ROOT = Path("/home/yif/datasets/dexcanvas")
COL = dict(thumb=(235, 105, 50), index=(40, 120, 214), middle=(27, 175, 122), ring=(237, 161, 0), pinky=(98, 80, 214), palm=(232, 123, 164))
W_, H_ = 960, 720


def font(sz, bold=False):
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if bold else ""), sz)
    except Exception:
        return ImageFont.load_default()


def arrow(dr, a, b, col, width=4, head=11, label=None):
    dr.line([a, b], fill=col, width=width)
    v = np.subtract(b, a); n = np.linalg.norm(v)
    if n > 1e-6:
        v = v / n; p = np.array([-v[1], v[0]])
        dr.polygon([tuple(b), tuple(np.array(b) - head * v + 0.5 * head * p), tuple(np.array(b) - head * v - 0.5 * head * p)], fill=col)
    if label:
        dr.text((b[0] + 6, b[1] - 9), label, fill=col, font=font(15, True))


def look_at(eye, tgt):
    import sapien
    f = np.asarray(tgt, float) - np.asarray(eye, float); f /= np.linalg.norm(f)
    left = np.cross([0, 0, 1.0], f); left /= np.linalg.norm(left) + 1e-9; up = np.cross(f, left)
    M = np.stack([f, left, up], 1)                        # SAPIEN camera: x forward, y left, z up
    q = R.from_matrix(M).as_quat()
    return sapien.Pose(p=eye, q=[q[3], q[0], q[1], q[2]])


def render(row, sel, out_path, stride_hz=50, fps_out=25):
    import sapien
    hand = row["hands"][0]; obj = row["objects"][0]
    hands = json.load(open(ROOT / "assets" / "manifest.json"))["hands"]
    best = min(hands, key=lambda h: np.linalg.norm(np.asarray(h["mano_shape"]) - np.asarray(hand["mano_shape"])))["shape_id"]
    have = [h for h in hands if (ROOT / "assets" / "hands" / h["shape_id"] / "mano_hand.urdf").exists()]
    shape = min(have, key=lambda h: np.linalg.norm(np.asarray(h["mano_shape"]) - np.asarray(hand["mano_shape"])))["shape_id"]
    shape_note = "" if shape == best else "   (hand mesh: %s, nearest shape on disk; recorded %s)" % (shape, best)
    mesh_path = ROOT / "assets" / "objects" / obj["category"] / "mesh.stl"
    ext = trimesh.load(str(mesh_path), force="mesh").extents
    scene = sapien.Scene()
    scene.set_ambient_light([0.45, 0.45, 0.45]); scene.add_directional_light([0.3, -0.5, -1], [1.8, 1.8, 1.8], shadow=True)
    pos = np.asarray(obj["position_world_m"]); rot = R.from_rotvec(np.asarray(obj["rotation_world_rotvec_rad"]))
    z_table = float(pos[:, 2].min() - 0.5 * min(ext))   # floor plane just under the lowest object pose (visual only)
    g = scene.create_actor_builder(); g.add_box_visual(half_size=[2, 2, 0.005], material=sapien.render.RenderMaterial(base_color=[0.86, 0.86, 0.84, 1]))
    g.initial_pose = sapien.Pose(p=[0, 0, z_table - 0.005]); g.build_static()
    loader = scene.create_urdf_loader(); loader.fix_root_link = True
    art = loader.load(str(ROOT / "assets" / "hands" / shape / "mano_hand.urdf"))
    # SAPIEN orders active joints breadth-first; the dataset's urdf_dof follows the URDF file order (manifest joint_names): map by name
    ref = next(h for h in hands if h["shape_id"] == shape)["joint_names"]
    perm = [ref.index(j.name) for j in art.get_active_joints()]
    ob = scene.create_actor_builder(); ob.add_visual_from_file(str(mesh_path), material=sapien.render.RenderMaterial(base_color=[0.80, 0.45, 0.30, 1]))
    objact = ob.build_kinematic()
    marks = {}
    for f, c in COL.items():
        b = scene.create_actor_builder(); b.add_sphere_visual(radius=0.0045, material=sapien.render.RenderMaterial(base_color=[c[0] / 255, c[1] / 255, c[2] / 255, 1]))
        b.initial_pose = sapien.Pose(p=[0, 0, -5]); marks[f] = b.build_kinematic()
    ts = np.asarray(row["timestamps_s"]) - row["timestamps_s"][0]; T = len(ts)
    idx = np.unique(np.searchsorted(ts, np.arange(0, ts[-1], 1.0 / stride_hz)).clip(0, T - 1))
    # camera: opposite the mean hand position (so the fingers do not hide the object), 35 deg elevation, framing object motion + size
    joints = np.asarray(hand["joint_positions_world_m"])
    hc = joints[:, 0].mean(0); oc = pos.mean(0)
    off = (hc - oc)[:2]; az = -off / (np.linalg.norm(off) + 1e-9) if np.linalg.norm(off) > 0.01 else np.array([0.7, -0.7])
    th = np.arctan2(az[1], az[0]) + np.deg2rad(30); az = np.array([np.cos(th), np.sin(th)])
    d = float(np.clip(2.8 * float(np.max(ext)) + 0.14, 0.24, 0.6)); el = np.deg2rad(35)   # the target follows the object: frame object + hand
    # target follows the object, low-passed, so lifted objects stay in frame
    tgt_all = np.stack([np.convolve(pos[:, k], np.ones(41) / 41, mode="same") if T > 60 else pos[:, k] for k in range(3)], 1)
    tgt_all[:20] = tgt_all[20]; tgt_all[-20:] = tgt_all[-21]
    camera = scene.add_camera("c", width=W_, height=H_, fovy=0.85, near=0.01, far=5)
    K_ = camera.get_intrinsic_matrix()
    head = ("%s   %s   grasp label %s   [%s]" % (sel["traj"], sel["category"], sel["label"], sel["type"]),
            "lift %.1f cm   in-hand rotation %.0f deg   in-hand slide %.1f cm   world rotation %.0f deg   contact changes %d   max fingers %d" % (
                100 * sel["lift_m"], sel["rot_hand_total_deg"], 100 * sel["slide_hand_m"], sel["rot_world_total_deg"], sel["gait_changes"], sel["max_fingers"]))
    frames = []
    for t in idx:
        tgt = tgt_all[t]; eye = tgt + d * np.array([np.cos(el) * az[0], np.cos(el) * az[1], np.sin(el)])
        camera.set_entity_pose(look_at(eye, tgt)); E = camera.get_extrinsic_matrix()

        def project(pw):
            pc = E[:3, :3] @ pw + E[:3, 3]
            if pc[2] <= 1e-6:
                return None
            uv = K_ @ pc; return (float(uv[0] / uv[2]), float(uv[1] / uv[2]))
        art.set_qpos(np.asarray(hand["urdf_dof"][t], float)[perm])
        q = rot[t].as_quat(); objact.set_pose(sapien.Pose(p=pos[t], q=[q[3], q[0], q[1], q[2]]))
        seen = {}
        for cc in row["contacts"][t]:
            f = next((k for k in COL if cc["joint_name"].startswith(k)), None)
            if f is None or not cc["points"]:
                continue
            pts = np.array([p["position_world_m"] for p in cc["points"]]); w = np.array([np.linalg.norm(p["normal_force_world_n"]) for p in cc["points"]]) + 1e-6
            fw = np.asarray(cc["total_force_world_n"])
            if f in seen:
                seen[f] = (seen[f][0], seen[f][1] + fw)
            else:
                seen[f] = ((pts * w[:, None]).sum(0) / w.sum(), fw)
        for f in COL:
            marks[f].set_pose(sapien.Pose(p=seen[f][0]) if f in seen else sapien.Pose(p=[0, 0, -5]))
        scene.update_render(); camera.take_picture()
        im = Image.fromarray((np.clip(camera.get_picture("Color")[..., :3], 0, 1) * 255).astype(np.uint8)); dr = ImageDraw.Draw(im)
        path = [p_ for p_ in (project(pp) for pp in pos[:t + 1:max(1, T // 150)]) if p_]
        if len(path) > 1:
            dr.line(path, fill=(70, 70, 70), width=2)
        for f, (pw, fw) in seen.items():
            mag = float(np.linalg.norm(fw)); a = project(pw); b = project(pw + fw / max(mag, 1e-6) * min(0.01 * mag + 0.008, 0.06))
            if a:
                dr.ellipse([a[0] - 6, a[1] - 6, a[0] + 6, a[1] + 6], fill=COL[f], outline=(255, 255, 255), width=2)
            if a and b and mag > 0.05:
                arrow(dr, a, b, COL[f], label="%s %.1f N" % (f, mag))
        dr.rectangle([0, 0, W_, 58], fill=(29, 28, 25))
        dr.text((12, 6), head[0], fill=(255, 255, 255), font=font(19, True)); dr.text((12, 32), head[1], fill=(220, 220, 220), font=font(15))
        dr.rectangle([0, H_ - 30, W_, H_], fill=(255, 255, 255))
        dr.text((12, H_ - 25), "t = %.2f s   x0.5   kinematic replay (no physics); dots/arrows: dataset finger contacts and forces%s" % (ts[t], shape_note), fill=(60, 60, 60), font=font(14))
        x = W_ - 12
        for f in reversed(list(COL)):
            tw = ImageDraw.Draw(im).textlength(f, font=font(14)); x -= tw + 26
            dr.ellipse([x, 70, x + 12, 82], fill=COL[f]); dr.text((x + 16, 67), f, fill=(40, 40, 40), font=font(14))
        frames.append(np.asarray(im))
    imageio.mimwrite(str(out_path), frames, fps=fps_out, codec="libx264", quality=7, macro_block_size=1)
    return len(frames)


if __name__ == "__main__":
    import pyarrow.parquet as pq
    ap = argparse.ArgumentParser(); ap.add_argument("selection"); ap.add_argument("--out", required=True)
    ap.add_argument("--start", type=int, default=0); ap.add_argument("--end", type=int, default=10 ** 6)
    a = ap.parse_args()
    sel = json.loads(Path(a.selection).read_text())[a.start:a.end]
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    for k, s in enumerate(sel):
        p = out / ("%03d_%s_%s_%s.mp4" % (s["rank"], s["type"], s["category"], s["traj"]))
        if p.exists():
            continue
        row = pq.ParquetFile(ROOT / "data" / ("train-%s.parquet" % s["shard"])).read_row_group(int(s["row"])).to_pylist()[0]
        try:
            n = render(row, s, p); print("wrote", p, n, "frames", flush=True)
        except Exception as e:
            print("FAILED", s["traj"], repr(e), flush=True)
