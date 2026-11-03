"""Phase 2.10 copy of scripts/v2/clips29.py (roots may be full paths, e.g. results/oplay210/play/A1). Videos from logged interaction data. Nothing is simulated: each frame places the object at its logged pose and the arm at a joint configuration solved for the logged tool pose, then renders. So a clip shows exactly what the dataset holds.
  play  about 2 minutes of rollouts across objects, tools, scenes and outcomes.
  wm    same replay, side by side with the world model's free-running prediction from the rollout's first state under the logged actions, outline of the other on each panel, error per tick.
One clip per file, written atomically, so a stop loses one clip.  python scripts/v2/clips29.py play --roots f1 c1 --out results/oplay29/clips/play
  python scripts/v2/clips29.py wm --roots dv d2 --wm results/oplay29/wm/w1 --out results/oplay29/clips/wm_w1"""
import argparse, glob, json, os, subprocess
from pathlib import Path
import imageio
import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation as R
from opportunistic_play.common import R_to_wxyz, wxyz_to_R
from opportunistic_play.envs.cube_scene import make_env
from opportunistic_play.reporting.mosaic import project, short
ap = argparse.ArgumentParser(); ap.add_argument("mode"); ap.add_argument("--roots", nargs="+", required=True); ap.add_argument("--out", required=True); ap.add_argument("--wm"); ap.add_argument("--n", type=int, default=24); ap.add_argument("--seed", type=int, default=29); ap.add_argument("--label", default=""); a = ap.parse_args()
O = Path(a.out); O.mkdir(parents=True, exist_ok=True); W, H = (960, 540) if a.mode == "play" else (640, 480); FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; F1 = ImageFont.truetype(FONT, 18); F2 = ImageFont.truetype(FONT, 15); rng = np.random.default_rng(a.seed); FPS = 10
GREY = (232, 232, 228)


def outcome(e):
    if e["tilt_settled"] > 25 and "F" in e["seq"]:
        return "tip_fixture"
    if e["tilt_settled"] > 25:
        return "tip"
    if e["tilt_peak"] > 20:
        return "fell_back"
    return "slide"


LAB = dict(tip_fixture="tipped, fixture touched", tip="tipped", fell_back="tilted, fell back", slide="no tip")


def collect():
    """Every saved rollout with its record: records and trajectories are in the same order within a scene file."""
    out = []
    for r in a.roots:
        for f in sorted(glob.glob(f"{r}/*/*/ds/index.json" if "/" in r else f"results/oplay29/play/{r}/*/*/ds/index.json")):
            d = Path(f).parent
            try:
                I = json.loads(Path(f).read_text())
            except Exception:
                continue
            for i, sc in enumerate(I["scenes"]):
                rf = d / f"rec_{i:05d}.json"
                if rf.exists() and sc.get("start_valid", True):
                    n_tr = sum(1 for e in I["episodes"] if e["scene"] == i)
                    for r_ in json.loads(rf.read_text()):
                        if 25 <= r_["effect"]["ticks"] + r_["effect"]["settle_ticks"] <= 110 and r_["effect"]["contact"] > 0 and r_.get("reason") is None:
                            out.append((r, f, i, r_["decision"], r_["source"], outcome(r_["effect"]), r_["graph"]["q0"], r_["effect"]["ticks"] + r_["effect"]["settle_ticks"], r_["effect"], I["manifest"]["object_spec"], sc, r_["eff"]))
    return out


def traj(c):
    z = dict(np.load(Path(c[1]).parent / f"sc_{c[2]:05d}.npz", allow_pickle=True)); q = np.round(np.asarray(c[6], np.float32), 4)
    for k in z:
        if k.endswith("/cube_q") and np.allclose(np.round(z[k][0], 4), q, atol=2e-4) and len(z[k.replace("cube_q", "action")]) == c[7]:
            j = k.split("/")[0]; return {n: z[f"{j}/{n}"] for n in ("cube_p", "cube_q", "tcp_p", "tcp_q", "cube_v", "cube_w", "tcp_v", "tcp_w", "action")}
    return None


