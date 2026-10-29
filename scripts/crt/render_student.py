"""Result video for one CRT student plan: the MANO teacher (left, time-scaled to the student's duration) next to the student
rollout (right, re-simulated in CPU PhysX with rendering), with measured forces: blue = robot / tool on the object, green =
table and fixtures. The header gives the plan's action sequence and its held-out success; the footer the current contact
roles of teacher and student.
  python scripts/crt/render_student.py results/crt/runs/<task>/<student>/<arm>_s<seed> [--start k] [--out clip.mp4]
                                       [--view auto|legacy] [--cams side,side_m,...]

Student view. The rollout is simulated once (no rendering); its recorded sim states are then replayed, which renders
exactly the live frames. --view auto (default): occlusion-free camera choice. Every replayed frame is rendered by small
scoring cameras (VIEWS, preference order AUTO: the original -y side and oblique views, their mirror images from the +y side
with a render-only backdrop there, GCTEnv(backdrop_all_sides=True), and a front view facing the robot). The visible
fraction of the object is measured with SAPIEN's per-actor segmentation: object pixels inside the projected silhouette of
its convex parts / pixel area of the whole silhouette (the robot, the tool and fixtures in front of it all count as covering,
and so does the image border: a part outside the frame is not visible). A frame whose
robot or fixture contact point is covered by an arm link (not the fingers or tool) scores at most 0.5. One camera per clip:
the best worst-decile (10th percentile) score over all frames; near-ties (within 0.05) go to the camera with the fewest
frames below 0.7, then to the earlier camera of AUTO; only if
that camera's worst decile is below 0.7 may the view switch, at most twice, chosen by dynamic programming with segments of
at least 3 s and a per-switch penalty (hysteresis). --view legacy: the original choice (three cameras on the backdrop side,
per-frame colour heuristic GR.visible with hysteresis). Both modes measure the shown view at full resolution and add the
statistics to <out>.json ("view").
"""
from __future__ import annotations

import argparse
import importlib.util
import io
import json
import resource
import time
from pathlib import Path

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import ConvexHull

from bdex.crt import overlay as OV
from bdex.crt.modes import phases, sig_str, signature
from bdex.crt.student import ROLE_KEYS, role_contacts, tag_fixtures
from bdex.crt.tasks import TASKS, evaluate, start_pose
from bdex.gct.motion import wxyz_to_R
from bdex.gct.objects import REPO, load_object


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


GR = _load(REPO / "scripts/gct/render_result.py", "gct_render")
PW, PH = 800, 600
W_, H_ = 2 * PW + 12, PH + 232
OVERLAY = 2                              # clip format: per-body role arrows, role timelines, role mapping (render_pending re-renders older clips)
STRIP_TEACHER = 92                       # the teacher clip's own role strip under its camera image (make_teacher.video)
BLUE, GREEN, ORANGE = (40, 110, 210), (30, 160, 80), (232, 110, 40)

# student cameras: eye offset from the start centre c0 (all aim at c0 + TGT_OFF) and the caption shown on the panel
TGT_OFF = np.array([0.06, 0.0, 0.02])
VIEWS = {
    "side": ((-0.05, -0.62, 0.40), "side view, robot on the left"),
    "side_m": ((-0.05, 0.62, 0.40), "mirrored side view, robot on the right"),
    "oblique": ((0.55, -0.40, 0.38), "oblique view, robot on the left"),
    "oblique_m": ((0.55, 0.40, 0.38), "mirrored oblique view, robot on the right"),
    "front": ((0.68, 0.0, 0.32), "front view, facing the robot"),
    "high": ((-0.10, -0.38, 0.66), "high view, robot on the left"),
}
LEGACY = ("side", "oblique", "high")                            # the original three eyes, all on the backdrop side
AUTO = ("side", "side_m", "oblique", "oblique_m", "front")      # preference order of the automatic choice
SW, SH = 320, 240                                               # scoring cameras
VIS_OK, CAP_COVERED, TIE_TOL = 0.7, 0.5, 0.05
DWELL_S, SWITCH_PEN = 3.0, 8.0                                  # minimum segment (s of sim time), per-switch cost (frames)
EFFECTOR_LINKS = {"tool", "tcp", "left_finger", "right_finger", "left_inner_knuckle", "right_inner_knuckle", "left_outer_knuckle",
                  "right_outer_knuckle"}                        # a contact behind these is shown (they make it), behind the arm is not


