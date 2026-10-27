"""Result video for one planned student strategy: teacher (DexCanvas kinematic replay with measured finger forces, or the
human video) next to the student rollout (re-simulated, CPU PhysX), phase-aligned by DTW on the object poses, and the
frame-by-frame comparison of motion (V), contact mode (M) and manipulator wrench (W) underneath.

Student overlays: orange outline = where the teacher's object is at the aligned instant (reference pose), orange dashed
trail = teacher object path, blue trail = student object path, blue dot/arrow = robot contact force, green = fixture force.
  python scripts/gct/render_result.py results/gct/runs/<teacher>/<student>/<arm>_s<seed> [--out file.mp4]
"""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

import imageio.v2 as imageio
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation as R

from bdex.gct import reference as rf
from bdex.gct.motion import ROT_NAMES, SUPPORT_NAMES, similarity, wxyz_to_R
from bdex.gct.objects import REPO, load_object

W_, H_ = 1920, 1080
PW, PH = 952, 536                           # scene panels
TOP = 64
BLUE, ORANGE, GREEN, GREY = (40, 110, 210), (232, 110, 40), (30, 160, 80), (90, 90, 90)


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


PLAN = _load(REPO / "scripts/gct/plan.py", "gct_plan")
GAL = _load(REPO / "scripts/dexcanvas/render_gallery.py", "render_gallery")
font = GAL.font


def cam_basis(eye, tgt):
    f = np.asarray(tgt, float) - eye; f /= np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); d = np.cross(f, r)
    return f, r, d


def projector(eye, tgt, w, h, fovy):
    eye = np.asarray(eye, float); f, r, d = cam_basis(eye, tgt); fl = 0.5 * h / np.tan(0.5 * fovy)
    def proj(p):
        v = np.asarray(p, float) - eye; z = v @ f
        if z <= 1e-4:
            return None
        return (w / 2 + fl * (v @ r) / z, h / 2 + fl * (v @ d) / z)
    return proj


def outline(draw, proj, pts, col, width=3, dash=False):
    uv = [proj(p) for p in pts]; uv = np.array([u for u in uv if u is not None])
    if len(uv) < 3:
        return
    hull = ConvexHull(uv); poly = [tuple(uv[i]) for i in hull.vertices] + [tuple(uv[hull.vertices[0]])]
    if dash:
        for a, b in zip(poly[:-1], poly[1:]):
            n = int(max(2, np.hypot(b[0] - a[0], b[1] - a[1]) / 8))
            for k in range(0, n, 2):
                s, e = k / n, min(1, (k + 1) / n)
                draw.line([(a[0] + s * (b[0] - a[0]), a[1] + s * (b[1] - a[1])), (a[0] + e * (b[0] - a[0]), a[1] + e * (b[1] - a[1]))], fill=col, width=width)
    else:
        draw.line(poly, fill=col, width=width)


def polyline(draw, proj, P, col, width=2, dash=False):
    uv = [proj(p) for p in P]; uv = [u for u in uv if u is not None]
    if len(uv) < 2:
        return
    if dash:
        for k in range(0, len(uv) - 1, 2):
            draw.line([uv[k], uv[k + 1]], fill=col, width=width)
    else:
        draw.line(uv, fill=col, width=width)


def visible(img, proj, Rk, pk, obj, every=7):
    """Fraction of the object's projected hull points that land on coloured pixels (objects are coloured; robot, table and
    background are grey): how much of the object a view shows. A dark grey object (the puck) counts its dark pixels instead:
    robot, table and backdrop are light, and the dark background cannot lie in front of the object."""
    a = np.asarray(img); h, w = a.shape[:2]; n = 0; c = 0; dark = float(np.dot(obj.color[:3], [0.3, 0.6, 0.1])) < 0.35
    for x in Rk.apply(obj.hull_pts[::every]) + pk:
        uv = proj(x)
        if uv is None or not (0 <= uv[0] < w and 0 <= uv[1] < h):
            continue
        px = a[int(uv[1]), int(uv[0])].astype(int); n += 1
        c += int(px.max() < 90) if dark else int(px.max() - px.min() > 28)
    return c / n if n else 0.0


def force_arrow(draw, proj, p, f, col, label, scale=0.006, cap=0.09):
    m = float(np.linalg.norm(f))
    if not np.isfinite(p).all() or m < 0.3:
        return
    a = proj(p); b = proj(p + f / m * min(scale * m + 0.01, cap))
    if a is None or b is None:
        return
    draw.ellipse([a[0] - 6, a[1] - 6, a[0] + 6, a[1] + 6], fill=col, outline=(255, 255, 255), width=2)
    GAL.arrow(draw, a, b, col, width=4, head=12, label="%s %.1f N" % (label, m))


# ------------------------------------------------------------------------------------------------ teacher panels

