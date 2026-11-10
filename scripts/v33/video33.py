"""Phase 3.3 copy of scripts/v32/video32.py (records of results/phase_3_3; trials from the 3.2 manifest AND the 3.3 dev set; manifest tag p33). Phase 3.2 copy of scripts/v31/video31.py (manifest / bank of Phase 3.2; sidebar adds the grasp family + affordance and the constraint type). Phase 3.1 videos: the Phase 2.10b / 2.15b renderer (video210b.py grid; video215b.py slim style) replaying Phase 3.1 trial records with the
physical tool: the environment is the physical-tool scene (bare gripper + dynamic tool), every frame sets the logged robot qpos (arm + fingers), the
logged object pose and the logged tool pose (render-only replay of recorded transforms, not manipulation execution). Sidebar additions: attachment
condition (persistent), grasp id and split (seen / held-out), finger-tool force (simulated, N; 'constrained' in the frozen condition), tool slip
(mm) and retention. Panels labelled with the tool / object category names, trial id, goal type, measured status.
  PYTHONPATH=src python scripts/v31/video31.py grid --spec spec.json --out out.mp4 [--only i]   /   concat"""
RIGID_HEAD = {"a1f": "BASELINE MPC (a1f)", "t35": "SKILL+MPC (t35)", "t35b": "SKILL+MPC (t35b)", "t35c": "SKILL+MPC (t35c)"}
# Phase 3.5 rigid-tool records: sidebar header names the controller (human-readable names on the page)
import argparse, importlib.util, json, sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve(); sys.path.insert(0, str(HERE.parents[2] / "src")); _argv = list(sys.argv); sys.argv = [sys.argv[0]]
spec = importlib.util.spec_from_file_location("video215b", HERE.parents[1] / "v215b" / "video215b.py"); vb = importlib.util.module_from_spec(spec); spec.loader.exec_module(vb); sys.argv = _argv
v = vb.v; v.SB = 230
MAN31 = json.loads((HERE.parents[2] / "docs/cross_effector_wm_3_2/MANIFEST_32.json").read_text()); T31 = {t["id"]: t for c in MAN31["cells"].values() for t in c["trials"]}
for _side in (HERE.parents[2] / "results/phase_3_2/sametool").glob("trials_*.json"):                 # same-tool comparison pseudo-trials (same start / goal, different grasps)
    T31.update(json.loads(_side.read_text()))
BANK = json.loads((HERE.parents[2] / "docs/cross_effector_wm_3_2/GRASP_SPLIT_32.json").read_text())
T31.update({t["id"]: t for t in json.loads((HERE.parents[2] / "docs/cross_effector_wm_3_3/DEVSET_33.json").read_text())["trials"]})


def trial_of31(man, tid):
    if man in ("p31", "p32", "p33"):
        t = T31[tid]; return t, (tid.rsplit("_", 1)[0], dict(target="train", tool="train", fixtures="none" if t["n_fix"] == 0 else "id"))
    return v.trial_of(man, tid)


_orig_trial_of = v.trial_of; v.trial_of = trial_of31
_orig_statuses = v.statuses


def statuses31(man, cell):
    if man in ("p31", "p32", "p33"):
        return dict(obj="training object", tool="training tool", fix="no fixture" if cell[1]["fixtures"] == "none" else "fixture (in-domain)")
    return _orig_statuses(man, cell)


v.statuses = statuses31


def open31(self):
    """Physical-tool scene for render-only replay."""
    from opportunistic_play.envs.physical_tool import make_phys_env
    from opportunistic_play.objects import ObjectModel
    from opportunistic_play.planning.eval28 import object_spec
    from scipy.spatial.transform import Rotation as R
    t = self.t; spec_ = object_spec(v.TB, t["asset"]); o = ObjectModel.from_spec(spec_); self.cam = (tuple(t["cam"]) if t.get("cam") else v.cam_of(t)); fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(t.get("boxes") or [])] or None
    gh = []
    if t.get("q_goal_xyzw") and t.get("p_goal_xy"):
        Rg = R.from_quat(t["q_goal_xyzw"]); z = -Rg.apply(np.asarray(o.hull.vertices))[:, 2].min() + 0.0006; gh = [dict(q_xyzw=t["q_goal_xyzw"], p=[*t["goal_origin_xy"], z], color=[0.15, 0.9, 0.4, 1.0], emission=[0.1, 0.6, 0.25, 1.0])]
    mk = [dict(xy=t["p_goal_xy"])] if t.get("p_goal_xy") else None
    self.env = make_phys_env(t["tool"], tool_collision=BANK["tools"][t["tool"]]["collision"], render=True, render_size=(v.VW, v.VH), cam=self.cam, object_spec=spec_, fixtures=fx, markers=mk, ghosts=gh); u = self.env.unwrapped
    q0 = R.from_quat(t["q_start_xyzw"]); u.set_start(np.array([*t["origin_xy"], 0.03]), np.r_[q0.as_quat()[3], q0.as_quat()[:3]], 0.0); self.env.reset(seed=1); u.park_nest(); self.u = u
    self.TH = v.Thumb(u.obj.hull, 90); self.gim = self.TH.draw(R.from_quat(t["q_goal_xyzw"]).as_matrix()) if t.get("q_goal_xyzw") else None