def silhouette(obj, p, Rk, proj, w, h):
    """Unoccluded silhouette of the object (union of its projected convex parts; a sphere: its hull points): the bool (h, w)
    mask of its part inside the image and the pixel area of the whole silhouette, drawn on a canvas three times the image
    size, so that the part of an object that leaves the frame counts as not visible."""
    m = Image.new("L", (3 * w, 3 * h), 0); d = ImageDraw.Draw(m)
    for V in ([V for V, _ in obj.parts] or [obj.hull_pts]):
        uv = [proj(x) for x in Rk.apply(V) + p]; uv = np.array([q for q in uv if q is not None])
        if len(uv) < 3:
            continue
        try:
            hu = ConvexHull(uv)
        except Exception:                                       # degenerate (edge-on) part
            continue
        d.polygon([(uv[j][0] + w, uv[j][1] + h) for j in hu.vertices], fill=1)
    M = np.asarray(m, bool)
    return M[h:2 * h, w:2 * w], int(M.sum())


class ViewMeter:
    """Measured visibility of one rendered view from its segmentation image (per-actor / per-link ids)."""

    def __init__(self, u, obj):
        self.obj = obj; self.oid = u.object._objs[0].per_scene_id
        links = {l._objs[0].entity.per_scene_id: l.name for l in u.agent.robot.links}
        self.robot = np.array(sorted(links)); self.arm = np.array(sorted(i for i, n in links.items() if n not in EFFECTOR_LINKS))

    def __call__(self, seg, proj, p, q, contacts, mask=None):
        """mask: (in-image silhouette, whole silhouette area) as silhouette() returns it, if already computed."""
        h, w = seg.shape; Rk = wxyz_to_R(q); mk, n = silhouette(self.obj, p, Rk, proj, w, h) if mask is None else mask
        vis = float((seg[mk] == self.oid).sum()) / n if n else 0.0        # visible / whole silhouette (outside the image: not visible)
        ok = None
        for c in contacts:                                      # contact points (world) that carry a force this frame
            uv = proj(c); good = False
            if uv is not None and 0 <= uv[0] < w and 0 <= uv[1] < h:
                x, y = int(uv[0]), int(uv[1]); patch = seg[max(0, y - 2):y + 3, max(0, x - 2):x + 3]
                good = float(np.isin(patch, self.arm).mean()) <= 0.5
            ok = good if ok is None else (ok and good)
        return dict(vis=vis, inframe=float(mk.sum()) / n if n else 0.0, robot=float(np.isin(seg, self.robot).mean()), bg=float((seg == 0).mean()),
                    contact_ok=ok)


def _overlap(a, b):
    return max(0.0, min(a[2], b[2]) - max(a[0], b[0])) * max(0.0, min(a[3], b[3]) - max(a[1], b[1]))


