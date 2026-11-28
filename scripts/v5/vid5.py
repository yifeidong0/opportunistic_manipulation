"""Phase 5 closed-loop episode renderer: render-only replay of counted mpc5 trials recorded with --log (results/phase_5/5.29/<panel>/<arm>/
root_<r>.json + root_<r>_log.npz). Every frame sets the logged robot joints, object pose and rigid-tool pose in the fixed Phase 5 scene built as
scripts/v5/mpc5.py builds it (play5 machinery: common finite table with its edge, decomposed object collision, the 8 mm step, fixed physics,
screwdriver at the registered grasp), with the goal pose as a semi-transparent in-scene ghost and the goal COM position as a tabletop marker
(both scored by the task cost), 1.0x playback (3 frames per 0.1 s tick at 30 fps), 0.4 s white separators, synchronised freeze of early-ending
panels (video210b.render_slot). Right sidebar (outside the viewport): human-readable arm name, goal / current 3D views (textured scan), measured
status (success only after the 30-tick hold, by the mpc5 rule), remaining rotation / COM error at the tick, decision index with the executing
family and executor phase, object / tool / fixture, simulated tool->object (orange) and step->object (green) normal forces (style "slimforce";
"slim" draws none), trial id and simulated time. Grid / concat machinery from scripts/v36/video36.py (video210b).
  PYTHONPATH=src OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json P39_CTX=vid5 P39_SCALE=1.0 \\
    python scripts/v5/vid5.py grid --spec spec.json --out out.mp4 [--only i]
  spec: {"cols": C, "slots": [[{"rec": path, "style": "slimforce", "label": "..."}, ...], ...], "slot_ticks": [...], "cap": 600}"""
import argparse, importlib.util, json, os, sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw
from scipy.spatial.transform import Rotation as R

ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts/v5"))
_argv = list(sys.argv); sys.argv = [sys.argv[0]]
_s = importlib.util.spec_from_file_location("video36", ROOT / "scripts/v36/video36.py"); V36 = importlib.util.module_from_spec(_s); _s.loader.exec_module(V36); sys.argv = _argv
v = V36.v; v.SB = 250
import play5 as P5
P311 = P5.P311; P38 = P5.P38; P39 = P5.P39
from opportunistic_play.common import geodesic_deg, wxyz_to_R
from opportunistic_play.objects import ObjectModel
from opportunistic_play.phase312 import chunks312 as C312
from opportunistic_play.reporting.scanthumb import ScanThumb

METHOD = {"dit5": "Ours — DiT world model (scalar tokens, x0) + goal-cost MPC", "ens5": "Baseline — fresh ensemble MLP (same inputs) + goal-cost MPC", "sim": "Privileged — simulator ranking of the same candidates (diagnostic)", "random": "Baseline — random choice among the same candidates"}
FAM = dict(slide="slide push", poke="poke", yawarc="yaw arc", tpivot="table pivot", hpivot="step pivot", seat="seat on step", rand="random interaction", hold="hold")


def cam5(start_xy, goal_xy):
    cx, cy = 0.5 * (start_xy[0] + goal_xy[0]), 0.5 * (start_xy[1] + goal_xy[1]); return ([cx + 0.32, cy - 0.52, 0.40], [cx, cy, 0.02])