def frame31(self, k, fonts):
    from mani_skill.utils.structs.pose import Pose
    from opportunistic_play.common import wxyz_to_R
    k = min(k, self.n - 1); L = self.r["log"]; u = self.u; r = self.r
    u.agent.robot.set_qpos(torch.as_tensor(np.asarray(L["qpos"][k], np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(L["p"][k], np.float32))[None], torch.as_tensor(np.asarray(L["q"][k], np.float32))[None]))
    u.tool.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(L["tool_p"][k], np.float32))[None], torch.as_tensor(np.asarray(L["tool_q"][k], np.float32))[None]))
    im = self.env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); sim = Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8)); d = ImageDraw.Draw(sim); f1, f2 = fonts
    F = L["F"][k] if k < len(L["F"]) else {}
    if self.style == "slimforce":
        for key, col in (("robot", (255, 140, 30)), ("step", (40, 210, 90))):
            f = F.get(key)
            if f and f[0] > 0.5:
                x = np.asarray(f[4:7]); vec = np.asarray(f[1:4]); vec = vec / max(np.linalg.norm(vec), 1e-9) * min(0.03 + 0.0012 * f[0], 0.10)
                a, b = np.asarray(v.project(x, self.cam, (v.VW, v.VH)), float), np.asarray(v.project(x + vec, self.cam, (v.VW, v.VH)), float)
                d.line([tuple(a), tuple(b)], fill=(0, 0, 0), width=5); d.line([tuple(a), tuple(b)], fill=col, width=3); uu = (b - a) / max(np.linalg.norm(b - a), 1e-6); nrm = np.array([-uu[1], uu[0]]); d.polygon([tuple(b + 9 * uu), tuple(b + 5 * nrm), tuple(b - 5 * nrm)], fill=col, outline=(0, 0, 0))
                lab = f"{f[0]:.0f} N"; tx, ty = b + 10 * uu + np.array([3, -7]); w_ = d.textlength(lab, font=f2); d.rectangle([tx - 2, ty - 1, tx + w_ + 2, ty + 14], fill=(20, 20, 20)); d.text((tx, ty), lab, font=f2, fill=col)
    can = Image.new("RGB", (v.VW + v.SB, v.VH), (18, 20, 24)); can.paste(sim, (0, 0)); dc = ImageDraw.Draw(can); x0 = v.VW + 8; y = 6; t = self.t
    att = r.get("attachment", "physical"); head = "PHYSICAL grasp" if att == "physical" else "FROZEN tool"
    if att == "rigid":
        head = RIGID_HEAD.get(r.get("ctrl"), "RIGID tool " + str(r.get("ctrl")))
    dc.text((x0, y), head, font=f1, fill=(255, 200, 90) if att == "physical" else (150, 200, 255)); y += 22
    words = self.label.split(" · "); row = ""
    for w in words:
        cand = (row + " · " + w) if row else w
        if row and dc.textlength(cand, font=f2) > v.SB - 12:
            dc.text((x0, y), row, font=f2, fill=(220, 220, 220)); y += 16; row = w
        else:
            row = cand
    dc.text((x0, y), row, font=f2, fill=(220, 220, 220)); y += 18
    dc.text((x0, y), "goal", font=f2, fill=(190, 190, 190)); dc.text((x0 + 100, y), "now", font=f2, fill=(190, 190, 190)); y += 15
    if self.gim is not None:
        can.paste(self.gim, (x0, y))
    else:
        dc.text((x0 + 4, y + 36), ("no goal\n(probe)" if t["family"] == "probe" else "orientation\nfree"), font=f2, fill=(140, 180, 255))
    can.paste(self.TH.draw(wxyz_to_R(L["q"][k]).as_matrix()), (x0 + 100, y)); y += 98
    ok_now = r["success"] and r["t_success"] is not None and k >= r["t_success"]; cut = self.n - 1 > self.cap; dropped = r.get("drop_tick") is not None and k >= r["drop_tick"]
    stx = "SUCCESS" if ok_now else ("DROP" if dropped else ("FAILURE" if (k >= self.n - 1 or (cut and k >= self.cap)) else "running")); scol = (90, 220, 120) if stx == "SUCCESS" else ((240, 110, 90) if stx in ("FAILURE", "DROP") else (220, 220, 220))
    goal = ("matched push probe (" + t.get("direction", "") + ")") if t["family"] == "probe" else ((("reorient" if t["family"] == "reorientation" else t["family"]) + " · " + (vb.GOAL.get(t.get("stratum"), "") or "move")) if t["family"] != "reposition" else "reposition")
    gs = r.get("grasp_split", "")
    lines = [(stx, scol, f1), (goal, (220, 220, 220), f2), (f"object: {v.short(t['asset'])}", (205, 205, 205), f2), (f"tool: {v.short(t['tool'])}", (205, 205, 205), f2), (f"grasp :{str(r.get('grasp_id', '')).split(':')[-1]} · {'HELD-OUT' if gs == 'held_out' else ('dev' if gs == 'dev' else 'seen')}", (150, 190, 255) if gs == "held_out" else (160, 160, 160), f2), (f"{t.get('grasp_family', '')} · {t.get('affordance', '')}"[:30], (255, 205, 120) if "unconventional" in str(t.get("affordance", "")) else (180, 200, 170), f2), (f"constraint: {t.get('constraint', 'fixture' if t['n_fix'] else 'none')}", (160, 160, 160), f2)]
    Ff = L["Ff"][k] if k < len(L.get("Ff", [])) else None; slip = L["slip"][k] if k < len(L.get("slip", [])) else None
    lines.append(((f"finger-tool {Ff:.0f} N (sim.)" if att == "physical" else "finger-tool: constrained") if Ff is not None else "", (255, 200, 90) if att == "physical" else (150, 200, 255), f2))
    lines.append(((f"tool slip {slip:.1f} mm" if att == "physical" else "tool slip: N/A (frozen)") if slip is not None else "", (220, 220, 220), f2))
    lines += [(f"{r['id'][4:]}"[:30], (130, 130, 130), f2), (f"tick {k}", (130, 130, 130), f2)]
    for s, col, f in lines:
        if s:
            while len(s) > 4 and dc.textlength(s, font=f) > v.SB - 12:
                s = s[:-2] + "…"
            dc.text((x0, y), s, font=f, fill=col); y += 17 if f is f2 else 21
    return can