class DexTeacher:
    """Kinematic DexCanvas replay (MANO hand URDF, joint order mapped by name) with dataset finger contacts/forces."""

    def __init__(self, meta, cam_eye, cam_tgt):
        import pyarrow.parquet as pq
        import sapien
        self.sapien = sapien
        ROOT = GAL.ROOT
        self.row = pq.ParquetFile(ROOT / "data" / f"train-{meta['shard']}.parquet").read_row_group(int(meta["row"])).to_pylist()[0]
        hand = self.row["hands"][0]; obj = self.row["objects"][0]
        hands = json.loads((ROOT / "assets" / "manifest.json").read_text())["hands"]
        have = [h for h in hands if (ROOT / "assets" / "hands" / h["shape_id"] / "mano_hand.urdf").exists()]
        shape = min(have, key=lambda h: np.linalg.norm(np.asarray(h["mano_shape"]) - np.asarray(hand["mano_shape"])))["shape_id"]
        self.ts = np.asarray(self.row["timestamps_s"]) - self.row["timestamps_s"][0]
        self.pos = np.asarray(obj["position_world_m"]); self.rot = R.from_rotvec(np.asarray(obj["rotation_world_rotvec_rad"]))
        self.z_table = float(meta["z_table_dataset"]); self.t_off = float(meta["t_offset"])
        sc = sapien.Scene(); sc.set_ambient_light([0.45, 0.45, 0.45]); sc.add_directional_light([0.3, -0.5, -1], [1.8, 1.8, 1.8], shadow=True)
        g = sc.create_actor_builder(); g.add_box_visual(half_size=[2, 2, 0.005], material=sapien.render.RenderMaterial(base_color=[0.86, 0.86, 0.84, 1]))
        g.initial_pose = sapien.Pose(p=[0, 0, self.z_table - 0.005]); g.build_static()
        ld = sc.create_urdf_loader(); ld.fix_root_link = True
        self.art = ld.load(str(ROOT / "assets" / "hands" / shape / "mano_hand.urdf"))
        ref = next(h for h in hands if h["shape_id"] == shape)["joint_names"]
        self.perm = [ref.index(j.name) for j in self.art.get_active_joints()]
        ob = sc.create_actor_builder()
        ob.add_visual_from_file(str(ROOT / "assets" / "objects" / obj["category"] / "mesh.stl"), material=sapien.render.RenderMaterial(base_color=[0.80, 0.45, 0.30, 1]))
        self.obj = ob.build_kinematic()
        self.cam = sc.add_camera("c", width=PW, height=PH, fovy=0.9, near=0.01, far=5)
        self.eye, self.tgt = np.asarray(cam_eye) + [0, 0, self.z_table], np.asarray(cam_tgt) + [0, 0, self.z_table]
        self.cam.set_entity_pose(GAL.look_at(self.eye, self.tgt))
        self.proj = projector(self.eye, self.tgt, PW, PH, 0.9)
        self.scene = sc; self.hand = hand

    def prerender(self, t_grid):
        self.t_grid = np.asarray(t_grid); self.cache = [self._render(t) for t in self.t_grid]

    def frame(self, t_ref):
        return self.cache[int(np.clip(np.searchsorted(self.t_grid, t_ref), 0, len(self.t_grid) - 1))].copy()

    def _render(self, t_ref):
        t = t_ref + self.t_off; i = int(np.clip(np.searchsorted(self.ts, t), 0, len(self.ts) - 1))
        self.art.set_qpos(np.asarray(self.hand["urdf_dof"][i], float)[self.perm])
        q = self.rot[i].as_quat(); self.obj.set_pose(self.sapien.Pose(p=self.pos[i], q=[q[3], q[0], q[1], q[2]]))
        self.scene.update_render(); self.cam.take_picture()
        im = Image.fromarray((np.clip(self.cam.get_picture("Color")[..., :3], 0, 1) * 255).astype(np.uint8)); dr = ImageDraw.Draw(im)
        j0 = np.searchsorted(self.ts, self.t_off)
        polyline(dr, self.proj, self.pos[j0:i + 1:3], ORANGE, 3)
        for cc in self.row["contacts"][i]:
            f = next((k for k in GAL.COL if cc["joint_name"].startswith(k)), None)
            if f is None or not cc["points"]:
                continue
            P = np.array([p["position_world_m"] for p in cc["points"]]); F = np.array([p["normal_force_world_n"] for p in cc["points"]])
            w = np.linalg.norm(F, axis=1) + 1e-6
            force_arrow(dr, self.proj, (P * w[:, None]).sum(0) / w.sum(), F.sum(0), GAL.COL[f], f, scale=0.004, cap=0.07)
        return im


def _teacher_frames(meta, eye, tgt, grid):
    t = DexTeacher(meta, eye, tgt)
    return [np.asarray(t._render(x)) for x in grid]