def draw_forces(d, size, pj, items, sil=None, keep_out=()):
    """Force arrows as GR.force_arrow (dot at the contact, length ~ force); the labels are placed around the arrow tips so
    that they overlap neither each other, nor the arrows, nor (if possible) the object's silhouette `sil`, and get a white
    outline. items: [(point, force, colour, name)]; keep_out: further boxes (x0, y0, x1, y1) to avoid."""
    Wd, Hd = size; fnt = GR.font(15, True); arrows = []
    for p, f, col, name in items:
        p = np.asarray(p, float); f = np.asarray(f, float); m = float(np.linalg.norm(f))
        if not (np.isfinite(p).all() and np.isfinite(f).all()) or m < 0.3:
            continue
        a = pj(p); b = pj(p + f / m * min(0.006 * m + 0.01, 0.09))
        if a is None or b is None:
            continue
        arrows.append((np.asarray(a, float), np.asarray(b, float), col, "%s %.1f N" % (name, m)))
    for a, b, col, _ in arrows:
        d.ellipse([a[0] - 6, a[1] - 6, a[0] + 6, a[1] + 6], fill=col, outline=(255, 255, 255), width=2)
        GR.GAL.arrow(d, tuple(a), tuple(b), col, width=4, head=12)
    obst = [(min(a[0], b[0]) - 5, min(a[1], b[1]) - 5, max(a[0], b[0]) + 5, max(a[1], b[1]) + 5) for a, b, _, _ in arrows]
    dots = [(a[0] - 9, a[1] - 9, a[0] + 9, a[1] + 9) for a, _, _, _ in arrows]          # contact points stay uncovered
    placed = list(keep_out)
    for a, b, col, txt in arrows:
        l, t, r, bt = d.textbbox((0, 0), txt, font=fnt, stroke_width=2); tw, th = r - l, bt - t
        v = b - a; n = float(np.linalg.norm(v)); v = v / n if n > 1e-6 else np.array([1.0, 0.0])
        best = None
        for rad in (8, 20, 34, 50, 70):
            for ang in (0, 35, -35, 75, -75, 115, -115, 180):
                c, s = np.cos(np.deg2rad(ang)), np.sin(np.deg2rad(ang)); dv = np.array([c * v[0] - s * v[1], s * v[0] + c * v[1]])
                x0, y0 = b + rad * dv                   # the box extends away from the tip in direction dv
                x0 -= 0 if dv[0] > 0.35 else (tw if dv[0] < -0.35 else tw / 2); y0 -= 0 if dv[1] > 0.35 else (th if dv[1] < -0.35 else th / 2)
                box = (x0, y0, x0 + tw, y0 + th)
                if box[0] < 2 or box[1] < 2 or box[2] > Wd - 2 or box[3] > Hd - 2:
                    continue
                cost = 0.02 * rad + (20 * sum(_overlap(box, q) for q in placed) + 4 * sum(_overlap(box, q) for q in obst)
                                     + 40 * sum(_overlap(box, q) for q in dots)) / (tw * th)
                if sil is not None:
                    xi0, yi0, xi1, yi1 = (int(max(0, box[0])), int(max(0, box[1])), int(min(Wd, box[2])), int(min(Hd, box[3])))
                    cost += 1.0 * float(sil[yi0:yi1, xi0:xi1].mean()) if xi1 > xi0 and yi1 > yi0 else 0.0
                if best is None or cost < best[0]:
                    best = (cost, box)
        if best is None:
            best = (0, (b[0] + 6, b[1] - 9, b[0] + 6 + tw, b[1] - 9 + th))
        box = best[1]; placed.append(box)
        d.text((box[0] - l, box[1] - t), txt, fill=col, font=fnt, stroke_width=2, stroke_fill=(255, 255, 255))


def frame_contacts(tr, k):
    out = []
    for c, W in (("c_robot", "W_robot"), ("c_fixture", "W_fixture")):
        if np.isfinite(tr[c][k]).all() and float(np.linalg.norm(tr[W][k, :3])) >= 0.3:
            out.append(np.asarray(tr[c][k], float))
    return out


def frame_score(m):
    return min(m["vis"], CAP_COVERED) if m["contact_ok"] is False else m["vis"]


def choose_views(S, robot, dwell, max_switch=2):
    """S (C, F): per-frame scores of the candidate cameras (preference order); robot (C, F): robot pixel fraction.
    Returns the per-frame camera index and the per-camera single-camera scores."""
    C, F = S.shape
    single = np.percentile(S, 10, axis=1) - 0.5 * np.maximum(0.0, robot.mean(1) - 0.25)    # worst decile, arm not filling the view
    # near-ties: fewest frames below VIS_OK first (a short full occlusion, e.g. the last 5 % of the clip, does not move the
    # worst decile), then the preference order
    near = [j for j in range(C) if single[j] >= single.max() - TIE_TOL]; low = (S < VIS_OK).mean(1)
    j0 = int(min(near, key=lambda j: (round(float(low[j]), 3), j)))
    seq = np.full(F, j0)
    if np.percentile(S[j0], 10) >= VIS_OK or F < 2 * dwell or max_switch < 1:
        return seq, single
    cost = (S < VIS_OK).astype(float) + 0.2 * (1 - S) + 0.02 * np.arange(C)[:, None]
    P = np.concatenate([np.zeros((C, 1)), np.cumsum(cost, 1)], 1)                          # P[j, k]: cost of frames < k
    best = (P[j0, F], [(0, j0)])
    k1s = np.arange(dwell, F - dwell + 1)
    if len(k1s):                                                                            # one switch at k1
        a = P[:, k1s]; b = P[:, F:F + 1] - P[:, k1s]
        for i, k1 in enumerate(k1s):
            ja = int(np.argmin(a[:, i])); jb = int(np.argmin(np.where(np.arange(C) == ja, np.inf, b[:, i])))
            tot = a[ja, i] + b[jb, i] + SWITCH_PEN
            if tot < best[0] - 1e-9:
                best = (tot, [(0, ja), (int(k1), jb)])
    if max_switch >= 2 and F >= 3 * dwell:                                                  # two switches at k1 < k2
        A = P[:, :F + 1]; jA = A.argmin(0); vA = A.min(0)
        Cc = P[:, F:F + 1] - P; jC = Cc.argmin(0); vC = Cc.min(0)
        B = P[:, None, :] - P[:, :, None]                                                    # B[j, k1, k2]
        jB = B.argmin(0); vB = B.min(0)
        K1, K2 = np.meshgrid(np.arange(F + 1), np.arange(F + 1), indexing="ij")
        valid = (K1 >= dwell) & (K2 - K1 >= dwell) & (F - K2 >= dwell)
        tot = np.where(valid, vA[:, None] + vB + vC[None, :] + 2 * SWITCH_PEN, np.inf)
        k1, k2 = np.unravel_index(int(np.argmin(tot)), tot.shape)
        if tot[k1, k2] < best[0] - 1e-9:
            best = (tot[k1, k2], [(0, int(jA[k1])), (int(k1), int(jB[k1, k2])), (int(k2), int(jC[k2]))])
    for s, j in best[1]:
        seq[s:] = j
    return seq, single