class Episode5:
    def __init__(self, rec_path, style="slimforce", label="", cap=600, seed=0):
        self.cap = cap; self.style = style; self.label = label; rec_path = Path(rec_path); self.r = json.loads(rec_path.read_text()); self.L = dict(np.load(rec_path.parent / self.r["log"], allow_pickle=True)); self.n = int(len(self.L["phase"])); self.id = f"{rec_path.parent.parent.name}/{self.r['arm']}/root {self.r['root']}"
        sysd = P5.ASSETS["systems"][self.r["track"]]; self.sysd = sysd; self.asset = sysd["asset"]; self.tool = P5.ASSETS["tool"]; self.grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]
        q = self.r["goal"]["q_wxyz"]; self.Rg = R.from_quat([q[1], q[2], q[3], q[0]]); self.goal_xy = np.asarray(self.r["goal"]["xy"], float); q0 = self.r["start"]["q"]; self.R0 = R.from_quat([q0[1], q0[2], q0[3], q0[0]])
        F = C312.feature_builder(); spec = dict(asset=self.asset, scale=1.0, name=f"{self.asset}@s1.0", kind="mesh"); o = F.add_object(spec["name"], ObjectModel.from_spec(spec)); self.com_b = np.asarray(F.O["com"][o], float); self.spec = spec; self.obj = ObjectModel.from_spec(spec)
        Rm = R.from_quat(self.L["cube_q"][:, [1, 2, 3, 0]]); com = self.L["cube_p"] + Rm.apply(np.tile(self.com_b, (self.n, 1))) if self.n else self.L["cube_p"]
        self.eR = np.array([geodesic_deg(Rm[k], self.Rg) for k in range(self.n)]); self.ep = 100.0 * np.linalg.norm(com[:, :2] - self.goal_xy[None], axis=1)

    def open(self):
        sc = self.r["scene"]; C = P5.Collector5(argparse.Namespace(asset=self.asset, tool=self.tool, seed=int(self.r["scene"]["seed"]), pool=30, k=1, decisions=1, settle=14, scene_limit=1, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True), json.loads(P38.P31.split_file().read_text()), self.grasp, self.r["track"])
        P39._cur["phys"] = C.phys5; fx = [dict(name=f"fx{k}", center=f["center"], half=f["half"], yaw=f.get("yaw", 0.0), mu=f.get("mu", 0.6)) for k, f in enumerate(sc["fixtures"])]
        start_xy = np.asarray(self.r["start"]["com"][:2], float); self.cam = cam5(start_xy, self.goal_xy)
        z = -self.Rg.apply(np.asarray(self.obj.hull.vertices))[:, 2].min() + 0.0006; p_goal = self.goal_xy - self.Rg.apply(self.com_b)[:2]
        gh = [dict(q_xyzw=self.Rg.as_quat().tolist(), p=[float(p_goal[0]), float(p_goal[1]), float(z)], color=[0.15, 0.9, 0.4, 1.0], emission=[0.1, 0.6, 0.25, 1.0])]; mk = [dict(xy=self.goal_xy.tolist())]
        self.env = P38.make_rigid_env(self.tool, C.T_GT, grasp_width=self.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx, render=True, render_size=(v.VW, v.VH), cam=self.cam, markers=mk, ghosts=gh); self.u = self.env.unwrapped; self.env.reset(seed=int(sc["seed"]))
        self.TH = ScanThumb(self.asset, 1.0, 90); self.gim = self.TH.draw(self.Rg.as_matrix())

    def close(self):
        self.env.close()

    def frame(self, k, fonts):
        from mani_skill.utils.structs.pose import Pose
        k = min(k, self.n - 1); L = self.L; u = self.u; r = self.r; f1, f2 = fonts
        u.agent.robot.set_qpos(torch.as_tensor(np.asarray(L["qpos"][k], np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(L["cube_p"][k], np.float32))[None], torch.as_tensor(np.asarray(L["cube_q"][k], np.float32))[None]))
        if getattr(u, "tool", None) is not None:
            u.tool.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(L["tool_p"][k], np.float32))[None], torch.as_tensor(np.asarray(L["tool_q"][k], np.float32))[None]))
        im = self.env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); sim = Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8)); d = ImageDraw.Draw(sim)
        if self.style == "slimforce":
            from opportunistic_play.contacts.extract import PAIR_IDX
            Rm = wxyz_to_R(L["cube_q"][k]); p = np.asarray(L["cube_p"][k], float); tok = L["tokens"][k]
            for key, col in (("robot", (255, 140, 30)), ("step", (40, 210, 90))):
                t_ = tok[PAIR_IDX[key]]
                if t_[0] > 0.5:
                    Fn = float(L["agg_J"][k][PAIR_IDX[key]]); x = Rm.apply(t_[1:4]) + p; vec = Rm.apply(t_[4:7]); vec = vec / max(np.linalg.norm(vec), 1e-9) * min(0.03 + 0.0012 * Fn, 0.10)
                    a, b = np.asarray(v.project(x, self.cam, (v.VW, v.VH)), float), np.asarray(v.project(x + vec, self.cam, (v.VW, v.VH)), float)
                    d.line([tuple(a), tuple(b)], fill=(0, 0, 0), width=5); d.line([tuple(a), tuple(b)], fill=col, width=3); uu = (b - a) / max(np.linalg.norm(b - a), 1e-6); nrm = np.array([-uu[1], uu[0]]); d.polygon([tuple(b + 9 * uu), tuple(b + 5 * nrm), tuple(b - 5 * nrm)], fill=col, outline=(0, 0, 0))
                    lab = f"{Fn:.0f} N"; tx, ty = b + 10 * uu + np.array([3, -7]); w_ = d.textlength(lab, font=f2); d.rectangle([tx - 2, ty - 1, tx + w_ + 2, ty + 14], fill=(20, 20, 20)); d.text((tx, ty), lab, font=f2, fill=col)
        can = Image.new("RGB", (v.VW + v.SB, v.VH), (18, 20, 24)); can.paste(sim, (0, 0)); dc = ImageDraw.Draw(can); x0 = v.VW + 8; y = 6; W = v.SB - 12
        name = METHOD.get(r["arm"], r["arm"]); head, _, rest = name.partition(" — "); hcol = V36.HEADCOL.get(head.split(" ")[0], (220, 220, 220))
        y = V36.wrap(dc, head, x0, y, f1 if dc.textlength(head, font=f1) <= W else f2, hcol, W, step=22 if dc.textlength(head, font=f1) <= W else 16)
        if rest:
            y = V36.wrap(dc, rest, x0, y, f2, hcol, W)
        if self.label:
            y = V36.wrap(dc, self.label, x0, y, f2, (220, 220, 220), W, sep=" · ")
        y += 2; dc.text((x0, y), "goal", font=f2, fill=(190, 190, 190)); dc.text((x0 + 100, y), "now", font=f2, fill=(190, 190, 190)); y += 15
        can.paste(self.gim, (x0, y)); can.paste(self.TH.draw(wxyz_to_R(L["cube_q"][k]).as_matrix()), (x0 + 100, y)); y += 98
        last = k >= self.n - 1; stx = ("SUCCESS" if r["success"] else ("LOST" if r["lost"] else "FAILURE")) if last else ("hold" if L["phase"][k] == "HOLD" else "running"); scol = (90, 220, 120) if stx == "SUCCESS" else ((240, 110, 90) if stx in ("FAILURE", "LOST") else (220, 220, 220))
        fam = FAM.get(str(L["family"][k]), str(L["family"][k])); ph = str(L["phase"][k]).lower(); dec = int(L["decision"][k]) + 1; hold = str(L["family"][k]) == "hold"
        Rn = wxyz_to_R(L["cube_q"][k]); yaw_now = float(np.degrees((Rn * self.R0.inv()).as_rotvec()[2])); com_now = np.asarray(L["cube_p"][k], float) + Rn.apply(self.com_b)
        lines = [(stx, scol, f1), (f"goal: COM +6 cm · yaw {r['goal']['yaw_deg']:+.0f}°", (220, 220, 220), f2), (f"remaining err {self.eR[k]:.0f}° · {self.ep[k]:.1f} cm", (255, 225, 130), f2),
                 (f"yaw from start {yaw_now:+.0f}° → goal {r['goal']['yaw_deg']:+.0f}°", (205, 205, 205), f2), (f"COM ({100 * com_now[0]:.1f}, {100 * com_now[1]:.1f}) → ({100 * self.goal_xy[0]:.1f}, {100 * self.goal_xy[1]:.1f}) cm", (205, 205, 205), f2),
                 ((f"hold after {r['n_decisions']} decisions" if hold else f"decision {dec} / {r['n_decisions']}: {fam} · {ph}"), (205, 205, 205), f2),
                 (f"object: {v.short(self.asset)} ({self.sysd['mass_kg']:.2f} kg)", (205, 205, 205), f2), (f"tool {V36.tool_name(self.tool)} grasp g0", (205, 205, 205), f2), (f"low step {round(1000 * float(P5.ASSETS['step']['height_m']))} mm", (120, 220, 150), f2), ("start: fresh training-family draw", (160, 160, 160), f2),
                 ("proposals: " + ("goal-aware" if r.get("proposals") == "goal" else "library"), (160, 160, 160), f2), ("collision: convex pieces", (160, 160, 160), f2)]
        if self.style == "slimforce":
            lines.append(("sim. force ■ tool ■ step", (170, 170, 170), f2))
        lines += [(self.id[:34], (130, 130, 130), f2), (f"sim {k / 10:.1f} s · tick {k} · 1.0×", (130, 130, 130), f2)]
        for s, col, f in lines:
            while len(s) > 4 and dc.textlength(s, font=f) > W:
                s = s[:-2] + "…"
            if s.startswith("sim. force"):
                w1 = dc.textlength("sim. force ", font=f); w2 = dc.textlength("sim. force    tool ", font=f); dc.rectangle([x0 + w1, y + 4, x0 + w1 + 10, y + 14], fill=(255, 140, 30)); dc.rectangle([x0 + w2, y + 4, x0 + w2 + 10, y + 14], fill=(40, 210, 90)); s = s.replace("■", "  ")
            dc.text((x0, y), s, font=f, fill=col); y += 17 if f is f2 else 21
        return can


