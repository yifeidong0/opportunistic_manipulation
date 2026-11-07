"""Phase 2.15b MPC videos: the Phase 2.10b renderer (scripts/v210b/video210b.py: exact kinematic replay of counted trial records, 0.6x, goal ring in
the scene, synchronised slots, white separators) with a *slim* sidebar (user, 2026-11-07: fewer words — category names, trial id with its in-domain /
held-out tags, goal type, measured status, tick) and a slimmer force annotation (thin arrows with the magnitude only; no force timeline).
Styles: "slim" (no forces) and "slimforce" (thin tool->object and fixture->object arrows, simulated normal forces). spec["speed"] 0.6 (default) or 1.0 (real time); panel["cap"] overrides the slot cap per panel.
  PYTHONPATH=src python scripts/v215b/video215b.py grid --spec spec.json --out out.mp4 [--only i]   /   concat"""
import argparse, importlib.util, json, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve(); sys.path.insert(0, str(HERE.parents[2] / "src")); _argv = list(sys.argv); sys.argv = [sys.argv[0]]
spec = importlib.util.spec_from_file_location("video210b", HERE.parents[1] / "v210b" / "video210b.py"); v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v); sys.argv = _argv
v.SB = 210                                                                      # slimmer sidebar (was 300)
GOAL = dict(yaw="yaw turn", face="face change")


def tags(man, cell):
    k, c = cell
    if man != "official":
        return ["—"]
    t = []
    t.append("held-out object" if c["target"] != "train" else "training object"); t.append("held-out tool" if c["tool"] != "train" else "training tool")
    t.append({"none": "no fixture", "id": "fixture (in-domain)", "ood": "fixture (OOD)"}[c["fixtures"]]); return t


def slim_frame(self, k, fonts):
    from mani_skill.utils.structs.pose import Pose
    import torch
    from opportunistic_play.common import wxyz_to_R
    k = min(k, self.n - 1); L = self.r["log"]; u = self.u
    u.agent.robot.set_qpos(torch.as_tensor(np.asarray(L["qpos"][k], np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(L["p"][k], np.float32))[None], torch.as_tensor(np.asarray(L["q"][k], np.float32))[None]))
    im = self.env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); sim = Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8)); d = ImageDraw.Draw(sim)
    F = L["F"][k] if k < len(L["F"]) else {}; f1, f2 = fonts
    if self.style == "slimforce":
        for key, col in (("robot", (255, 140, 30)), ("step", (40, 210, 90))):
            f = F.get(key)
            if f and f[0] > 0.5:
                x = np.asarray(f[4:7]); vec = np.asarray(f[1:4]); vec = vec / max(np.linalg.norm(vec), 1e-9) * min(0.03 + 0.0012 * f[0], 0.10)
                a, b = np.asarray(v.project(x, self.cam, (v.VW, v.VH)), float), np.asarray(v.project(x + vec, self.cam, (v.VW, v.VH)), float)
                d.line([tuple(a), tuple(b)], fill=(0, 0, 0), width=5); d.line([tuple(a), tuple(b)], fill=col, width=3)
                uu = (b - a) / max(np.linalg.norm(b - a), 1e-6); nrm = np.array([-uu[1], uu[0]]); d.polygon([tuple(b + 9 * uu), tuple(b + 5 * nrm), tuple(b - 5 * nrm)], fill=col, outline=(0, 0, 0))
                lab = f"{f[0]:.0f} N"; tx, ty = b + 10 * uu + np.array([3, -7]); w_ = d.textlength(lab, font=f2); d.rectangle([tx - 2, ty - 1, tx + w_ + 2, ty + 14], fill=(20, 20, 20)); d.text((tx, ty), lab, font=f2, fill=col)
    can = Image.new("RGB", (v.VW + v.SB, v.VH), (18, 20, 24)); can.paste(sim, (0, 0)); dc = ImageDraw.Draw(can); x0 = v.VW + 8; y = 6
    t = self.t; r = self.r; ok_now = r["success"] and r["t_success"] is not None and k >= r["t_success"]
    dc.text((x0, y), self.label[:24], font=f1, fill=(240, 240, 240)); y += 24
    dc.text((x0, y), "goal", font=f2, fill=(190, 190, 190)); dc.text((x0 + 100, y), "now", font=f2, fill=(190, 190, 190)); y += 15
    if self.gim is not None:
        can.paste(self.gim, (x0, y))
    else:
        dc.text((x0 + 4, y + 36), "orientation\nfree", font=f2, fill=(140, 180, 255))
    can.paste(self.TH.draw(wxyz_to_R(L["q"][k]).as_matrix()), (x0 + 100, y)); y += 98
    cut = self.n - 1 > self.cap
    stx = ("SUCCESS" if ok_now else ("FAILURE" if (k >= self.n - 1 or (cut and k >= self.cap)) else "running")); scol = (90, 220, 120) if stx == "SUCCESS" else ((240, 110, 90) if stx == "FAILURE" else (220, 220, 220))
    goal = (("reorient" if t["family"] == "reorientation" else t["family"]) + " · " + (GOAL.get(t.get("stratum"), "") or "move")) if t["family"] != "reposition" else "reposition"
    lines = [(stx, scol, f1), (goal, (220, 220, 220), f2), (f"object: {v.short(t['asset'])}", (205, 205, 205), f2), (f"tool: {v.short(t['tool'])}", (205, 205, 205), f2)]
    for s in tags(self.man, (None, v.trial_of(self.man, r["id"])[1][1])):
        lines.append((s, (150, 190, 255) if "held-out" in s or "OOD" in s else (160, 160, 160), f2))
    lines += [(f"{r['id']}", (130, 130, 130), f2), (f"tick {k}", (130, 130, 130), f2)]
    if self.style == "slimforce":
        lines.append(("forces (sim.): tool ■ fixture ■", (170, 170, 170), f2))
    for s, col, f in lines:
        dc.text((x0, y), s, font=f, fill=col); y += 17 if f is f2 else 21
    if self.style == "slimforce":
        w1 = dc.textlength("forces (sim.): tool ", font=f2); w2 = dc.textlength("forces (sim.): tool ■ fixture ", font=f2); yy = y - 17 + 5
        dc.rectangle([x0 + w1, yy, x0 + w1 + 9, yy + 9], fill=(255, 140, 30)); dc.rectangle([x0 + w2, yy, x0 + w2 + 9, yy + 9], fill=(40, 210, 90))
    return can