class CachedTeacher:
    def __init__(self, grid, frames):
        self.grid, self.frames = np.asarray(grid), frames

    def frame(self, t_ref):
        return Image.fromarray(self.frames[int(np.clip(np.searchsorted(self.grid, t_ref), 0, len(self.grid) - 1))])


class VideoTeacher:
    def __init__(self, meta):
        self.rd = imageio.get_reader(str(REPO / "results/gct/teachers" / meta.get("track", "ball_video") / "overlay.mp4"))
        self.fps = self.rd.get_meta_data()["fps"]; self.n = self.rd.count_frames(); self.t_off = float(meta["t_offset"])

    def frame(self, t_ref):
        k = int(np.clip(round((t_ref + self.t_off) * self.fps), 0, self.n - 1))
        im = Image.fromarray(self.rd.get_data(k)).convert("RGB")
        im.thumbnail((PW, PH)); c = Image.new("RGB", (PW, PH), (20, 20, 20)); c.paste(im, ((PW - im.width) // 2, (PH - im.height) // 2))
        return c


# ------------------------------------------------------------------------------------------------ plots

def make_plots(series, ts, sim, T_ref, out_png):
    """Static comparison plots against student time; returns the pixel mapping of the time axis."""
    fig = plt.figure(figsize=(W_ / 100, (H_ - TOP - PH - 12) / 100), dpi=100)
    gs = fig.add_gridspec(1, 4, width_ratios=[1.1, 1.1, 1.1, 0.85], left=0.045, right=0.99, top=0.88, bottom=0.14, wspace=0.28)
    tS, tT = series["tS"], series["tT"]
    ax = fig.add_subplot(gs[0]); ax.set_title("V  object motion (aligned frame by frame)", fontsize=11, loc="left")
    ax.plot(tS, series["angT"], color=np.array(ORANGE) / 255, lw=2.2, label="teacher rotation (deg)")
    ax.plot(tS, series["angS"], color=np.array(BLUE) / 255, lw=2.2, label="student rotation (deg)")
    ax2 = ax.twinx(); ax2.plot(tS, series["dispT"], "--", color=np.array(ORANGE) / 255, lw=1.4); ax2.plot(tS, series["dispS"], "--", color=np.array(BLUE) / 255, lw=1.4)
    ax2.set_ylabel("displacement (cm), dashed", fontsize=9); ax.set_ylabel("rotation from start (deg)", fontsize=9); ax.legend(fontsize=8, loc="upper left")
    ax.set_xlabel("student time (s)", fontsize=9)
    ax = fig.add_subplot(gs[1]); ax.set_title("W  manipulator wrench (student: 0.25 s average)", fontsize=11, loc="left")
    ax.plot(tS, series["FT"], color=np.array(ORANGE) / 255, lw=2, label="teacher |F| (N)"); ax.plot(tS, series["FS"], color=np.array(BLUE) / 255, lw=2, label="student |F| (N)")
    ax.plot(tS, series["tauT"], ":", color=np.array(ORANGE) / 255, lw=2, label="teacher torque on axis (N cm)")
    ax.plot(tS, series["tauS"], ":", color=np.array(BLUE) / 255, lw=2, label="student torque on axis (N cm)")
    ax.legend(fontsize=7.5, loc="upper left"); ax.set_xlabel("student time (s)", fontsize=9)
    ax = fig.add_subplot(gs[2]); ax.set_title("M  contact mode (teacher row above student row)", fontsize=11, loc="left")
    cm = plt.get_cmap("tab10"); OFF = [0, 4, 6]          # colour offsets per mode component (support 0-3, manipulator 4-5, rotation 6-8)
    rows = [("support", 0, SUPPORT_NAMES), ("manipulator", 1, ["off", "on"]), ("rotation", 2, ROT_NAMES)]
    for r, (lab, c, names) in enumerate(rows):
        for who, y0, M in (("T", 2 * (2 - r) + 1, series["mT"]), ("S", 2 * (2 - r), series["mS"])):
            ax.scatter(tS, np.full(len(tS), y0), c=[cm(int(v) + OFF[c]) for v in M[:, c]], s=22, marker="s")
    ax.set_yticks(range(6)); ax.set_yticklabels(["S rot", "T rot", "S manip", "T manip", "S support", "T support"], fontsize=8)
    ax.set_xlabel("student time (s)", fontsize=9)
    hs = [plt.Line2D([], [], marker="s", ls="", color=cm(i + OFF[c]), label="%s: %s" % (lab, n)) for lab, c, names in rows for i, n in enumerate(names)]
    ax = fig.add_subplot(gs[3]); ax.axis("off")
    ax.legend(handles=hs, fontsize=7.5, ncol=2, loc="lower left", bbox_to_anchor=(-0.05, -0.12), frameon=False, title="mode colours", title_fontsize=8)
    txt = ("similarity to the teacher\n(whole rollout, DTW-aligned)\n\n"
           "V  mean pose error  %.1f cm, %.0f deg\n    final  %.1f cm, %.0f deg\n    V score %.2f\n\n"
           "M  mode agreement  %.0f %%\n    (support %.0f, manip. %.0f, rot. %.0f %%)\n\n"
           "W  cos(force) %.2f   cos(torque) %.2f\n    W score %.2f") % (
        sim["pos_err_cm"], sim["rot_err_deg"], sim["final_pos_cm"], sim["final_rot_deg"], sim["V_score"], 100 * sim["M_score"],
        100 * sim["M_support"], 100 * sim["M_manip"], 100 * sim["M_rot"], sim["W_cosF"], sim["W_cosTau"], sim["W_score"])
    ax.text(0.0, 1.02, txt, va="top", fontsize=9.5, family="DejaVu Sans")
    fig.savefig(out_png); plt.close(fig)
    # time axis -> pixel x for the first three panels
    xs = []
    for k in range(3):
        bb = fig.axes[[0, 2, 3][k]].get_position() if False else None
    return fig


def _sight_blocked(eye, tgt, fixtures):
    from bdex.gct.planner import in_boxes
    P = np.linspace(eye, tgt, 60)[5:-3]
    return bool(fixtures) and bool(in_boxes(P, fixtures, 0.003).any())


def camera_for(T_ref, obj, contact_dirs=None, fixtures=(), el_deg=42.0, scale=1.0, az_offset=0.0):
    """Camera on the far side of the object from where the robot touches it (the object hides the gripper tip, not the
    other way round); raised until it sees over the fixtures. Without a dominant contact side: side view from -y."""
    X = np.concatenate([wxyz_to_R(T_ref["quat"][k]).apply(obj.hull_pts) + T_ref["pos"][k] for k in range(0, len(T_ref["t"]), 5)])
    c = 0.5 * (X.min(0) + X.max(0)); ext = float(np.max(X.max(0) - X.min(0)))
    tgt = c + [0, 0, 0.01]; d = scale * float(np.clip(1.5 * ext + 0.25, 0.35, 0.8))
    u = np.mean(contact_dirs, 0) if contact_dirs is not None and len(contact_dirs) else np.zeros(2)
    az = (float(np.arctan2(-u[1], -u[0])) if np.linalg.norm(u) > 0.01 else np.deg2rad(-90)) + az_offset
    for el in np.deg2rad(np.arange(el_deg, 76, 6)):
        eye = tgt + d * np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
        if not _sight_blocked(eye, tgt, fixtures):
            break
    return eye, tgt


def teacher_only(name, out, slow=2.0, fps=20):
    """Teacher clip on its own timeline (x1/slow), same framing as the student clips with theta = 0."""
    import multiprocessing as mp
    ref0, meta = rf.load(name); obj = load_object(meta["object"])
    if meta["source"] != "dexcanvas":
        import shutil; shutil.copy(REPO / "results/gct/teachers" / meta.get("track", "ball_video") / "overlay.mp4", out); return
    sxy = PLAN.start_xy_for(ref0, 0.0); T_ref = rf.retarget(ref0, 0.0, sxy); eye, tgt = camera_for(T_ref, obj)
    p0 = ref0["pos"][0]; inv = lambda p: np.asarray(p) - [sxy[0], sxy[1], 0] + [p0[0], p0[1], 0]
    grid = np.arange(0, T_ref["t"][-1] + 1e-6, 1.0 / (fps * slow))
    with mp.get_context("spawn").Pool(1) as pl:
        frames = pl.apply(_teacher_frames, (meta, inv(eye).tolist(), inv(tgt).tolist(), grid))
    w = imageio.get_writer(str(out), fps=fps, codec="libx264", quality=7, macro_block_size=1)
    for t, f in zip(grid, frames):
        im = Image.fromarray(f); d = ImageDraw.Draw(im); d.rectangle([0, PH - 30, PW, PH], fill=(255, 255, 255))
        d.text((8, PH - 26), "TEACHER %s (%s)  t = %.2f s  x%.1f  kinematic replay, dataset finger forces" % (name, meta.get("traj", ""), t, 1 / slow), fill=(30, 30, 30), font=font(15))
        w.append_data(np.asarray(im))
    w.close()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--out", default=None); ap.add_argument("--fps", type=int, default=20)
    ap.add_argument("--find-strict", type=int, default=0, help="try up to N starts (strict held-out first) and render the first strict one")
    ap.add_argument("--heldout", type=int, default=-1, help="render held-out start k (noise 1.0, seed 1e6 + k) instead of the nominal start")
    ap.add_argument("--teacher-only", action="store_true"); ap.add_argument("--stride", type=int, default=2, help="record every n-th control step (video plays n x faster)")
    a = ap.parse_args()
    if a.teacher_only:
        out = Path(a.out or REPO / "results/gct/media" / f"teacher_{a.run}.mp4"); out.parent.mkdir(parents=True, exist_ok=True)
        teacher_only(a.run, out); print("wrote", out); return
    run = Path(a.run); best = json.loads((run / "best.json").read_text()); ho = json.loads((run / "heldout.json").read_text())
    parts = run.parts; teacher, student, arm = parts[-3], parts[-2], parts[-1].split("_s")[0]
    ref0, meta = rf.load(teacher); obj = load_object(meta["object"])
    th = np.deg2rad(best["theta_deg"])
    src = PLAN.goal_reference(ref0) if arm == "goal" else ref0
    sxy = PLAN.start_xy_for(src, th)
    ref = rf.retarget(src, th, sxy); T_ref = rf.retarget(ref0, th, sxy)
    fx = best["fixtures"]; st = best["student"]
    from bdex.gct.students import project_inplace, project_table, project_to_walls
    if best.get("inplace"):                         # the executed reference pivots in place (non-prehensile adaptation)
        ref = project_inplace(ref, obj)
    elif best.get("project_table"):                   # the executed reference was lowered onto the table (non-prehensile student)
        ref = project_table(ref, obj)
    if best.get("project"):                         # ... and shifted onto the walls where it needed support
        ref = project_to_walls(ref, obj, fx)
    # ---------------- camera: from the stored nominal trace, perpendicular to the robot's contact side, on the free side of the scene
    cdirs = None
    if (run / "best_trace.npz").exists():
        z = np.load(run / "best_trace.npz"); cr = z["c_robot"]; ok_ = np.isfinite(cr).all(1)
        cdirs = (cr[ok_] - z["p"][ok_])[:, :2] if ok_.any() else None
    # main view: high (62 deg) when the plan only pushes (a side push hides the object from a low camera), low side view when it
    # grasps (the gripper sits on top of the object); the inset shows the other one
    grasping = "grasp" in best["kinds"]
    eye, tgt = camera_for(T_ref, obj, None if grasping else cdirs, best["fixtures"], el_deg=24.0 if grasping else 38.0)
    eyes = [eye, camera_for(T_ref, obj, None, best["fixtures"], el_deg=72.0, scale=1.3)[0],
            camera_for(T_ref, obj, cdirs, best["fixtures"], el_deg=28.0, scale=1.15, az_offset=np.pi / 2)[0]]
    # ---------------- teacher panel
    if meta["source"] == "dexcanvas":
        A_R = R.from_euler("z", th); p0 = ref0["pos"][0]
        inv = lambda p: A_R.inv().apply(np.asarray(p) - [sxy[0], sxy[1], 0]) + [p0[0], p0[1], 0]
        import multiprocessing as mp
        grid = np.arange(0, T_ref["t"][-1] + 1e-6, 1 / 30)
        with mp.get_context("spawn").Pool(1) as pl:          # own process: SAPIEN allows one render device per process
            cache = pl.apply(_teacher_frames, (meta, inv(eye).tolist(), inv(tgt).tolist(), grid))
        teach = CachedTeacher(grid, cache)
    else:
        teach = VideoTeacher(meta)
    # ---------------- re-simulate the best plan with rendering
    import gymnasium as gym
    import torch
    import bdex.gct.env  # noqa
    from bdex.gct.controller import run_episode
    from bdex.gct.effectors import Effector
    from bdex.gct.students import env_effector
    mk_env = lambda: gym.make("GCT-v0", obj=meta["object"], fixtures=fx, effector=env_effector(st["effector"]), num_envs=1, obs_mode="state",
                              control_mode="pd_ee_delta_pose", sim_backend="physx_cpu", render_backend="sapien_cpu", render_mode="rgb_array",
                              render_size=(PW, PH), cam=tuple(x for e in eyes for x in (e.tolist(), tgt.tolist())))
    if a.find_strict:
        # contact-rich rollouts are not bit-reproducible across simulator instances (the planner's pool reuses one env per worker):
        # re-simulate candidate starts here (strict held-out starts first) and show the first that is strict in this simulator
        from bdex.gct.students import episode_steps, start_with_noise
        from bdex.gct.motion import tracking_success
        Hh = ho["rollouts"]; strict_k = lambda h: h["success"] and h["max_pos_cm"] <= 5.0 and h["max_rot_deg"] <= 30.0
        cands = sorted(range(len(Hh)), key=lambda k: (not strict_k(Hh[k]), Hh[k]["max_rot_deg"])) + [-1]
        T0 = dict(t=T_ref["t"], pos=T_ref["pos"], quat=T_ref["quat"], modes=ref0["modes"], W=T_ref["W"])
        ek = "jaw_push" if (best.get("no_grasp") and st["effector"] == "jaw") else st["effector"]
        a.heldout = -2
        for k in cands[:a.find_strict]:
            e_ = mk_env(); u_ = e_.unwrapped
            if k >= 0:
                u_.set_start(*start_with_noise({q: ref[q] for q in ("t", "pos", "quat")}, 10 ** 6 + k, 1.0)); e_.reset(seed=10 ** 6 + k)
            else:
                u_.set_start(ref["pos"][0], ref["quat"][0]); e_.reset(seed=0)
            tr_ = run_episode(e_, Effector(ek), obj, {q: ref[q] for q in ("t", "pos", "quat")}, best["plan"], fx, max_steps=episode_steps(best["plan"]))
            e_.close()
            sm = similarity(T0, PLAN.student_series(tr_, obj))
            ok = tracking_success(sm, failed=tr_["fail"] in ("explosion", "fell", "unsafe_force")) and sm["max_pos_cm"] <= 5.0 and sm["max_rot_deg"] <= 30.0
            print("find-strict: start %d -> largest error %.1f cm %.0f deg, final %.1f cm %.0f deg, fail '%s', strict %s" % (
                k, sm["max_pos_cm"], sm["max_rot_deg"], sm["final_pos_cm"], sm["final_rot_deg"], tr_["fail"], ok), flush=True)
            if ok:
                a.heldout = k; break
        if a.heldout == -2:
            print("find-strict: no strict rollout in this simulator; not rendered", flush=True); return
    env = mk_env()
    u = env.unwrapped
    if a.heldout >= 0:                                # one of the held-out starts (same noise and seed as plan.py's held-out test)
        from bdex.gct.students import start_with_noise
        u.set_start(*start_with_noise({k: ref[k] for k in ("t", "pos", "quat")}, 10 ** 6 + a.heldout, 1.0)); env.reset(seed=10 ** 6 + a.heldout)
    else:
        u.set_start(ref["pos"][0], ref["quat"][0]); env.reset(seed=0)
    frames, rec_steps, cnt = [], [], [0]
    def rec(u_, m, tr):                               # every a.stride-th control step, kept as JPEG in memory (long rollouts)
        import io
        cnt[0] += 1
        if (cnt[0] - 1) % a.stride:
            return
        rec_steps.append(cnt[0] - 1)
        b = io.BytesIO(); Image.fromarray(env.render()[0].cpu().numpy().astype(np.uint8)).save(b, "JPEG", quality=92); frames.append(b.getvalue())
    plan = best["plan"]
    from bdex.gct.students import episode_steps
    eff_kind = "jaw_push" if (best.get("no_grasp") and st["effector"] == "jaw") else st["effector"]
    tr = run_episode(env, Effector(eff_kind), obj, {k: ref[k] for k in ("t", "pos", "quat")}, plan, fx,
                     max_steps=episode_steps(plan), record=rec)
    env.close()
    S = PLAN.student_series(tr, obj)
    T = dict(t=T_ref["t"], pos=T_ref["pos"], quat=T_ref["quat"], modes=ref0["modes"], W=T_ref["W"])
    sim = similarity(T, S)
    # student time -> aligned teacher time (monotone, from the DTW path)
    tS_path, tT_path = np.array(sim["series"]["t_student"]), np.array(sim["series"]["t_teacher"])
    o = np.argsort(tS_path, kind="stable"); tS_u, idx = np.unique(tS_path[o], return_index=True); tT_u = np.maximum.accumulate(tT_path[o][idx])
    tmap = lambda ts: float(np.interp(ts, tS_u, tT_u))
    tS = S["t"]; tT = np.array([tmap(x) for x in tS])
    iT = np.searchsorted(T_ref["t"], tT).clip(0, len(T_ref["t"]) - 1)
    RT, RS = wxyz_to_R(T_ref["quat"]), wxyz_to_R(S["quat"])
    # task axis: dominant direction of the teacher's rotation increments (a swing that returns still has one)
    inc_T = (RT[1:] * RT[:-1].inv()).as_rotvec()
    axis = np.linalg.svd(inc_T, full_matrices=False)[2][0] if np.abs(inc_T).sum() > 1e-6 else np.array([0, 0, 1.0])
    cum = np.cumsum(inc_T @ axis)
    if cum[np.argmax(np.abs(cum))] < 0:
        axis = -axis
    def ang(Rs):     # signed cumulative rotation about the task axis (unwrapped), deg
        inc = (Rs[1:] * Rs[:-1].inv()).as_rotvec() @ axis
        return np.degrees(np.concatenate([[0], np.cumsum(inc)]))
    angT_full = ang(RT); angS = ang(RS)
    WT = T_ref["W"][iT]
    WS = np.stack([np.convolve(S["W"][:, c], np.ones(5) / 5, mode="same") for c in range(6)], 1)   # 0.25 s moving average (plot only)
    series = dict(tS=tS, tT=tT, angT=angT_full[iT], angS=angS, dispT=100 * np.linalg.norm(T_ref["pos"][iT] - T_ref["pos"][0], axis=1),
                  dispS=100 * np.linalg.norm(S["pos"] - S["pos"][0], axis=1), FT=np.linalg.norm(WT[:, :3], axis=1), FS=np.linalg.norm(WS[:, :3], axis=1),
                  tauT=100 * WT[:, 3:] @ axis, tauS=100 * WS[:, 3:] @ axis, mT=np.asarray(ref0["modes"])[iT], mS=np.asarray(S["modes"]))
    out = Path(a.out) if a.out else REPO / "results" / "gct" / "media" / f"{teacher}__{student}__{run.name}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    png = out.with_suffix(".plots.png")
    fig = make_plots(series, tS, sim, T_ref, png)
    plots = Image.open(png).convert("RGB")
    axs = fig.axes
    px = [(ax_.get_position().x0 * W_, ax_.get_position().x1 * W_, ax_.get_xlim()) for ax_ in (axs[0], axs[2], axs[3])]
    projs = [projector(e, tgt, PW, PH, 0.9) for e in eyes]; proj = projs[0]
    Tpath = T_ref["pos"]
    vid = imageio.get_writer(str(out), fps=a.fps, codec="libx264", quality=7, macro_block_size=1)
    vid_s = imageio.get_writer(str(out.with_name(out.stem + "_student.mp4")), fps=a.fps, codec="libx264", quality=7, macro_block_size=1)
    short = dict(cube_tumble="cube tumble (DexCanvas 9611)", ball_spin="ball 360 deg turn (human video)", cyl_lift="cylinder pick-swing-place (DexCanvas 82452)",
                 bowl_tilt="bowl drag and rim tilt (DexCanvas 94789)", puck_turn="puck one full turn (human video)")[teacher]
    head = "%s  ->  %s   [%s]" % (short, st["label"], {"goal": "goal-only", "V": "teacher motion V", "VM": "teacher motion + modes (V, M)", "VMW": "teacher V, M + wrench W"}[arm])
    Hh = ho["rollouts"]; n_strict = sum(h["success"] and h["max_pos_cm"] <= 5.0 and h["max_rot_deg"] <= 30.0 for h in Hh)
    sub = "plan: %s   |   held-out success %d/%d (strict %d)   |   shown: %s   |   retargeting yaw %.0f deg   |   teacher left, PhysX student right" % (
        " -> ".join(best["kinds"]), round(ho["summary"]["success_rate"] * ho["summary"]["n"]), ho["summary"]["n"], n_strict,
        ("held-out start %d" % a.heldout if a.heldout >= 0 else "nominal start") + (", re-simulated, strict" if a.find_strict else ""), best["theta_deg"])
    cur, streak = 0, 0
    for j, k in enumerate(rec_steps):
        k = min(k, len(tS) - 1)
        im = Image.new("RGB", (W_, H_), (250, 250, 248)); dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, W_, TOP], fill=(29, 28, 25))
        dr.text((14, 6), head, fill=(255, 255, 255), font=font(21, True)); dr.text((14, 36), sub, fill=(215, 215, 215), font=font(15))
        tp = teach.frame(tT[k]); im.paste(tp, (4, TOP + 4))
        import io
        both = Image.open(io.BytesIO(frames[j])).convert("RGB")
        views = [both.crop((i * PW, 0, (i + 1) * PW, PH)) for i in range(both.width // PW)]
        RTk = wxyz_to_R(T_ref["quat"][iT[k]])
        # main view = the camera in which most of the object is visible (switch after 5 frames of a clear advantage); inset = best other
        vis = [visible(v, projs[i], RS[k], S["pos"][k], obj) for i, v in enumerate(views)]
        bi = int(np.argmax(vis))
        if j == 0:
            cur = bi
        elif bi != cur and vis[bi] > vis[cur] + 0.2:
            streak += 1
            if streak >= 5:
                cur, streak = bi, 0
        else:
            streak = 0
        others = [i for i in range(len(views)) if i != cur]
        oi = max(others, key=lambda i: vis[i]) if others else None
        sp, mproj = views[cur], projs[cur]
        ins_img, iproj = (views[oi], projs[oi]) if oi is not None else (None, None)
        ds = ImageDraw.Draw(sp)
        outline(ds, mproj, RTk.apply(obj.hull_pts) + T_ref["pos"][iT[k]], ORANGE, 3, dash=True)
        polyline(ds, mproj, Tpath[: iT[k] + 1: 2], ORANGE, 2, dash=True); polyline(ds, mproj, S["pos"][: k + 1: 2], BLUE, 3)
        if meta["source"] == "dexcanvas":            # where the teacher's hand touched the object, drawn on the student's object
            co = np.asarray(ref0["contact_obj"][iT[k]]); co = co[~np.isnan(co).any(1)] if co.ndim == 2 else np.zeros((0, 3))
            for x in RS[k].apply(co) + S["pos"][k]:
                uv = mproj(x)
                if uv is not None:
                    ds.ellipse([uv[0] - 5, uv[1] - 5, uv[0] + 5, uv[1] + 5], fill=ORANGE, outline=(255, 255, 255), width=2)
            if len(co):
                ds.text((10, PH - 58), "orange dots: teacher's hand contacts (object frame)", fill=ORANGE, font=font(14, True))
        force_arrow(ds, mproj, tr["c_robot"][k], tr["W_robot"][k, :3], BLUE, "robot")
        force_arrow(ds, mproj, tr["c_fixture"][k], tr["W_fixture"][k, :3], GREEN, "fixture")
        if ins_img is not None:                              # the other view as an inset with the same object overlays, upper right corner
            dt = ImageDraw.Draw(ins_img)
            outline(dt, iproj, RTk.apply(obj.hull_pts) + T_ref["pos"][iT[k]], ORANGE, 4, dash=True)
            polyline(dt, iproj, S["pos"][: k + 1: 2], BLUE, 4)
            ins = ins_img.resize((int(PW * 0.4), int(PH * 0.4))); di = ImageDraw.Draw(ins); di.rectangle([0, 0, ins.width - 1, ins.height - 1], outline=(60, 60, 60), width=2)
            di.text((6, 4), "second view", fill=(40, 40, 40), font=font(13, True))
            sp.paste(ins, (PW - ins.width - 6, 44))
        im.paste(sp, (W_ - PW - 4, TOP + 4))
        cl = sp.copy(); dc = ImageDraw.Draw(cl)
        dc.rectangle([0, PH - 30, PW, PH], fill=(255, 255, 255))
        dc.text((8, PH - 26), "%s  |  %s  |  err %.1f cm %.0f deg  |  held-out %d/%d" % (st["label"], " -> ".join(best["kinds"]), e_p if False else 100 * np.linalg.norm(S["pos"][k] - T_ref["pos"][iT[k]]),
                np.degrees((RS[k] * wxyz_to_R(T_ref["quat"][iT[k]]).inv()).magnitude()), round(ho["summary"]["success_rate"] * ho["summary"]["n"]), ho["summary"]["n"]), fill=(30, 30, 30), font=font(15))
        vid_s.append_data(np.asarray(cl))
        for x0, lab, col in ((14, "TEACHER  t = %.2f s (aligned)" % tT[k], ORANGE), (W_ - PW + 6, "STUDENT  t = %.2f s  x%d  %s" % (tS[k], a.stride, tr["phase"][k]), BLUE)):
            dr.rectangle([x0 - 6, TOP + 10, x0 + 380, TOP + 38], fill=(255, 255, 255)); dr.text((x0, TOP + 13), lab, fill=col, font=font(18, True))
        e_p = 100 * np.linalg.norm(S["pos"][k] - T_ref["pos"][iT[k]]); e_r = np.degrees((RS[k] * RTk.inv()).magnitude())
        mm = (series["mT"][k] == series["mS"][k]).mean()
        dr.rectangle([W_ - PW + 2, TOP + PH - 30, W_ - 4, TOP + PH + 4], fill=(255, 255, 255))
        dr.text((W_ - PW + 8, TOP + PH - 26), "now: pose error to teacher %.1f cm, %.0f deg   mode match %d/3   |F| teacher %.1f N, student %.1f N" % (
            e_p, e_r, round(3 * mm), series["FT"][k], series["FS"][k]), fill=(30, 30, 30), font=font(15))
        im.paste(plots, (0, H_ - plots.height))
        for x0, x1, (l0, l1) in px:
            x = x0 + (tS[k] - l0) / (l1 - l0) * (x1 - x0)
            dr.line([(x, H_ - plots.height + 30), (x, H_ - 52)], fill=(200, 30, 30), width=2)
        vid.append_data(np.asarray(im))
    vid.close(); vid_s.close()
    meta_out = dict(similarity={k: v for k, v in sim.items() if k != "series"}, fail=tr["fail"], frames=len(frames), run=str(run),
                    start=int(a.heldout), verified_strict=bool(a.find_strict))
    out.with_suffix(".json").write_text(json.dumps(meta_out, indent=1, default=float))
    print("wrote", out, len(frames), "frames", json.dumps(meta_out["similarity"]))


if __name__ == "__main__":
    main()