_orig_frame = v.Episode.frame; _orig_open = v.Episode.open


def frame(self, k, fonts):
    return frame31(self, k, fonts) if self.man in ("p31", "p32", "p33") else _orig_frame(self, k, fonts)


def open_(self):
    return open31(self) if self.man in ("p31", "p32", "p33") else _orig_open(self)


v.Episode.frame = frame; v.Episode.open = open_

def grid31(spec, out, only=None, concat_only=False):
    """video215b.grid with one addition for the paired mosaics: spec["slot_ticks"][si] fixes the number of simulation ticks shown in slot si
    (episodes that end earlier hold their last frame), so the physical and the frozen mosaic have identical slot timing."""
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
        ticks = int(spec["slot_ticks"][si]) if spec.get("slot_ticks") else min(max(min(e.n, e.cap + 1) for e in eps), cap + 1)
        tp = Path(str(part) + ".tmp.mp4"); v.render_slot(eps, ticks, str(tp), int(spec.get("cols", len(eps))), "", fonts); os.replace(tp, part); print("slot", si, ticks, flush=True)
    if only is not None:
        return
    missing = [p for p in parts if not p.exists()]
    if missing:
        raise SystemExit(f"{len(missing)} slot parts missing (render them first): {missing[:3]}")
    lst = tmpd / "list.txt"; lst.write_text("".join(f"file '{p.name}'\n" for p in parts)); tmp = str(out) + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", tmp], check=True); os.replace(tmp, out); print(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["grid", "concat"]); ap.add_argument("--spec", required=True); ap.add_argument("--out", required=True); ap.add_argument("--only", type=int, default=None); a = ap.parse_args()
    grid31(json.loads(Path(a.spec).read_text()), a.out, a.only, a.mode == "concat")