class Stage:
    def __init__(self, c, t):
        sc = c[10]; fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(sc["fixtures"])] or None; p0 = t["cube_p"][0]; self.cam = ((float(p0[0]) + 0.20, float(p0[1]) - 0.36, 0.30), (float(p0[0]), float(p0[1]), 0.04)); self.env = make_env(c[11], step=False, render=True, render_size=(W, H), cam=self.cam, object_spec=c[9], fixtures=fx); self.u = self.env.unwrapped; self.u.set_start(np.array([p0[0], p0[1], 0.03]), np.asarray(t["cube_q"][0], float), 0.0); self.env.reset(seed=0); self.obj = self.u.obj; ctl = self.u.agent.controller.controllers["arm"]; self.k = ctl.kinematics; self.root = ctl.root_link.pose.inv(); self.rob = self.u.agent.robot; self.q = self.rob.get_qpos().clone(); self.first = True

    def arm(self, p, q):
        from mani_skill.utils.structs.pose import Pose
        tp = self.u.agent.tcp.pose; p0 = tp.p[0].cpu().numpy(); R0 = wxyz_to_R(tp.q[0].cpu().numpy()); R1 = wxyz_to_R(q); rv = (R1 * R0.inv()).as_rotvec(); n = max(1, int(np.ceil(max(np.linalg.norm(p - p0) / 0.03, np.linalg.norm(rv) / 0.15)))) if self.first else 1
        for i in range(1, n + 1):
            pi = p0 + (p - p0) * i / n; Ri = R.from_rotvec(rv * i / n) * R0; s = self.k.compute_ik(self.root * Pose.create_from_pq(torch.as_tensor(pi, dtype=torch.float32)[None], torch.as_tensor(R_to_wxyz(Ri), dtype=torch.float32)[None]), self.q)
            if s is not None:
                self.q[0, :7] = s[0, :7]; self.rob.set_qpos(self.q)
        self.first = False

    def frame(self, p, q):
        from mani_skill.utils.structs.pose import Pose
        self.u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(p, np.float32))[None], torch.as_tensor(np.asarray(q, np.float32))[None])); im = self.env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); return np.asarray(im)[..., :3].astype(np.uint8).copy()

    def outline(self, im, p, q, col, width=3):
        Rm = wxyz_to_R(q); V = self.obj.world_vertices(Rm, np.asarray(p, float)); P = np.array([project(x, self.cam, (W, H)) for x in V]); h = ConvexHull(P); d = ImageDraw.Draw(im); L = [tuple(P[i]) for i in h.vertices]; d.line(L + [L[0]], fill=col, width=width)


def bar(im, top, sub):
    d = ImageDraw.Draw(im); d.rectangle([0, 0, im.width, 54], fill=(20, 22, 26)); d.text((10, 5), top, font=F1, fill=(240, 240, 236)); d.text((10, 31), sub, font=F2, fill=(205, 205, 200))


def tilt_deg(q0, q):
    g = np.array([0, 0, -1.0]); x = wxyz_to_R(q0).inv().apply(g); y = wxyz_to_R(q).inv().apply(g); return float(np.degrees(np.arctan2(np.linalg.norm(np.cross(x, y)), x @ y)))


def write(f, frames):
    t = str(f) + ".tmp.mp4"; imageio.mimwrite(t, frames, fps=FPS, codec="libx264", quality=7, macro_block_size=2); os.replace(t, f)


def choose(C, q):
    """Deterministic, diverse: each outcome class in its share, at most one rollout per object and tool until the pool runs out."""
    out = []; seen = set()
    for k, n in q.items():
        P = [c for c in C if c[5] == k]; idx = rng.permutation(len(P)); m = 0
        for strict in (True, False):
            for i in idx:
                c = P[i]; key = (c[9].get("asset"), c[11], c[10]["n"])
                if m >= n or c in out:
                    continue
                if strict and (key in seen or (c[9].get("asset"), k) in seen):
                    continue
                out.append(c); seen.add(key); seen.add((c[9].get("asset"), k)); m += 1
    return out