def main():
    t_start = time.time()
    ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--start", type=int, default=-1); ap.add_argument("--stride", type=int, default=2)
    ap.add_argument("--out", default=None)
    ap.add_argument("--view", choices=("auto", "legacy"), default="auto", help="auto: measured occlusion-free camera choice; legacy: original")
    ap.add_argument("--cams", default=None, help="auto: comma-separated candidate cameras (default: %s)" % ",".join(AUTO))
    ap.add_argument("--student-only", action="store_true", help="only the student panel with its role timeline (for grids)")
    ap.add_argument("--render-backend", default="sapien_cpu", help="ManiSkill render backend (gpu: the CUDA renderer)")
    ap.add_argument("--degrade", default="", help="oct29 control-precision condition of scripts/crt/perturb.py (DEGRADE names or noise_x3): "
                    "the same plan with what the tracker sees / sends degraded (seeded as in perturb.py for this --start)")
    a = ap.parse_args()
    run = Path(a.run); best = json.loads((run / "best.json").read_text()); ho = json.loads((run / "heldout.json").read_text())
    croot = run.resolve().parents[3]                       # results/crt of the run (teachers, scene figures) ...
    croot = croot if (croot / "teachers").exists() else REPO / "results" / "crt"          # ... or this checkout's
    z = np.load(run / "best_trace.npz"); task = best["task"]; T = TASKS[task]; obj = load_object(T["object"])
    fx = tag_fixtures(best["fixtures"]); st = best["student"]
    ref = dict(t=z["ref_t"], pos=z["ref_pos"], quat=z["ref_quat"])
    hs = ho.get("rollouts", [])[a.start] if 0 <= a.start < len(ho.get("rollouts", [])) else {}       # v2 logs the start it used
    start = start_pose(task, obj) if a.start < 0 else ((np.asarray(hs["start_p"]), np.asarray(hs["start_q"])) if "start_p" in hs else start_pose(task, obj, noise=1.0, seed=10 ** 6 + a.start))
    plan = best["plan"]
    if a.degrade:                                       # control-precision condition (perturb.py --only ctl), same seeds
        spec = importlib.util.spec_from_file_location("perturb", str(Path(__file__).with_name("perturb.py"))); PT = importlib.util.module_from_spec(spec); spec.loader.exec_module(PT)
        k_ = max(a.start, 0)
        if a.degrade == "noise_x3":
            start = start_pose(task, obj, noise=3.0, seed=10 ** 6 + k_, fixtures=fx)
        else:
            plan = dict(plan, degrade=dict(PT.DEGRADE[a.degrade], seed=10 ** 6 + k_))
    c0 = np.asarray(start[0]); tgt = c0 + TGT_OFF
    shown = list(LEGACY) if a.view == "legacy" else (a.cams.split(",") if a.cams else list(AUTO))
    eyes = {n: c0 + np.array(VIEWS[n][0]) for n in shown}
    score_cams = [] if a.view == "legacy" else list(shown)
    cam_list = [(n, (PW, PH)) for n in shown] + [(n, (SW, SH)) for n in score_cams]       # full-resolution, then scoring cameras
    import gymnasium as gym
    import bdex.gct.env  # noqa: F401
    from bdex.gct.controller import run_episode
    from bdex.gct.effectors import Effector
    from bdex.gct.students import env_effector, episode_steps
    env = gym.make("GCT-v0", obj=T["object"], fixtures=fx, effector=env_effector(st["effector"]), num_envs=1, obs_mode="state",
                   control_mode="pd_ee_delta_pose", sim_backend="physx_cpu", render_backend=a.render_backend, render_mode="rgb_array",
                   render_size=(PW, PH), cam=tuple(x for n, _ in cam_list for x in (eyes[n].tolist(), tgt.tolist())),
                   cam_sizes=[s for _, s in cam_list], backdrop_all_sides=a.view != "legacy")
    u = env.unwrapped; u.set_start(start[0], start[1], keep_z=True); env.reset(seed=0 if a.start < 0 else 10 ** 6 + a.start)
    cams = list(u.scene.human_render_cameras.values())
    full = {n: cams[i] for i, (n, _) in enumerate(cam_list[:len(shown)])}
    small = {n: cams[len(shown) + i] for i, n in enumerate(score_cams)}
    meter = ViewMeter(u, obj)
    states, steps, cnt = [], [], [0]

    def rec(u_, m, tr):
        cnt[0] += 1
        if (cnt[0] - 1) % a.stride:
            return
        steps.append(cnt[0] - 1); states.append(u.get_state().clone())     # replayed below (exact: same pixels as a live render)
    tr = run_episode(env, Effector(st["effector"]), obj, ref, plan, fx, max_steps=episode_steps(plan), record=rec, extra_keys=ROLE_KEYS)
    t_sim = time.time() - t_start
    ev = evaluate(task, tr["p"][-1], tr["q"][-1])
    print("re-simulated:", ev, "fail", tr["fail"], flush=True)
    n_steps = len(tr["p"]); kk = [min(k, n_steps - 1) for k in steps]

    def show(j):
        u.set_state(states[j]); u.scene.update_render(update_sensors=False, update_human_render_cameras=True)

    def grab(cam, rgb=True):
        cam.capture(); o = cam.get_obs(rgb=rgb, depth=False, position=False, segmentation=True)
        return (o["rgb"][0].cpu().numpy().astype(np.uint8) if rgb else None), o["segmentation"][0, ..., 0].cpu().numpy()
    projs = {n: GR.projector(eyes[n], tgt, PW, PH, 0.9) for n in shown}
    # ---------------------------------------------------------------- automatic camera choice on the scoring cameras
    t0 = time.time(); seq = None; single = None
    if a.view == "auto":
        sprojs = {n: GR.projector(eyes[n], tgt, SW, SH, 0.9) for n in score_cams}
        S = np.zeros((len(score_cams), len(steps))); Rf = np.zeros_like(S)
        for j, k in enumerate(kk):
            show(j); cts = frame_contacts(tr, k)
            for i, n in enumerate(score_cams):
                _, seg = grab(small[n], rgb=False); m = meter(seg, sprojs[n], tr["p"][k], tr["q"][k], cts)
                S[i, j] = frame_score(m); Rf[i, j] = m["robot"]
        dwell = max(1, int(round(DWELL_S / (0.05 * a.stride))))                  # control at 20 Hz, one frame per stride steps
        seq, single = choose_views(S, Rf, dwell)
        print("camera scores (worst decile):", {n: round(float(single[i]), 3) for i, n in enumerate(score_cams)},
              "-> ", [score_cams[i] for i in seq[np.r_[0, np.nonzero(np.diff(seq))[0] + 1]]], flush=True)
    t_score = time.time() - t0
    scl = role_contacts(dict(tr, fx_names=np.array([f["name"] for f in fx])), obj)          # per-body contacts, TCP velocity
    sigs = [signature(c) for c in scl]
    # teacher video frames (time-scaled to the student's duration)
    td = croot / "teachers" / task
    valid = (td / "teacher.json").exists() and json.loads((td / "teacher.json").read_text())["eval"]["success"]
    if valid:
        from bdex.crt.teacher import relabel            # teacher roles by the students' code path (as plan.teacher_info), also for v1 contacts.json
        trd = imageio.get_reader(str(td / "teacher.mp4")); tf = [f for f in trd]; tcts = relabel(np.load(td / "demo.npz"), json.loads((td / "contacts.json").read_text()), obj)
    else:                                   # no valid demonstration: show the task scene instead of a failed teacher
        from bdex.crt.tasks import base_task
        sf = croot / "fig" / f"scene_{task}.png"; variant = not sf.exists()      # oct29 boundary variants: the base task's scene
        sc = Image.open(sf if not variant else croot / "fig" / f"scene_{base_task(task)}.png").convert("RGB"); sc.thumbnail((PW, PH))
        d0 = ImageDraw.Draw(sc); d0.rectangle([0, sc.height - (64 if variant else 40), sc.width, sc.height], fill=(255, 255, 255))
        if variant:
            d0.text((8, sc.height - 58), "boundary variant: %s" % T["desc"], fill=(40, 40, 40), font=GR.font(15, True))
            d0.text((8, sc.height - 34), "(base task shown here; no teacher: goal-only planning)", fill=(150, 40, 40), font=GR.font(15, True))
        else:
            d0.text((8, sc.height - 34), "no valid teacher demonstration for this task (goal-only planning)", fill=(150, 40, 40), font=GR.font(16, True))
        tf = [np.asarray(sc)]; tcts = [[]]
    tsig = [signature(c) for c in tcts]

    def progress(P_, Q_):                        # normalised cumulative object motion (1 cm or 0.3 rad = one unit)
        Rq = wxyz_to_R(np.asarray(Q_, float))
        d = np.linalg.norm(np.diff(np.asarray(P_, float), axis=0), axis=1) / 0.01 + (Rq[1:] * Rq[:-1].inv()).magnitude() / 0.3
        c = np.concatenate([[0], np.cumsum(d)]); return c / max(c[-1], 1e-9)
    prS = progress(tr["p"], tr["q"])
    zt = np.load(td / "demo.npz") if valid else None
    prT = progress(zt["p"], zt["q"]) if valid else np.linspace(0, 1, 2)
    # role timelines on the object-motion axis, mode changes (frame index of each phase start), the teacher's object path
    LS, marksS = OV.lanes(sigs, prS), OV.changes(tr["t"], sigs, prS); chS = [(p_["i0"], p_["sig"]) for p_ in phases(tr["t"].astype(float), sigs)[1:]]
    LT, marksT = (OV.lanes(tsig, prT), OV.changes(zt["t"], tsig, prT)) if valid else (None, [])
    chT = [(p_["i0"], p_["sig"]) for p_ in phases(zt["t"].astype(float), tsig)[1:]] if valid else []
    tpath = np.asarray(zt["p"], float) if valid else None
    out = Path(a.out) if a.out else REPO / "results" / "crt" / "media" / f"{task}__{run.parts[-2]}__{run.name}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    w = imageio.get_writer(str(out), fps=20, codec="libx264", quality=7, macro_block_size=1)
    s = ho["summary"]
    head = "%s  ->  %s   [%s]" % (T["desc"], st["label"], {"goal": "goal only", "roles": "goal + teacher contact roles", "subgoals": "goal + teacher subgoals",
                                                             "traj": "goal + teacher trajectory (soft)", "all": "goal + roles + subgoals + trajectory",
                                                             "constraints": "goal + teacher constraints (ranking, contacts)", "wrench": "goal + teacher wrench (cost)",
                                                             "transitions": "goal + teacher transitions (cost)", "physics": "goal + physics teacher"}.get(best["arm"], best["arm"]))
    ho_s = ("held-out success %d/%d (goal reached %d)" % (s["n_success"], s["n"], s["n_goal_success"]) if "n_goal_success" in s     # v2: no unsafe force
            else "held-out goal success %d/%d" % (s["n_success"], s["n"]))
    sub = "plan: %s   |   %s   |   shown: %s" % (best["sequence"], ho_s, "nominal start" if a.start < 0 else "held-out start %d" % a.start)
    if a.degrade:
        sub += "   |   condition: %s" % {"obs_5mm": "pose noise 5 mm / 3 deg", "obs_10mm": "pose noise 10 mm / 6 deg", "bias_1cm": "seen pose 1 cm off",
                                         "blind": "no object feedback", "act_noise": "action noise 30 %", "noise_x3": "start noise x3"}.get(a.degrade, a.degrade)
    cur, streak = 0, 0
    Ptrail = []
    used, meas, heur = [], [], []
    t0 = time.time()
    for j, k in enumerate(kk):
        show(j)
        if a.view == "legacy":                   # original: colour heuristic on the JPEG frames, hysteresis
            imgs = []
            for n in shown:
                rgb, seg = grab(full[n]); b = io.BytesIO(); Image.fromarray(rgb).save(b, "JPEG", quality=92)
                imgs.append((Image.open(io.BytesIO(b.getvalue())).convert("RGB"), seg))
            RS = wxyz_to_R(tr["q"][k]); vis = [GR.visible(v, projs[n], RS, tr["p"][k], obj) for (v, _), n in zip(imgs, shown)]
            bi = int(np.argmax(vis))
            if j == 0:
                cur = bi
            elif bi != cur and vis[bi] > vis[cur] + 0.2:
                streak += 1
                if streak >= 5:
                    cur, streak = bi, 0
            else:
                streak = 0
            name = shown[cur]; sp, seg = imgs[cur]; heur.append(vis[cur])
        else:
            name = shown[int(seq[j])]; rgb, seg = grab(full[name]); sp = Image.fromarray(rgb)
        used.append(name); pj = projs[name]
        mk, area = silhouette(obj, tr["p"][k], wxyz_to_R(tr["q"][k]), pj, PW, PH)
        meas.append(meter(seg, pj, tr["p"][k], tr["q"][k], frame_contacts(tr, k), mask=(mk, area)))
        d = ImageDraw.Draw(sp)
        if tpath is not None and a.view != "legacy":       # the teacher's object path (same start), dashed, for comparison
            OV.dashed(d, [pj(x) for x in tpath[::3]], (120, 116, 108), w=2)
        Ptrail.append(tr["p"][k].copy()); GR.polyline(d, pj, np.array(Ptrail)[::2], BLUE, 3)
        table_on = np.isfinite(tr["c_table"][k]).all() and abs(float(np.linalg.norm(tr["W_table"][k, :3])) - obj.mass * 9.81) > 1.0
        if a.view == "legacy":
            GR.force_arrow(d, pj, tr["c_robot"][k], tr["W_robot"][k, :3], BLUE, "robot")
            GR.force_arrow(d, pj, tr["c_fixture"][k], tr["W_fixture"][k, :3], GREEN, "fixture")
            if table_on:
                GR.force_arrow(d, pj, tr["c_table"][k], tr["W_table"][k, :3], GREEN, "table")
        else:                                    # which camera (a mirrored view reverses left and right w.r.t. the teacher)
            cap = VIEWS[name][1]; tw = d.textlength(cap, font=GR.font(14))
            d.rectangle([6, 6, 18 + tw, 28], fill=(255, 255, 255)); d.text((12, 9), cap, fill=(90, 90, 90), font=GR.font(14))
            # one arrow per touching body (jaw sides, arm / tool, table, each fixture), coloured by its contact role
            items = [(c_["x"], c_["f"], OV.ROLE_RGB.get(c_.get("role"), (90, 90, 90)), "%s %s" % (OV.body_name(c_), c_.get("role", ""))) for c_ in scl[k]]
            draw_forces(d, (PW, PH), pj, items, sil=mk, keep_out=[(0, 0, 24 + tw, 34)])
            ch = [sg for i0, sg in chS if 0 <= k - i0 < 20]       # a mode change within the last second
            if ch:
                OV.draw_banner(d, 8, PH - 34, "mode change -> " + sig_str(ch[-1]).replace("manip", "robot"))
        # teacher frame at the same fraction of the object's motion (both still before / after it: same fraction of time)
        if 0.001 < prS[k] < 0.999:
            it = int(np.searchsorted(prT, prS[k]))
        else:
            mT = np.nonzero((prT > 0.001) & (prT < 0.999))[0]; mS = np.nonzero((prS > 0.001) & (prS < 0.999))[0]
            if prS[k] <= 0.001:
                it = int(round(k / max(1, mS[0] if len(mS) else 1) * (mT[0] if len(mT) else 0)))
            else:
                k1 = mS[-1] if len(mS) else 0; i1 = mT[-1] if len(mT) else 0
                it = int(round(i1 + (k - k1) / max(1, n_steps - 1 - k1) * (len(tf) - 1 - i1)))
        it = int(np.clip(it, 0, len(tf) - 1))
        th_ = tf[it].shape[0] - (STRIP_TEACHER if valid and tf[it].shape[0] > 700 else 0)     # camera part of the teacher clip
        timg = Image.fromarray(tf[it][:th_]).convert("RGB").resize((PW, int(PW * th_ / tf[it].shape[1])))
        if valid:
            chT_now = [sg for i0, sg in chT if 0 <= it - i0 < 25]
            if chT_now:
                OV.draw_banner(ImageDraw.Draw(timg), 8, min(PH, timg.height) - 34, "mode change -> " + sig_str(chT_now[-1]).replace("manip", "hand"))
        tsg = tsig[min(it, len(tsig) - 1)] if valid else ()
        mapping = OV.role_mapping(tsg, sigs[k], scl[k]) if valid else []
        y0 = 64 + PH + 8
        if a.student_only:                       # student panel + its timeline + the role mapping (grid cell)
            im = Image.new("RGB", (PW, 64 + PH + 150), (250, 250, 248)); dr = ImageDraw.Draw(im)
            dr.rectangle([0, 0, PW, 60], fill=(29, 28, 25)); dr.text((10, 6), st["label"] + "   [" + best["arm"] + "]", fill=(255, 255, 255), font=GR.font(18, True))
            dr.text((10, 34), "plan: " + best["sequence"][:90], fill=(215, 215, 215), font=GR.font(13))
            im.paste(sp, (0, 64))
            OV.draw_timeline(dr, 96, y0 + 18, PW - 110, LS, marksS, prS[k], "student roles over the object's motion")
            if valid:
                OV.draw_mapping(dr, 10, y0 + 76, mapping)
            dr.text((10, y0 + 108), "arrows: force on the object per body, colour = role (blue drive, orange pivot, green support, violet guide)", fill=(90, 90, 90), font=GR.font(12))
            w.append_data(np.asarray(im)); continue
        im = Image.new("RGB", (W_, H_), (250, 250, 248)); dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, W_, 60], fill=(29, 28, 25))
        dr.text((12, 6), head, fill=(255, 255, 255), font=GR.font(20, True)); dr.text((12, 34), sub, fill=(215, 215, 215), font=GR.font(15))
        im.paste(timg.crop((0, 0, PW, min(PH, timg.height))), (4, 64)); im.paste(sp, (PW + 8, 64))
        if valid:
            dr.text((12, y0), "teacher roles: " + sig_str(tsg), fill=(70, 70, 70), font=GR.font(16))
            OV.draw_timeline(dr, 96, y0 + 44, PW - 110, LT, marksT, prT[it], "teacher roles over the object's motion")
        dr.text((PW + 16, y0), "student roles: " + sig_str(sigs[k]), fill=(30, 70, 150), font=GR.font(16))
        OV.draw_timeline(dr, PW + 8 + 96, y0 + 44, PW - 110, LS, marksS, prS[k], "student roles over the object's motion")
        if valid:
            OV.draw_mapping(dr, 12, y0 + 112, mapping)
        dr.text((12, y0 + 146), "arrows: force on the object, one per body, colour = role (blue drive, orange pivot, green support, violet guide); "
                "blue trail: object path; grey dashes: the teacher's object path; both sides aligned by the object's motion", fill=(90, 90, 90), font=GR.font(14))
        w.append_data(np.asarray(im))
    w.close()
    env.close()
    t_render = time.time() - t0
    vis = np.array([m["vis"] for m in meas]); cok = [m["contact_ok"] for m in meas if m["contact_ok"] is not None]
    switches = int(sum(x != y for x, y in zip(used[:-1], used[1:])))
    view = dict(mode=a.view, cameras=list(dict.fromkeys(used)), switches=switches, frames=len(used),
                frac_vis70=float((vis >= VIS_OK).mean()), vis_p10=float(np.percentile(vis, 10)), vis_mean=float(vis.mean()),
                inframe_min=float(min(m["inframe"] for m in meas)),
                frac_contact_ok=float(np.mean(cok)) if cok else None, n_contact_frames=len(cok),
                robot_px_mean=float(np.mean([m["robot"] for m in meas])), bg_px_max=float(max(m["bg"] for m in meas)),
                single_scores=None if single is None else {n: float(single[i]) for i, n in enumerate(score_cams)},
                heuristic_abs_err=float(np.mean(np.abs(np.array(heur) - vis))) if heur else None,
                time_sim_s=t_sim, time_score_s=t_score, time_render_s=t_render, time_total_s=time.time() - t_start,
                peak_rss_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0,
                per_frame=dict(cam=used, vis=[round(float(v), 3) for v in vis]))
    print("view:", {k_: v_ for k_, v_ in view.items() if k_ != "per_frame"}, flush=True)
    (out.with_suffix(".json")).write_text(json.dumps(dict(eval=ev, fail=tr["fail"], start=a.start, fixture_frames=int((np.linalg.norm(tr["W_sfix"][:, :3], axis=1) > 0.3).sum()),     # the student's own fixtures
                                                       task_fixture_frames=int((np.linalg.norm(tr["W_tfix"][:, :3], axis=1) > 0.3).sum()), view=view,
                                                       overlay=OVERLAY, student_only=a.student_only), default=float))
    print("wrote", out)


if __name__ == "__main__":
    main()
