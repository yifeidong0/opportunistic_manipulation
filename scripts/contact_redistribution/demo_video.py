"""Side-by-side demo (1920x1080, phase-aligned, slow motion).
LEFT  = DexCanvas demonstration replayed kinematically in SAPIEN: MANO URDF hand, object mesh, per-finger contact points and force arrows,
        object path; labelled "kinematic replay" (poses come from the dataset, forces from its source simulation).
RIGHT = the student's plan in the physics simulator (xArm7 + parallel jaw), same relative camera.
Bottom panel, both sides: object rotation about the task axis, the task-relevant pivot moment relative to the required onset moment
(W_required of the respective object), and the contact redistribution (fingers in contact -> pad + passive fixture).
Phase alignment: teacher loading / drive / release <-> student approach / push / retreat, each warped to a fixed share of the clip.
  python scripts/contact_redistribution/demo_video.py --shard 75 --row 89 --teacher results/contact_redistribution/teacher/dexcanvas_9611 \
      --teacher-spec results/wvm/wvm_dexcanvas_9611.json --run <plan dir> --method wvm_task_WVM --backend physx_cpu --out results/wvm/demo_tumble.mp4
"""
import argparse, json, os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from bdex.contact_redistribution.dexcanvas_import import load_row
from bdex.contact_redistribution.wvm import _box_bottom_edge_pivot

ROOT = Path("/home/yif/datasets/dexcanvas")
COL = dict(thumb=(235, 105, 50), index=(40, 120, 214), middle=(27, 175, 122), ring=(237, 161, 0), pinky=(98, 80, 214), palm=(232, 123, 164))
C_T, C_S = (235, 105, 50), (40, 120, 214)           # teacher orange, student blue
BG, INK, INK2, LINE = (247, 246, 242), (29, 28, 25), (90, 88, 82), (220, 217, 208)
VIEW_W, VIEW_H, PANEL_H, HEAD_H = 960, 760, 256, 64
SHARES = (0.22, 0.56, 0.22)                           # loading/approach, drive/push, release/retreat


def font(sz, bold=False):
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if bold else ""), sz)
    except Exception:
        return ImageFont.load_default()


def quat_to_R(q):                                 # wxyz
    from scipy.spatial.transform import Rotation as Rot
    return Rot.from_quat([q[1], q[2], q[3], q[0]]).as_matrix()


def rot_about(R0, R1, axis):
    """Signed rotation (deg) of R1 relative to R0 about the world axis."""
    from scipy.spatial.transform import Rotation as Rot
    rv = Rot.from_matrix(R1 @ R0.T).as_rotvec()
    return float(np.degrees(rv @ axis))


def cam_for(dims, centre, az=None, tool=False):
    """Camera at distance ~4.6 x object size, 30 deg elevation, horizontal direction az (unit 2-vector, from the object toward the camera)."""
    d = float(np.clip(4.6 * max(dims), 0.22, 0.50)) * (1.6 if tool else 1.0)
    az = np.array([0.70, -0.70]) if az is None else np.asarray(az, float) / (np.linalg.norm(az) + 1e-9)
    if tool:                                               # a grasped tool brings the whole arm over the object: look down from the +x / -y side
        az = np.array([0.85, -0.53])
    direction = np.array([0.87 * az[0], 0.87 * az[1], 0.50]) if not tool else np.array([0.55 * az[0], 0.55 * az[1], 0.84])
    return centre + d * direction, centre + np.array([0, 0, 0.3 * max(dims)])


def arrow(dr, a, b, col, width=6, head=14, label=None, fnt=None):
    """2-D arrow from a to b with a filled head; label near the tail."""
    a = np.asarray(a, float); b = np.asarray(b, float); v = b - a; L = np.linalg.norm(v)
    if L < 2:
        return
    u = v / L; n = np.array([-u[1], u[0]])
    dr.line([tuple(a), tuple(b - u * head * 0.6)], fill=col, width=width)
    dr.polygon([tuple(b), tuple(b - u * head + n * head * 0.55), tuple(b - u * head - n * head * 0.55)], fill=col)
    if label:
        dr.text((a[0] + 12, a[1] - 30), label, fill=col, font=fnt or font(22, True))


