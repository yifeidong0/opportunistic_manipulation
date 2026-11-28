"""Shared rendering helpers for the Phase 5.2 videos (compare52 / reel52 / allvid52 use the same scene, camera, fonts and shard loader):
one render-enabled rigid environment on the frozen Phase 5.2 layout, kinematic replay of recorded shard frames (robot qpos, object and tool
poses), contact-force arrows (tool ↔ object orange, step ↔ object green; simulator contact impulses aggregated per pair, labelled in N)."""
import argparse, json, sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "src")
import play52 as P52
P5 = P52.P5; P38 = P52.P38
from opportunistic_play.common import wxyz_to_R
from opportunistic_play.contacts.extract import MODES, PAIR_IDX as PI
from opportunistic_play.phase51.registry51 import Registry

VW, VH, FPS = 640, 480, 30
CAM = ([0.40, -0.70, 0.52], [0.0, -0.06, 0.02])
LABEL = {"U52": "Uniform play", "G3R52": "Phase 3 graph continuation", "Cov51R52": "Phase 5.1 coverage-only", "Ours52": "Staged rare-transition coverage (ours)", "Ours52-noNovelty": "Ours w/o novelty cache", "V9c": "5.3 face-prior source selection + cells (V9c)", "V10u": "5.3 yield bandit + uniform exploration (V10u)", "V10": "5.3 yield bandit + cells (V10)", "V11": "5.3 yield bandit + successor value (V11)", "V11c": "5.3 yield bandit + successor value + cells (V11c)", "V12c": "5.3 lying-source bandit + cells (V12c)", "V13": "5.3 lying-source bandit + moment-arm filter (V13)"}
FAM = dict(slide="slide push", poke="poke", yawarc="yaw arc", tpivot="table pivot", hpivot="fixture pivot", seat="transport to fixture", rand="random interaction", recontact="re-contact", eflip5="edge flip", to_edge="transport to edge")


def font(sz):
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", sz)
    except Exception:
        return ImageFont.load_default()


def load_video210b():
    import importlib.util
    s = importlib.util.spec_from_file_location("video210b", Path("scripts/v210b/video210b.py")); v = importlib.util.module_from_spec(s); argv = sys.argv; sys.argv = [sys.argv[0]]; s.loader.exec_module(v); sys.argv = argv; return v


class Scene:
    def __init__(self, size=(VW, VH), cam=CAM):
        from mani_skill.utils.structs.pose import Pose
        self.Pose = Pose; self.v = load_video210b(); self.size = size; self.cam = cam
        sysd = P5.ASSETS["systems"]["B"]; grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]; split = json.loads(P38.P31.split_file().read_text())
        ns = argparse.Namespace(asset=sysd["asset"], tool=P5.ASSETS["tool"], seed=0, pool=30, k=1, decisions=1, settle=14, scene_limit=1, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
        C = P5.Collector5(ns, split, grasp, "B"); sc = C.scene5(0); P52.P51.P39._cur["phys"] = C.phys5; fx = [dict(name=f"fx{i}", center=f["center"], half=f["half"], yaw=f.get("yaw", 0.0), mu=f.get("mu", 0.6)) for i, f in enumerate(sc["fixtures"])]
        self.env = P38.make_rigid_env(ns.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx, render=True, render_size=size, cam=cam); self.u = self.env.unwrapped; self.env.reset(seed=int(sc["seed"])); self.obj = self.u.obj; self.com_b = np.asarray(self.obj.hull.center_mass, float)

    def frame(self, qpos, p, q, tp, tq):
        u = self.u; P_ = self.Pose; u.agent.robot.set_qpos(torch.as_tensor(np.asarray(qpos, np.float32))[None]); u.cube.set_pose(P_.create_from_pq(torch.as_tensor(np.asarray(p, np.float32))[None], torch.as_tensor(np.asarray(q, np.float32))[None])); u.tool.set_pose(P_.create_from_pq(torch.as_tensor(np.asarray(tp, np.float32))[None], torch.as_tensor(np.asarray(tq, np.float32))[None]))
        im = self.env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); return Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8))

    def forces(self, im, p, q, tok, J, f2):
        dr = ImageDraw.Draw(im); Rm = wxyz_to_R(q)
        for key, col in (("robot", (255, 140, 30)), ("step", (40, 210, 90))):
            t_ = tok[PI[key]]
            if t_[0] > 0.5:
                Fn = float(J[PI[key]]); x = Rm.apply(t_[1:4]) + p; vec = Rm.apply(t_[4:7]); vec = vec / max(np.linalg.norm(vec), 1e-9) * min(0.03 + 0.0012 * Fn, 0.10); a_, b_ = np.asarray(self.v.project(x, self.cam, self.size), float), np.asarray(self.v.project(x + vec, self.cam, self.size), float); dr.line([tuple(a_), tuple(b_)], fill=(0, 0, 0), width=5); dr.line([tuple(a_), tuple(b_)], fill=col, width=3); dr.text(tuple(b_ + np.array([4, -14])), f"{Fn:.0f} N", font=f2, fill=col)
        return im

    def close(self):
        self.env.close()


def contacts(tok):
    act = tok[:, 0] > 0.5; pat = "+".join(x for x, ok in (("tool", act[PI["robot"]]), ("table", act[PI["table"]]), ("step", act[PI["step"]])) if ok) or "free"; mode = MODES[int(np.argmax(tok[PI["robot"], 7:15]))] if act[PI["robot"]] else "none"; return pat, mode


class Run:
    """One run's registry + shards: ordered accepted discovery transitions with their recorded frames."""
    def __init__(self, run, max_ticks=None):
        run = Path(run); reg = Registry(str(run), run.name); reg.n["annotation"] = reg.count("annotation"); self.S = {s["state_id"]: s for s in reg.load("state")}; T = reg.load("transition"); self.A = {x["transition_id"]: x for x in reg.load("annotation")}; self.Pp = {}
        for p in reg.load("proposal"):
            self.Pp.setdefault((p.get("source_state_id"), p.get("signature")), p)
        I = json.loads((run / "index.json").read_text()); self.arm = I.get("arm53", I.get("arm52", I["manifest"]["arm"])); self.seed = I["manifest"]["args"]["seed"]; self.recs = {}; self.shards = {}
        for f in sorted(run.glob("rec_*.json")):
            i = int(f.stem.split("_")[1]); self.recs[i] = json.loads(f.read_text()); self.shards[i] = np.load(run / f"sc_{i:05d}.npz")
        self.loc = {rec["transition_id"]: (i, rec["traj"]) for i in self.recs for rec in self.recs[i] if rec.get("traj") is not None and rec.get("transition_id")}
        self.T = [t for t in T if t["transition_id"] in self.loc and t["accepted_for_discovery"] and (max_ticks is None or t["tick_at_end"] <= max_ticks)]; self.run = run; self.reg = reg

    def traj(self, t):
        i, j = self.loc[t["transition_id"]]; Z = self.shards[i]; k_ = lambda nm: Z[f"{j}/{nm}"]; return dict(q=k_("cube_q"), p=k_("cube_p"), phase=[str(x) for x in k_("phase")], tok=k_("tokens"), J=k_("agg_J"), qpos=k_("qpos"), tp=k_("tool_p"), tq=k_("tool_q"))


def ffmpeg(path, W, H, fps=FPS, crf=24):
    import subprocess
    return subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", str(crf), "-pix_fmt", "yuv420p", "-preset", "veryfast", "-movflags", "+faststart", str(path)], stdin=subprocess.PIPE)