def grid5(spec, out, only=None, concat_only=False):
    import subprocess
    from PIL import ImageFont
    v.REP = 3; f1 = ImageFont.truetype(v.FONT, 17); f2 = ImageFont.truetype(v.FONT, 13); fonts = (f1, f2); tmpd = Path(out).with_suffix(".parts"); tmpd.mkdir(parents=True, exist_ok=True); parts = []
    for si, slot in enumerate(spec["slots"]):
        part = tmpd / f"slot_{si:03d}.mp4"; parts.append(part)
        if part.exists() or concat_only or (only is not None and si != only):
            continue
        cap = int(spec.get("cap", 600)); eps = [Episode5(p["rec"], p.get("style", "slimforce"), p.get("label", ""), int(p.get("cap", cap))) if p else v.Blank("no further qualifying episode", None) for p in slot]
        ticks = int(spec["slot_ticks"][si]) if spec.get("slot_ticks") else min(max(min(e.n, e.cap + 1) for e in eps), cap + 1)
        tp = Path(str(part) + ".tmp.mp4"); v.render_slot(eps, ticks, str(tp), int(spec.get("cols", len(eps))), "", fonts); os.replace(tp, part); print("slot", si, ticks, flush=True)
    if only is not None:
        return
    missing = [p for p in parts if not p.exists()]
    if missing:
        raise SystemExit(f"{len(missing)} slot parts missing: {missing[:3]}")
    lst = tmpd / "list.txt"; lst.write_text("".join(f"file '{p.name}'\n" for p in parts)); tmp = str(out) + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", tmp], check=True); os.replace(tmp, out); print(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["grid", "concat"]); ap.add_argument("--spec", required=True); ap.add_argument("--out", required=True); ap.add_argument("--only", type=int, default=None); a = ap.parse_args()
    grid5(json.loads(Path(a.spec).read_text()), a.out, a.only, a.mode == "concat")