def box_corners(dims, Rw, pw):
    L, W, H = dims
    c = np.array([[sx * L / 2, sy * W / 2, sz * H / 2] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
    return (Rw @ c.T).T + pw


def draw_pivot(dr, project, dims, Rw, pw, tip, col=(90, 90, 90)):
    """The support edge (two lowest corners, ties toward the tipping direction) as a thick line."""
    _, pair = _box_bottom_edge_pivot(dims, Rw, pw, tip)
    a, b = project(pair[0]), project(pair[1])
    if a and b:
        dr.line([a, b], fill=col, width=7); dr.text(((a[0] + b[0]) / 2 + 8, (a[1] + b[1]) / 2 + 6), "pivot edge", fill=col, font=font(18, True))


# ----------------------------------------------------------------------------------------------------------------------- teacher
def teacher_frames(row, rec, phase, pre=0.7, post=0.35):
    """Render the DexCanvas trajectory in SAPIEN between phase start - pre and phase end + post. Returns frames, per-frame meta, segment bounds."""
    import sapien
    from scipy.spatial.transform import Rotation as R
    from mani_skill.utils import sapien_utils
    hand = row["hands"][0]; obj = row["objects"][0]
    hands_m = json.load(open(ROOT / "assets" / "manifest.json"))["hands"]
    shape = min(hands_m, key=lambda h: np.linalg.norm(np.asarray(h["mano_shape"]) - np.asarray(hand["mano_shape"])))["shape_id"]
    scene = sapien.Scene(); scene.set_timestep(1 / 100)
    scene.set_ambient_light([0.45, 0.45, 0.45]); scene.add_directional_light([0.3, -0.5, -1], [1.8, 1.8, 1.8], shadow=True)
    g = scene.create_actor_builder(); g.add_box_visual(half_size=[1, 1, 0.005], material=sapien.render.RenderMaterial(base_color=[0.86, 0.86, 0.84, 1])); g.initial_pose = sapien.Pose(p=[0, 0, -0.005]); g.build_static()
    loader = scene.create_urdf_loader(); loader.fix_root_link = True
    art = loader.load(str(ROOT / "assets" / "hands" / shape / "mano_hand.urdf"))
    # SAPIEN orders active joints breadth-first; the dataset's urdf_dof follows the URDF file order (manifest joint_names): map by name.
    # (Before 2026-10-27 the dataset order was passed directly: every finger joint received another joint's angle.)
    perm = [next(h for h in hands_m if h["shape_id"] == shape)["joint_names"].index(j.name) for j in art.get_active_joints()]
    ob = scene.create_actor_builder(); ob.add_visual_from_file(str(ROOT / "assets" / "objects" / obj["category"] / "mesh.stl"), material=sapien.render.RenderMaterial(base_color=[0.80, 0.45, 0.30, 1])); ob.initial_pose = sapien.Pose(); objact = ob.build_kinematic()
    marks = {}
    for f, c in COL.items():
        b = scene.create_actor_builder(); b.add_sphere_visual(radius=0.0045, material=sapien.render.RenderMaterial(base_color=[c[0] / 255, c[1] / 255, c[2] / 255, 1])); b.initial_pose = sapien.Pose(p=[0, 0, -1]); marks[f] = b.build_kinematic()
    ts = np.asarray(row["timestamps_s"]) - row["timestamps_s"][0]
    pos = np.asarray(obj["position_world_m"]); rot = R.from_rotvec(np.asarray(obj["rotation_world_rotvec_rad"]))
    t0, t1 = phase["t_start"], phase["t_end"]; ta, tb = max(0.0, t0 - pre), min(ts[-1], t1 + post)
    ia, ib = int(np.searchsorted(ts, ta)), int(np.searchsorted(ts, tb)) - 1
    dims = rec["object_dims"]; axis = np.asarray(phase["V"]["axis_world"], float); tip = np.asarray(phase["V"]["tip_world"], float)
    # camera on the side opposite the hand (hand centroid = mean link position at mid-phase), so the object is not occluded
    tm = int(np.searchsorted(ts, 0.5 * (t0 + t1))); art.set_qpos(np.asarray(hand["urdf_dof"][tm], float)[perm])
    hc = np.mean([l.pose.p for l in art.get_links()], 0); off = (hc - pos[tm])[:2]
    az = -off / np.linalg.norm(off) if np.linalg.norm(off) > 0.015 else None
    if az is not None:                                   # keep some obliqueness so three faces stay visible
        th = np.arctan2(az[1], az[0]) + np.deg2rad(25); az = np.array([np.cos(th), np.sin(th)])
    eye, tgt = cam_for(dims, pos[ia], az)
    camera = scene.add_camera("c", width=VIEW_W, height=VIEW_H, fovy=0.9, near=0.01, far=5)
    camera.set_pose(sapien_utils.look_at(eye=eye, target=tgt).sp)
    K_ = camera.get_intrinsic_matrix(); E = camera.get_extrinsic_matrix()

    def project(pw):
        pc = E[:3, :3] @ pw + E[:3, 3]
        if pc[2] <= 1e-6:
            return None
        uv = K_ @ pc; return (float(uv[0] / uv[2]), float(uv[1] / uv[2]))
    # pivot moment from the teacher record (object-frame contacts with measured forces)
    rec_t = np.asarray(rec["t"]); by_t = {}
    for c in rec["contacts"]:
        if c["active"] and c["f_known"]:
            by_t.setdefault(round(c["t"], 4), []).append(c)
    R0 = rot[ia].as_matrix()
    # drive window from the object's own motion (the phase bounds of the segmentation may include the approach): 5 % -> 95 % of the rotation
    prog = np.array([rot_about(R0, rot[t].as_matrix(), axis) for t in range(ia, ib + 1)]); total = prog[-1] if abs(prog[-1]) > 1 else prog[np.argmax(np.abs(prog))]
    frac = prog / total; k0 = int(np.argmax(frac >= 0.05)); k1 = int(np.argmax(frac >= 0.95)) if (frac >= 0.95).any() else len(frac) - 1
    t0, t1 = ts[ia + k0], ts[ia + k1]; sgn = 1.0 if total >= 0 else -1.0     # report rotation and moment in the direction the object actually turned
    frames, meta = [], []
    for t in range(ia, ib + 1):
        art.set_qpos(np.asarray(hand["urdf_dof"][t], float)[perm])
        rq = rot[t].as_quat(); objact.set_pose(sapien.Pose(p=pos[t], q=[rq[3], rq[0], rq[1], rq[2]]))
        seen = {}
        for cc in row["contacts"][t]:
            f = next((k for k in COL if cc["joint_name"].startswith(k)), None)
            if f is None or f in seen:
                continue
            pts = np.array([p["position_world_m"] for p in cc["points"]]); w = np.array([np.linalg.norm(p["normal_force_world_n"]) for p in cc["points"]]) + 1e-6
            seen[f] = ((pts * w[:, None]).sum(0) / w.sum(), np.asarray(cc["total_force_world_n"]))
        for f in COL:
            marks[f].set_pose(sapien.Pose(p=seen[f][0]) if f in seen else sapien.Pose(p=[0, 0, -1]))
        scene.update_render(); camera.take_picture()
        im = Image.fromarray((np.clip(camera.get_picture("Color")[..., :3], 0, 1) * 255).astype(np.uint8)); dr = ImageDraw.Draw(im)
        path = [p_ for p_ in (project(pp) for pp in pos[ia:t + 1:3]) if p_]
        if len(path) > 1:
            dr.line(path, fill=(70, 70, 70), width=3)
        Rw = rot[t].as_matrix(); pw_ = pos[t]
        if abs(axis[2]) < 0.7:
            draw_pivot(dr, project, dims, Rw, pw_, tip)
        for f, (pw, fw) in seen.items():
            mag = float(np.linalg.norm(fw)); a = project(pw); b = project(pw + fw / max(mag, 1e-6) * min(0.012 * mag + 0.01, 0.08))
            if a:
                dr.ellipse([a[0] - 9, a[1] - 9, a[0] + 9, a[1] + 9], fill=COL[f], outline=(255, 255, 255), width=2)
            if a and b:
                arrow(dr, a, b, COL[f], label="%s  %.1f N" % (f, mag))
        # pivot moment about the lowest edge (same definition as the extraction)
        e = pw_ if abs(axis[2]) > 0.7 else _box_bottom_edge_pivot(dims, Rw, pw_, tip)[0]
        k = int(np.argmin(np.abs(rec_t - ts[t]))); tau = 0.0; n_act = 0
        for c in by_t.get(round(float(rec_t[k]), 4), []):
            pc = Rw @ np.asarray(c["p_obj"]) + pw_; fc = Rw @ np.asarray(c["f_obj"]); tau += float(np.cross(pc - e, fc) @ axis); n_act += 1
        seg = "loading" if ts[t] < t0 else ("drive" if ts[t] <= t1 else "release")
        frames.append(np.asarray(im))
        meta.append(dict(t=float(ts[t] - ts[ia]), rot=sgn * rot_about(R0, Rw, axis), tau=sgn * tau, contacts=[(f, float(np.linalg.norm(fw))) for f, fw in seen.items()], n_active=n_act, seg=seg))
    segs = [[i for i, m in enumerate(meta) if m["seg"] == s] for s in ("loading", "drive", "release")]
    return frames, meta, segs, az


# ----------------------------------------------------------------------------------------------------------------------- student
def student_contacts(u, j=0):
    """Robot-object contact points in the CPU simulator: impulse-weighted point, direction of the net impulse (into the object)."""
    px = u.scene.px; cube_names = {b.entity.name for b in u.cube._bodies}; pts, w, imp = [], [], np.zeros(3)
    for ct in px.get_contacts():
        names = [b.entity.name for b in ct.bodies]
        if not (set(names) & cube_names) or any(n.endswith("ground") or "wall" in n or "ledge" in n or "corner" in n for n in names):
            continue                                   # everything else touching the object is the student's active contact: pad or grasped tool
        for cp in ct.points:
            m = float(np.linalg.norm(cp.impulse))
            if m > 1e-7:
                pts.append(np.asarray(cp.position)); w.append(m); imp += np.asarray(cp.impulse)
    if not pts:
        return None, None
    p = (np.array(pts) * np.array(w)[:, None]).sum(0) / sum(w); d = imp / (np.linalg.norm(imp) + 1e-9)
    c = u.cube.pose.p[j].cpu().numpy()
    if d @ (c - p) < 0:
        d = -d
    return p, d


C_FIX = (27, 160, 110)                   # passive fixture contacts (wall, corner wall, ledge)


def fixture_contacts(u, j=0, sim_freq=500.0):
    """Contacts between the object and fixtures (wall / corner wall / ledge) in the CPU simulator: per fixture actor, the impulse-weighted
    contact point, the direction of the force on the object (pointing into the object) and its magnitude (|impulse| x sim_freq, last substep)."""
    px = u.scene.px; cube_names = {b.entity.name for b in u.cube._bodies}; acc = {}
    for ct in px.get_contacts():
        names = [b.entity.name for b in ct.bodies]
        if not (set(names) & cube_names):
            continue
        fix = next((n for n in names if n.endswith("wall") or "corner" in n or "ledge" in n), None)
        if fix is None:
            continue
        a = acc.setdefault(fix, dict(pts=[], w=[], imp=np.zeros(3)))
        for cp in ct.points:
            m = float(np.linalg.norm(cp.impulse))
            if m > 1e-7:
                a["pts"].append(np.asarray(cp.position)); a["w"].append(m); a["imp"] += np.asarray(cp.impulse)
    out = []; c = u.cube.pose.p[j].cpu().numpy()
    for fix, a in acc.items():
        if not a["pts"]:
            continue
        p = (np.array(a["pts"]) * np.array(a["w"])[:, None]).sum(0) / sum(a["w"]); f = float(np.linalg.norm(a["imp"])) * sim_freq
        d = a["imp"] / (np.linalg.norm(a["imp"]) + 1e-9)
        if d @ (c - p) < 0:
            d = -d
        out.append(("corner wall" if "corner" in fix else fixture_name(u), p, d, f))
    return out


def fixture_name(u):
    """display name of the main fixture: a ledge lower than 1 cm is a 'stop'"""
    v = getattr(u, "wall_variant", "wall")
    if v == "ledge":
        return "stop" if float(u.cfg["wall"]["ledge_height"]) < 0.01 else "ledge"
    return "wall"


PLAN_OVERRIDE = None                     # (K, 8) array: execute this plan instead of the stored one (e.g. a contact-shifted plan)


def student_frames(run_dir, method, backend="physx_cpu", N=32, env_idx=None, goal_deg=90.0, az=None):
    import torch
    from bdex.contact_redistribution.executor import PlanRunner
    from bdex.contact_redistribution.contacts import ContactAtlas
    from bdex.contact_redistribution.video import frame
    from bdex.envs import cube_contact_transfer as CCT
    d = json.loads((Path(run_dir) / "plans.json").read_text()); r = d["methods"][method]
    kw = dict(cuboid=d["cuboid"], effector=d["effector"], wall=d["wall"]); kw.update({"goal": d["goal"]} if d.get("goal") else {})
    if d.get("goal_yaw_deg") and not d.get("goal"):
        kw["goal_yaw_deg"] = float(d["goal_yaw_deg"])          # the 180-degree runs: the env's goal and success test must match the plan's
    cfg = CCT.load_config(); s0 = cfg["eval"]["heldout_seeds_start"]
    pf = Path(run_dir) / f"{method}_{r['best_graph'].replace('+', '_')}.json"; pe = json.loads(pf.read_text())["measured"]["per_env"].get("success", [])
    ok = [i for i, s_ in enumerate(pe) if s_]; idx = env_idx if env_idx is not None else (ok[0] if ok else 0)
    if env_idx is None and backend == "physx_cpu" and len(ok) > 1:     # the stored per-env successes may come from the GPU solver: try a few starts on CPU
        for cand in ok[:8]:
            fr, me, sg = student_frames(run_dir, method, backend, N, env_idx=cand, goal_deg=goal_deg, az=az)
            if me[-1]["success"]:
                return fr, me, sg
        return fr, me, sg
    dims = [cfg["cuboids"][d["cuboid"]][k] for k in "LWH"]; start = np.array([*cfg["task"]["start_xy"], dims[2] / 2])
    # fixtures: the wall stands at +y and the corner wall at +x, the arm comes from -x; keep the camera where neither hides the object
    if d["wall"] == "corner":
        az = np.array([-0.3, -0.95])
    elif d["wall"] in ("wall", "ledge") and (az is None or az[1] > -0.3):
        az = np.array([0.6, -0.8])
    if az is not None and az[0] < 0.3:                 # the arm comes from -x: keep the camera on the +x side so it never sits inside the robot
        az = np.array([0.6, -0.8 if az[1] < 0 else 0.8]); az /= np.linalg.norm(az)
    eye, tgt = cam_for(dims, start, az, tool=str(d["effector"]).startswith("tool:")); CCT.CubeContactTransferEnv.DEMO_CAM = (eye.tolist(), tgt.tolist())
    n_env = N if backend == "physx_cuda" else 1; seeds = list(range(s0, s0 + N)) if n_env > 1 else [s0 + idx]; j = idx if n_env > 1 else 0
    env = CCT.make_env(n_env, backend, render=True, render_size=(VIEW_W, VIEW_H), camera="demo", **kw); u = env.unwrapped
    fg = json.loads((CCT.CFG_DIR / "finger_geometry.json").read_text()); runner = PlanRunner(env, u.dims, fg)
    atlas = Path(run_dir) / "atlas.json"
    if atlas.exists():
        from bdex.contact_redistribution.contacts import Contact
        a = json.loads(atlas.read_text()); runner.set_atlas(ContactAtlas([Contact.from_dict(c) for c in a["contacts"]], dims=a["dims"]).runner_dict())
    P_exec = np.asarray(PLAN_OVERRIDE, np.float32) if PLAN_OVERRIDE is not None else np.array(r["P"], np.float32)
    env.reset(seed=int(seeds[0]) if n_env == 1 else seeds); runner.set_plans(torch.as_tensor(np.repeat(P_exec[None], n_env, 0)))
    axis = np.asarray(getattr(u, "goal_axis_signed", [0, 0, 1.0]), float); P0 = (PLAN_OVERRIDE if PLAN_OVERRIDE is not None else r["P"])[0]
    c_obj = ContactAtlas.planner_to_box(dims, int(P0[0]) if int(P0[0]) < 6 else 4, P0[1], P0[2]); kind = "press" if int(P0[0]) == 4 else "push"
    active_name = ("tool: " + d["effector"].split(":")[1].split("_")[-1]) if str(d["effector"]).startswith("tool:") else "pad"
    tip = np.array([np.cos(P0[3]), np.sin(P0[3]), 0.0]) if kind == "press" else axis
    q0 = u.cube.pose.q[j].cpu().numpy(); R0 = quat_to_R(q0); frames, meta = [], []; seg = "approach"
    camc = u.scene.human_render_cameras["render_camera"].camera; K_ = np.asarray(camc.get_intrinsic_matrix()); E = np.asarray(camc.get_extrinsic_matrix())
    K_ = K_[0] if K_.ndim == 3 else K_; E = E[0] if E.ndim == 3 else E

    def project(pw):
        pc = E[:3, :3] @ np.asarray(pw) + E[:3, 3]
        if pc[2] <= 1e-6:
            return None
        uv = K_ @ pc; return (float(uv[0] / uv[2]), float(uv[1] / uv[2]))
    for t in range(d["budget"]["steps"]):
        obs, rew, term, trunc, info, a_ = runner.step()
        q = u.cube.pose.q[j].cpu().numpy(); p = u.cube.pose.p[j].cpu().numpy(); Rw = quat_to_R(q)
        yaw_goal = abs(axis[2]) > 0.7; cw = Rw @ np.asarray(c_obj.p_obj) + p
        e = p if yaw_goal else _box_bottom_edge_pivot(dims, Rw, p, tip)[0]
        f = float(info["f_robot"][j]); lever = float(np.linalg.norm((cw - e)[:2])) if (kind == "press" or yaw_goal) else float(cw[2] - e[2])
        tag = int(runner.fol.current_tag()[j])
        done_all = bool(runner.finished[j]) and tag < 0      # `finished` flips when the last phase is queued; tag -1 = no waypoint left
        if seg == "approach" and f >= 0.5:
            seg = "push"
        elif seg == "push" and done_all and f < 0.5:          # all phases executed (multi-push plans keep "push" between pushes)
            seg = "retreat"
        img = frame(env, j).copy(); img[img.max(-1) < 6] = (226, 226, 229)       # unlit sky beyond the ground -> light grey
        im = Image.fromarray(img); dr = ImageDraw.Draw(im)
        if not yaw_goal:
            draw_pivot(dr, project, dims, Rw, p, tip)
        cp_, cd_ = student_contacts(u, j) if backend == "physx_cpu" else (None, None)
        if cp_ is not None and f > 0.3:
            a = project(cp_); b = project(cp_ + cd_ * min(0.012 * f + 0.01, 0.08))
            if a:
                dr.ellipse([a[0] - 9, a[1] - 9, a[0] + 9, a[1] + 9], fill=C_S, outline=(255, 255, 255), width=2)
            if a and b:
                arrow(dr, a, b, C_S, label="%s  %.1f N" % (active_name, f))
        fixtures = fixture_contacts(u, j, float(getattr(u, "sim_freq", 500))) if backend == "physx_cpu" else []
        f_fix = 0.0
        for fname, fp_, fd_, ff in fixtures:
            if ff < 0.3:
                continue
            f_fix = max(f_fix, ff); a = project(fp_); b = project(fp_ + fd_ * min(0.012 * ff + 0.01, 0.08))
            if a:
                dr.ellipse([a[0] - 8, a[1] - 8, a[0] + 8, a[1] + 8], fill=C_FIX, outline=(255, 255, 255), width=2)
            if a and b:
                arrow(dr, a, b, C_FIX, label="%s  %.1f N" % (fname, ff))
        frames.append(np.asarray(im))
        err = float(info["yaw_err_deg"][j])
        meta.append(dict(t=t / 20.0, rot=goal_deg - err, tau=f * lever, f=f, err=err, success=bool(info["success"][j]), seg=seg, kind=kind, active=active_name,
                         wall=bool(runner.wall_in_phase[j].any()) if hasattr(runner, "wall_in_phase") else False, f_fix=f_fix, has_fix=d["wall"] in ("wall", "corner", "ledge"), fix_name=fixture_name(u)))
        if seg == "retreat" and len(meta) > 40 and all(m["seg"] == "retreat" for m in meta[-30:]) and (meta[-1]["success"] or abs(meta[-1]["err"] - meta[-30]["err"]) < 0.5):
            break
    env.close()
    segs = [[i for i, m in enumerate(meta) if m["seg"] == s] for s in ("approach", "push", "retreat")]
    return frames, meta, segs


# ----------------------------------------------------------------------------------------------------------------------- compose
def warp(segs, n_out):
    """Frame indices (length n_out) that give each segment a fixed share of the clip; empty segments hold the boundary frame."""
    out = []; last = 0
    for share, idx in zip(SHARES, segs):
        n = int(round(share * n_out)); idx = idx or [last]
        out += [idx[int(k)] for k in np.linspace(0, len(idx) - 1, n)]; last = idx[-1]
    while len(out) < n_out:
        out.append(out[-1])
    return out[:n_out]


def bar(dr, x, y, w, h, frac, col, label=None):
    dr.rectangle([x, y, x + w, y + h], outline=LINE, fill=(255, 255, 255)); dr.rectangle([x, y, x + int(w * float(np.clip(frac, 0, 1))), y + h], fill=col)
    if label:
        dr.text((x + w + 10, y - 3), label, fill=INK, font=font(20))


def spark(dr, x, y, w, h, series, i, col, band=(1.0, 3.0), ymax=4.0):
    dr.rectangle([x, y, x + w, y + h], outline=LINE, fill=(255, 255, 255))
    y0 = y + h - h * band[0] / ymax; y1 = y + h - h * min(band[1], ymax) / ymax
    dr.rectangle([x, y1, x + w, y0], fill=(238, 236, 228)); dr.line([x, y + h - h / ymax, x + w, y + h - h / ymax], fill=(190, 186, 176), width=1)
    pts = [(x + w * k / max(1, len(series) - 1), y + h - h * float(np.clip(v, 0, ymax)) / ymax) for k, v in enumerate(series[:i + 1])]
    if len(pts) > 1:
        dr.line(pts, fill=col, width=3)
    if pts:
        dr.ellipse([pts[-1][0] - 5, pts[-1][1] - 5, pts[-1][0] + 5, pts[-1][1] + 5], fill=col)


def timeline_figure(lmeta, rmeta, info, path):
    """Contact redistribution as a timeline: which contacts are active when (teacher fingers vs student pad / table edge / wall), the
    rotation about the task axis and the pivot moment relative to the required onset moment, on the phase-aligned clip time."""
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    n = len(lmeta); t = np.arange(n) / max(1, n - 1)
    fingers = ["thumb", "index", "middle", "ring", "pinky", "palm"]
    fig, axs = plt.subplots(3, 1, figsize=(9, 6.2), sharex=True, gridspec_kw=dict(height_ratios=[2.2, 1.2, 1.2]))
    ax = axs[0]
    rows_t = {f: [any(ff == f and mag > 0.3 for ff, mag in m["contacts"]) for m in lmeta] for f in fingers}
    rows_s = {"pad (active)": [m["f"] > 0.3 for m in rmeta], "table edge / table (passive)": [True] * n, "%s (passive)" % rmeta[0].get("fix_name", "wall"): [m.get("f_fix", 0.0) > 0.3 for m in rmeta]}
    y = 0; labels = []
    for f in fingers:
        on = np.array(rows_t[f]); 
        if on.any():
            ax.fill_between(t, y, y + 0.8, where=on, color=[c / 255 for c in COL[f]], step="mid"); labels.append((y + 0.4, "teacher · " + f)); y += 1
    y += 0.6
    for k, on in rows_s.items():
        on = np.array(on)
        if on.any():
            ax.fill_between(t, y, y + 0.8, where=on, color=[c / 255 for c in (C_S if "pad" in k else (C_FIX if "wall" in k else (128, 128, 128)))], step="mid"); labels.append((y + 0.4, "student · " + k)); y += 1
    ax.set_yticks([p for p, _ in labels]); ax.set_yticklabels([l for _, l in labels], fontsize=8); ax.set_ylim(-0.2, y); ax.set_title("contacts over the phase-aligned clip (loading / drive / release  ↔  approach / push / retreat)", fontsize=9)
    for b in (SHARES[0], SHARES[0] + SHARES[1]):
        for a_ in axs:
            a_.axvline(b, color="#bbb", lw=0.8, ls="--")
    axs[1].plot(t, [m["rot"] for m in lmeta], color=[c / 255 for c in C_T], label="teacher"); axs[1].plot(t, [m["rot"] for m in rmeta], color=[c / 255 for c in C_S], label="student")
    axs[1].axhline(info["goal_deg"], color="#999", lw=0.8); axs[1].set_ylabel("rotation (deg)", fontsize=8); axs[1].legend(fontsize=8, loc="upper left"); axs[1].grid(alpha=.3)
    axs[2].plot(t, [m["tau"] / max(info["tau_req_t"], 1e-6) for m in lmeta], color=[c / 255 for c in C_T]); axs[2].plot(t, [m["tau"] / max(info["tau_req_s"], 1e-6) for m in rmeta], color=[c / 255 for c in C_S])
    axs[2].axhspan(1.0, info["ratio_s"], color="#eeece4"); axs[2].set_ylim(-1, 4); axs[2].set_ylabel("τ_pivot / τ_onset", fontsize=8); axs[2].set_xlabel("clip time (phase-aligned)", fontsize=8); axs[2].grid(alpha=.3)
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)


def compose(left, lmeta, right, rmeta, info, out, fps=24):
    import imageio.v2 as imageio
    n = len(left); W, H = 2 * VIEW_W, HEAD_H + VIEW_H + PANEL_H
    tau_t = [m["tau"] / max(info["tau_req_t"], 1e-6) for m in lmeta]; tau_s = [m["tau"] / max(info["tau_req_s"], 1e-6) for m in rmeta]
    goal = info["goal_deg"]; frames = []
    for i in range(n):
        im = Image.new("RGB", (W, H), BG); im.paste(Image.fromarray(left[i]), (0, HEAD_H)); im.paste(Image.fromarray(right[i]), (VIEW_W, HEAD_H))
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, W, HEAD_H], fill=INK)
        dr.text((20, 8), "TEACHER   DexCanvas %s" % info["traj"], fill=(255, 255, 255), font=font(24, True))
        dr.text((20, 38), "kinematic replay in SAPIEN (MANO hand); contact forces from the dataset's source simulation", fill=(200, 200, 200), font=font(16))
        dr.text((VIEW_W + 20, 8), "STUDENT   xArm7 + parallel jaw, PhysX   plan %s" % info["method"], fill=(255, 255, 255), font=font(24, True))
        dr.text((VIEW_W + 20, 38), "task: %s   (planned by CEM in simulation; this is a held-out start)" % info["task"], fill=(200, 200, 200), font=font(16))
        lm, rm = lmeta[i], rmeta[i]
        dr.rectangle([12, HEAD_H + 12, 330, HEAD_H + 50], fill=(255, 255, 255)); dr.text((20, HEAD_H + 18), "%s   t = %.2f s   %s" % (lm["seg"], lm["t"], info["speed_t"]), fill=C_T, font=font(22, True))
        dr.rectangle([VIEW_W + 12, HEAD_H + 12, VIEW_W + 420, HEAD_H + 50], fill=(255, 255, 255)); dr.text((VIEW_W + 20, HEAD_H + 18), "%s   t = %.2f s   %s%s" % (rm["seg"], rm["t"], info["speed_s"], "   SUCCESS" if rm["success"] else ""), fill=C_S, font=font(22, True))
        dr.rectangle([VIEW_W - 2, HEAD_H, VIEW_W + 2, HEAD_H + VIEW_H], fill=BG)
        py = HEAD_H + VIEW_H; dr.rectangle([0, py, W, H], fill=BG); dr.line([0, py, W, py], fill=LINE, width=2)
        cw = W // 3
        for k, title in enumerate(("OBJECT MOTION  rotation about the task axis", "TASK WRENCH  pivot moment / required onset moment", "CONTACT REDISTRIBUTION")):
            x = k * cw + 24; dr.text((x, py + 14), title, fill=INK2, font=font(18, True))
            if k > 0:
                dr.line([k * cw, py + 10, k * cw, H - 10], fill=LINE, width=1)
        x = 24; bar(dr, x, py + 56, 380, 22, lm["rot"] / goal, C_T, "teacher  %5.0f deg" % lm["rot"]); bar(dr, x, py + 96, 380, 22, rm["rot"] / goal, C_S, "student  %5.0f deg" % rm["rot"])
        dr.text((x, py + 140), "goal %.0f deg;  teacher %s;  student %s" % (goal, info["obj_t"], info["obj_s"]), fill=INK2, font=font(17))
        dr.text((x, py + 168), "student: goal minus orientation error (%.0f deg left)   contact force %.1f N" % (rm["err"], rm["f"]), fill=INK2, font=font(17))
        dr.text((x, py + 196), "phase alignment: loading / drive / release  <->  approach / push / retreat", fill=INK2, font=font(15))
        x = cw + 24; spark(dr, x, py + 48, 400, 130, tau_t, i, C_T); spark(dr, x + 420, py + 48, 180, 130, tau_s, i, C_S)
        dr.text((x, py + 186), "teacher: %.3f N m  (required onset %.3f N m)" % (lm["tau"], info["tau_req_t"]), fill=C_T, font=font(17))
        dr.text((x, py + 210), "student: %.3f N m estimate  (required onset %.3f N m)   band = W_required [1, %.1f] x onset" % (rm["tau"], info["tau_req_s"], info["ratio_s"]), fill=C_S, font=font(17))
        dr.text((x, py + 234), "student moment = |contact force| x lever arm to the %s (estimate)" % ("centre" if info["yaw"] else "support edge"), fill=INK2, font=font(14))
        x = 2 * cw + 24; yy = py + 50
        dr.text((x, yy), "teacher: %d finger%s" % (len(lm["contacts"]), "" if len(lm["contacts"]) == 1 else "s"), fill=C_T, font=font(18, True)); yy += 28
        for f, mag in sorted(lm["contacts"], key=lambda z: -z[1])[:5]:
            dr.ellipse([x, yy + 4, x + 14, yy + 18], fill=COL[f]); dr.text((x + 22, yy), "%-7s %5.1f N" % (f, mag), fill=INK, font=font(17)); yy += 24
        yy = py + 50; xs = x + 270
        dr.text((xs, yy), "student: %s + passive" % ("tool" if "tool" in rm.get("active", "pad") else "pad"), fill=C_S, font=font(18, True)); yy += 28
        dr.ellipse([xs, yy + 4, xs + 14, yy + 18], fill=C_S); dr.text((xs + 22, yy), "%s (%s)  %5.1f N" % (rm.get("active", "pad"), rm["kind"], rm["f"]), fill=INK, font=font(17)); yy += 24
        dr.ellipse([xs, yy + 4, xs + 14, yy + 18], fill=(120, 120, 120)); dr.text((xs + 22, yy), "table: support + friction (passive)" if info["yaw"] else "table edge: pivot (passive, sticks)", fill=INK, font=font(17)); yy += 24
        if rm.get("has_fix") or rm["wall"]:
            dr.ellipse([xs, yy + 4, xs + 14, yy + 18], fill=C_FIX); dr.text((xs + 22, yy), "%s (passive)  %5.1f N" % (rm.get("fix_name", "wall"), rm.get("f_fix", 0.0)), fill=INK, font=font(17)); yy += 24
        dr.text((xs, yy + 6), "same W / V / M, different contacts", fill=INK2, font=font(15))
        frames.append(np.asarray(im))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    timeline_figure(lmeta, rmeta, info, str(out).replace(".mp4", "_timeline.png"))
    imageio.mimwrite(out, frames, fps=fps, codec="libx264", quality=8, macro_block_size=1)
    Image.fromarray(frames[int(0.5 * n)]).save(str(out).replace(".mp4", "_poster.jpg"), quality=85)
    print("wrote", out, n, "frames")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard", type=int, required=True); ap.add_argument("--row", type=int, required=True); ap.add_argument("--teacher", required=True, help="teacher dir (teacher_record.json)")
    ap.add_argument("--teacher-spec", required=True); ap.add_argument("--run", required=True); ap.add_argument("--method", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=240); ap.add_argument("--fps", type=int, default=24); ap.add_argument("--backend", default="physx_cpu"); ap.add_argument("--env-idx", type=int, default=None)
    ap.add_argument("--task", default=""); ap.add_argument("--pre", type=float, default=0.7); ap.add_argument("--post", type=float, default=0.35)
    ap.add_argument("--plan-npy", default=None, help="execute this (K, 8) plan instead of the stored one")
    ap.add_argument("--phase", type=int, default=None, help="phase_id of the teacher spec to show (default: the phase with the largest angle)")
    a = ap.parse_args()
    global PLAN_OVERRIDE
    if a.plan_npy:
        PLAN_OVERRIDE = np.load(a.plan_npy)
    row = load_row(ROOT / "data" / f"train-{a.shard:05d}.parquet", a.row)
    rec = json.loads((Path(a.teacher) / "teacher_record.json").read_text())
    spec = json.loads(Path(a.teacher_spec).read_text())
    phase = next(p for p in spec["phases"] if p["phase_id"] == a.phase) if a.phase is not None else max(spec["phases"], key=lambda p: p["V"]["angle_rad"])
    d = json.loads((Path(a.run) / "plans.json").read_text())
    if d.get("config"):
        os.environ["BDEX_CONFIG"] = str(Path(d["config"]).resolve())      # scene variant the plan was made in
    spec_s = (d.get("wvm_specs") or {}).get(a.method) or (d.get("wvm_specs") or {}).get("wvm_task_WVM")
    Ws = (spec_s or {}).get("phases", [{}])[0].get("W_required", {})
    if not Ws:                                   # runs that predate the WVM specs: the student's requirement from the task description
        from bdex.contact_redistribution.wvm import wvm_from_task
        from bdex.envs.cube_contact_transfer import load_config
        cub = load_config()["cuboids"][d["cuboid"]]; dims0 = [cub[k] for k in "LWH"]
        if d.get("goal"):
            _, ax_, ang_ = d["goal"].split(":"); ax = np.array([float(ax_ == c) for c in "xyz"]) * np.sign(float(ang_)); ang = abs(np.deg2rad(float(ang_))); gt = "flip"
        else:
            ax = np.array([0, 0, 1.0]); ang = np.deg2rad(float(d.get("goal_yaw_deg", 90))); gt = "yaw"
        Ws = wvm_from_task(gt, ax, ang, dims0, cub["mass"], d["wall"]).phases[0]["W_required"]
    cache = Path(a.out).with_suffix(".teacher.npz")
    if cache.exists():
        z = np.load(cache, allow_pickle=True); left, lmeta, lsegs = list(z["frames"]), list(z["meta"]), [list(x) for x in z["segs"]]; az = z["az"] if z["az"].size else None
    else:
        left, lmeta, lsegs, az = teacher_frames(row, rec, phase, a.pre, a.post)
        np.savez_compressed(cache, frames=np.stack(left), meta=np.array(lmeta, dtype=object), segs=np.array(lsegs, dtype=object), az=np.asarray(az if az is not None else []))
    goal_deg = abs(float(d["goal"].split(":")[-1])) if d.get("goal") else float(d.get("goal_yaw_deg", 90))
    from bdex.envs.cube_contact_transfer import load_config
    cub = load_config()["cuboids"][d["cuboid"]]; dims_s = [cub[k] for k in "LWH"]; mass_s = cub["mass"]
    right, rmeta, rsegs = student_frames(a.run, a.method, a.backend, env_idx=a.env_idx, goal_deg=goal_deg, az=az)
    li, ri = warp(lsegs, a.n), warp(rsegs, a.n)
    dur = a.n / a.fps
    traj = next((w for w in rec.get("notes", "").split() if w.startswith("traj_")), rec.get("name", ""))
    info = dict(traj=traj, method=a.method, yaw=abs(float(phase["V"]["axis_world"][2])) > 0.7, task=a.task or (d.get("goal") or "yaw %d deg" % d.get("goal_yaw_deg", 90)),
                goal_deg=abs(float(d["goal"].split(":")[-1])) if d.get("goal") else float(d.get("goal_yaw_deg", 90)), axis=str(np.round(phase["V"]["axis_world"], 1).tolist()),
                obj_t="%.1f cm box, %.2f kg" % (100 * max(rec["object_dims"]), rec["mass"]), obj_s="%.1f cm box, %.2f kg" % (100 * max(dims_s), mass_s),
                tau_req_t=max(phase["W_required"].get("tau_min", 0.0), 1e-3), tau_req_s=max(Ws.get("tau_min", 1e-3), 1e-3), ratio_s=min(4.0, Ws.get("tau_max", 3 * Ws.get("tau_min", 1)) / max(Ws.get("tau_min", 1e-3), 1e-3)),
                speed_t="x%.2f" % ((lmeta[-1]["t"] - lmeta[0]["t"]) / dur), speed_s="x%.2f" % ((rmeta[-1]["t"] - rmeta[0]["t"]) / dur))
    compose([left[i] for i in li], [lmeta[i] for i in li], [right[i] for i in ri], [rmeta[i] for i in ri], info, a.out, fps=a.fps)
    ff = [m.get("f_fix", 0.0) for m in rmeta]
    side = dict(run=a.run, method=a.method, env_idx=a.env_idx, fixture=rmeta[0].get("fix_name") if rmeta[0].get("has_fix") else None,
                max_fixture_force_N=float(max(ff) if ff else 0.0), frames_with_fixture_contact=int(sum(f > 0.3 for f in ff)), frames=len(ff),
                success=bool(rmeta[-1].get("success", False)))
    Path(a.out).with_suffix(".json").write_text(json.dumps(side, indent=1)); print("fixture summary", side, flush=True)


if __name__ == "__main__":
    main()