C = collect(); print(len(C), "rollouts", {k: sum(c[5] == k for c in C) for k in LAB}, flush=True)
S = choose(C, dict(tip_fixture=a.n // 3, tip=a.n // 3, fell_back=a.n // 6, slide=a.n - 2 * (a.n // 3) - a.n // 6) if a.mode == "play" else dict(tip_fixture=a.n // 4, tip=a.n // 4, fell_back=a.n // 4, slide=a.n - 3 * (a.n // 4)))
order = rng.permutation(len(S)); S = [S[i] for i in order]; Wm = None
if a.mode == "wm":
    from opportunistic_play.models.wm28 import load_any
    Wm = load_any(a.wm)
M = []
for n, c in enumerate(S):
    f = O / f"clip_{n:02d}.mp4"; t = traj(c)
    if t is None:
        print("no trajectory", n, flush=True); continue
    obj_name = short(c[9].get("asset", "object")); tool = short(c[11]); T = len(t["cube_q"]); e = c[8]; info = dict(i=n, dataset=c[0], object=c[9].get("asset"), tool=c[11], n_fixtures=c[10]["n"], arrangement=c[10]["arrangement"], source=c[4], outcome=c[5], ticks=T, tilt_settled=round(e["tilt_settled"], 1), tilt_peak=round(e["tilt_peak"], 1), contacts=e["seq"][:60], scene_file=c[1], scene=c[2], decision=c[3])
    if f.exists():
        M.append(info); continue
    s = Stage(c, t); frames = []; head = f"{obj_name}  |  tool: {tool}  |  fixtures: {c[10]['n']} ({c[10]['arrangement']})"
    if a.mode == "play":
        for k in range(T):
            s.arm(t["tcp_p"][k], t["tcp_q"][k]); im = Image.fromarray(s.frame(t["cube_p"][k], t["cube_q"][k])); bar(im, head, f"proposal: {c[4]}  |  tilt {tilt_deg(t['cube_q'][0], t['cube_q'][k]):.0f} deg  |  outcome: {LAB[c[5]]}  |  rollout {n + 1}/{len(S)}"); frames.append(np.asarray(im))
    else:
        Wm.set_object(s.obj); Wm.ensure_effector(c[11]); fx = [dict(center=b["center"], half=b["half"], yaw=b["yaw"]) for b in c[10]["fixtures"]] or None; m0 = dict(p=t["cube_p"][0], q=t["cube_q"][0], v=t["cube_v"][0], w=t["cube_w"][0], tcp_p=t["tcp_p"][0], tcp_q=t["tcp_q"][0], tcp_v=t["tcp_v"][0], tcp_w=t["tcp_w"][0]); ro = Wm.rollout_core(Wm.state_from_measure(m0, fx), t["action"].astype(np.float32)[None], t["tcp_p"][0][None].astype(np.float32), wxyz_to_R(t["tcp_q"][0]).as_matrix()[None].astype(np.float32)); Rp = R.from_matrix(ro["cube_R"][0]); com_b = np.asarray(s.obj.hull.center_mass, float); Pp = ro["cube_p"][0] - Rp.apply(com_b); Qp = np.array([R_to_wxyz(r) for r in Rp]); er = []; info["rot_err_end"] = None
        for k in range(T):
            j = max(0, k - 1); pp, qp = (t["cube_p"][0], t["cube_q"][0]) if k == 0 else (Pp[j], Qp[j]); s.arm(t["tcp_p"][k], t["tcp_q"][k]); gt = Image.fromarray(s.frame(t["cube_p"][k], t["cube_q"][k])); pr = Image.fromarray(s.frame(pp, qp)); s.outline(gt, pp, qp, (255, 120, 20)); s.outline(pr, t["cube_p"][k], t["cube_q"][k], (30, 200, 240)); r_e = float(np.degrees((wxyz_to_R(qp) * wxyz_to_R(t["cube_q"][k]).inv()).magnitude())); p_e = 100 * float(np.linalg.norm(np.asarray(pp) - t["cube_p"][k])); er.append(r_e); bar(gt, f"Simulator: logged data{'  |  ' + a.label if a.label else ''}", f"orange line: prediction  |  {obj_name}, {tool}, {c[10]['n']} fixtures"); bar(pr, "World model, same actions, free running", f"blue line: simulator  |  error {r_e:.0f} deg, {p_e:.1f} cm  |  tick {k}"); im = Image.new("RGB", (2 * W, H + 64), (20, 22, 26)); im.paste(gt, (0, 0)); im.paste(pr, (W, 0)); d = ImageDraw.Draw(im); xs = np.linspace(20, 2 * W - 20, T); ys = H + 56 - np.clip(np.array(er), 0, 120) / 120 * 50; d.line(list(zip(xs[:len(er)], ys)), fill=(255, 120, 20), width=3); d.text((24, H + 4), f"rotation error, 0 to 120 deg  |  {LAB[c[5]]}  |  clip {n + 1}/{len(S)}", font=F2, fill=(205, 205, 200)); frames.append(np.asarray(im))
        info["rot_err_end"] = round(er[-1], 1); info["rot_err_max"] = round(max(er), 1)
    frames += [frames[-1]] * 6 + [np.full_like(frames[0], 255)] * 4; write(f, frames); s.env.close(); M.append(info); print(n, c[5], T, flush=True); t_ = str(O / "manifest.json.tmp"); Path(t_).write_text(json.dumps(M, indent=1, default=float)); os.replace(t_, O / "manifest.json")
L = O / "list.txt"; L.write_text("".join(f"file '{O.resolve()}/clip_{m['i']:02d}.mp4'\n" for m in M)); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(L), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "26", "-preset", "veryfast", str(O / "all.tmp.mp4")], check=True); os.replace(O / "all.tmp.mp4", O / "all.mp4"); Path(str(O / "manifest.json")).write_text(json.dumps(M, indent=1, default=float)); print("done", len(M), flush=True)