_orig_frame = v.Episode.frame


def frame(self, k, fonts):
    return slim_frame(self, k, fonts) if self.style in ("slim", "slimforce") else _orig_frame(self, k, fonts)


v.Episode.frame = frame
_orig_open = v.Episode.open


def open_(self):
    _orig_open(self); self.TH = v.Thumb(self.u.obj.hull, 90)
    from scipy.spatial.transform import Rotation as R
    self.gim = self.TH.draw(R.from_quat(self.t["q_goal_xyzw"]).as_matrix()) if self.t.get("q_goal_xyzw") else None


v.Episode.open = open_

def grid(spec, out, only=None, concat_only=False):
    """Copy of video210b.grid with two additions: a per-panel display cap (panel["cap"], e.g. failures shown for 200 ticks while successes run to
    600) and the spec's playback speed (spec["speed"]: 0.6 -> 5 frames per tick at 30 fps, 1.0 -> 3 frames per tick = real time)."""
    import os, subprocess
    from PIL import ImageFont
    v.REP = {0.6: 5, 1.0: 3}.get(float(spec.get("speed", 0.6)), 5)
    f1 = ImageFont.truetype(v.FONT, 17); f2 = ImageFont.truetype(v.FONT, 13); fonts = (f1, f2); tmpd = Path(out).with_suffix(".parts"); tmpd.mkdir(parents=True, exist_ok=True); parts = []
    for si, slot in enumerate(spec["slots"]):
        part = tmpd / f"slot_{si:03d}.mp4"; parts.append(part)
        if part.exists() or concat_only or (only is not None and si != only):
            continue
        cap = int((spec.get("slot_caps") or [spec.get("cap", 200)] * len(spec["slots"]))[si])
        eps = [v.Episode(p["rec"], p["manifest"], p.get("style", "clean"), p.get("label", ""), int(p.get("cap", cap))) if p else v.Blank("no further qualifying episode", None) for p in slot]
        ticks = min(max(min(e.n, e.cap + 1) for e in eps), cap + 1); tp = Path(str(part) + ".tmp.mp4"); v.render_slot(eps, ticks, str(tp), int(spec.get("cols", len(eps))), "", fonts); os.replace(tp, part)
        print("slot", si, ticks, flush=True)
    if only is not None:
        return
    lst = tmpd / "list.txt"; lst.write_text("".join(f"file '{p.name}'\n" for p in parts)); tmp = str(out) + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", tmp], check=True); os.replace(tmp, out); print(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["grid", "concat"]); ap.add_argument("--spec", required=True); ap.add_argument("--out", required=True); ap.add_argument("--only", type=int, default=None); a = ap.parse_args()
    grid(json.loads(Path(a.spec).read_text()), a.out, a.only, a.mode == "concat")
