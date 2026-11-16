"""Phase 3.6 videos: render-only replay of counted eval36 records (results/phase_3_6/eval/<set>/<ctrl>/<id>[__<cfg>].json). Every frame sets the
logged robot qpos, the logged object pose and (rigid tool) the logged tool pose in a scene built exactly as scripts/v36/eval36.py builds it: the
rigid-attachment environment (phase35.env35.make_rigid_env with the record's tool, catalog grasp T_GT / width and the tool's collision type) or,
for tool == "bare", the bare closed-gripper environment (phase36.bare36.make_bare_env); fixtures from the record (low boxes <= 10 mm), goal marker
/ ghost only where the position is scored. Slot / grid machinery, Thumb, projection and separators come from scripts/v210b/video210b.py; 1.0x
playback (3 frames per 0.1 s tick at 30 fps), 0.4 s white separators, synchronised freeze of early-ending panels (spec["slot_ticks"]).
Sidebar (right, outside the viewport): human-readable method name (CONTROLLERS_36 map), goal / current 3D views, measured status, goal type, object,
effector ("tool <name> grasp gK" or "bare closed gripper"), fixture ("low wall 5 mm" / "no fixture"), train/test exposure from the manifest cell
("object train · tool test"; crossed / deploy / catalog sets: "fresh task"), factorial condition, record id, simulated time. Style "slimforce" draws
the simulated effector->object (orange) and fixture->object (green) normal forces; "slim" draws none.
  PYTHONPATH=src python scripts/v36/video36.py grid --spec spec.json --out out.mp4 [--only i]   /   concat
  spec: {"cols": C, "slots": [[{"rec": path, "manifest": "p36", "style": "slimforce", "label": "...", "cap": 599}, ...], ...], "slot_ticks": [...], "speed": 1.0}"""
import argparse, importlib.util, json, os, re, sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw
from scipy.spatial.transform import Rotation as R
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src")); from opportunistic_play.phase39 import dr39 as DR
from opportunistic_play.reporting.scanthumb import ScanThumb

HERE = Path(__file__).resolve(); ROOT = HERE.parents[2]; sys.path.insert(0, str(ROOT / "src")); _argv = list(sys.argv); sys.argv = [sys.argv[0]]
_s = importlib.util.spec_from_file_location("video210b", ROOT / "scripts/v210b/video210b.py"); v = importlib.util.module_from_spec(_s); _s.loader.exec_module(v); sys.argv = _argv
v.SB = 250
D = ROOT / "docs/cross_effector_wm_3_6"; CAT = json.load(open(ROOT / os.environ.get("OPLAY_CATALOG", "docs/cross_effector_wm_3_5/CATALOG_35.json")))
SETS = ("core", "smoke", "cross_dev", "cross_test", "deploy", "catalog", "factorial")
METHOD = {"a2rk_ref": "Reference — Phase 3.5 controller (W32 model)", "ours36": "Ours — explicit filter + edge risk + graph-trained low-fixture model (W36-G)", "ours36_w32": "Ours (planner) with the reference model W32",
          "ours36_u": "Ablation — uniform-play model (W36-U)", "ours36_nostage": "Ablation — no goal staging", "ours36_legacyfilter": "Ablation — legacy filter fallbacks", "ours36_e0": "Ablation — no edge risk",
          "ours36_rand": "Ablation — random feasible ranking", "pddm36": "Baseline — PDDM optimizer adaptation (W32)", "kpam36": "Baseline — kPAM-inspired contact-frame feedback"}
HEADCOL = {"Ours": (255, 200, 90), "Reference": (150, 200, 255), "Baseline": (200, 165, 255), "Ablation": (190, 190, 190)}
COND = dict(tool_fix="tool + fixture", tool_none="tool, no fixture", bare_fix="bare + fixture", bare_none="bare, no fixture")
GOAL = dict(yaw="yaw turn", face="face change")
T36 = {}
for _set in SETS:
    for _t in json.loads((D / f"MANIFEST_36_{_set}.json").read_text())["trials"]:
        T36[_t["id"]] = dict(_t, set36=_set)
METHOD.update({"ours36_cf": "Flat + contact feedback — frozen planner with the bounded event-guarded executor", "hmlp37": "Hierarchy (L2 ensemble) — depth-2 macro cost + tick model + contact feedback",
               "hdiff37": "Hierarchy (L2 diffusion) — depth-2 macro cost + tick model + contact feedback", "flath2_cf": "Flat depth-2 — tick-level two-step look-ahead + contact feedback", "orc37": "Privileged oracle — simulator ranking of the shared candidates (diagnostic)"})   # Phase 3.7 additions (additive only)


def tool_name(t):
    return "bare closed gripper" if t == "bare" else re.sub(r"^ycb:\d{3}(-[a-z])?_", "", t).replace("phillips_screwdriver", "screwdriver").replace("_", " ")


def effector_label(r):
    return "bare closed gripper" if r["tool"] == "bare" else f"tool {tool_name(r['tool'])} grasp {str(r.get('grasp_id')).split(':')[-1]}"


def fixture_label(r):
    fx = r.get("fixtures") or []
    if not fx:
        return "no fixture"
    h = r.get("height_m") if r.get("height_m") is not None else fx[0].get("height_m", 2 * fx[0]["half"][2]); return f"{(r.get('constraint') or fx[0].get('type') or 'fixture').replace('_', ' ')} {round(1000 * float(h))} mm"


def exposure_label(t):
    c = t.get("cell") or {}
    if "target" in c and "tool" in c:
        return f"object {c['target']} · tool {c['tool']}"
    return "dev smoke task" if t.get("set36") == "smoke" else "fresh task"


def method_name(ctrl):
    return METHOD.get(ctrl, str(ctrl))


def wrap(dc, text, x, y, font, col, width, sep=" ", step=16):
    row = ""
    for w in text.split(sep):
        cand = (row + sep + w) if row else w
        if row and dc.textlength(cand, font=font) > width:
            dc.text((x, y), row, font=font, fill=col); y += step; row = w
        else:
            row = cand
    if row:
        dc.text((x, y), row, font=font, fill=col); y += step
    return y


class Episode36:
    def __init__(self, rec_path, man="p36", style="slimforce", label="", cap=600, seed=0):
        self.cap = cap; self.seed = seed; self.r = json.loads(Path(rec_path).read_text()); self.t = T36[self.r["id"]]; self.style = style; self.label = label; self.man = man; self.n = len(self.r["log"]["q"]); self.bare = self.r["tool"] == "bare"

    def open(self):
        """The eval36 scene (rigid tool at the record's catalog grasp, or the bare closed gripper) with rendering, goal marker / ghost where the position is scored."""
        from opportunistic_play.planning.eval28 import object_spec
        t, r = self.t, self.r; spec_ = DR.sim_spec(object_spec(v.TB, r["asset"]), r.get("phys")); self.cam = tuple(t["cam"]) if t.get("cam") else v.cam_of(t)
        fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(r.get("fixtures") or [])] or None; gh = []
        if t.get("q_goal_xyzw") and t.get("p_goal_xy"):
            from opportunistic_play.objects import ObjectModel
            o = ObjectModel.from_spec(spec_); Rg = R.from_quat(t["q_goal_xyzw"]); z = -Rg.apply(np.asarray(o.hull.vertices))[:, 2].min() + 0.0006; gh = [dict(q_xyzw=t["q_goal_xyzw"], p=[*t["goal_origin_xy"], z], color=[0.15, 0.9, 0.4, 1.0], emission=[0.1, 0.6, 0.25, 1.0])]
        mk = [dict(xy=t["p_goal_xy"])] if t.get("p_goal_xy") else None; kw = dict(render=True, render_size=(v.VW, v.VH), cam=self.cam, object_spec=spec_, fixtures=fx, markers=mk, ghosts=gh, object_collision=r.get("object_collision", "hull"))   # records before 2026-11-14 carry no field: they were simulated with one hull
        if self.bare:
            from opportunistic_play.phase36.bare36 import make_bare_env
            self.env = make_bare_env(**kw)
        else:
            from opportunistic_play.phase35.env35 import make_rigid_env
            G = CAT["grasps"][r["grasp_id"]]; T_GT = np.asarray(r.get("T_GT_declared") or G["T_GT"], float)
            self.env = make_rigid_env(r["tool"], T_GT, grasp_width=G["width"], tool_collision=CAT["tools"][r["tool"]]["collision"], **kw)
        u = self.env.unwrapped; q0 = R.from_quat(t["q_start_xyzw"]); u.set_start(np.array([*t["origin_xy"], 0.03]), np.r_[q0.as_quat()[3], q0.as_quat()[:3]], 0.0); self.env.reset(seed=1000 + int(t["entry_k"]) + 31 * int(r.get("seed", 0))); self.u = u
        # goal / now thumbnails: the textured scan at the simulated scale (2026-11-14; before, the planner hull with facets coloured by body axis)
        self.TH = ScanThumb(spec_["asset"], spec_.get("scale", 1.0), 90) if spec_.get("kind") == "mesh" else v.Thumb(u.obj.hull, 90)
        self.gim = self.TH.draw(R.from_quat(t["q_goal_xyzw"]).as_matrix()) if t.get("q_goal_xyzw") else None

    def close(self):
        self.env.close()

    def frame(self, k, fonts):
        from mani_skill.utils.structs.pose import Pose
        from opportunistic_play.common import wxyz_to_R
        k = min(k, self.n - 1); L = self.r["log"]; u = self.u; r = self.r; t = self.t; f1, f2 = fonts
        u.agent.robot.set_qpos(torch.as_tensor(np.asarray(L["qpos"][k], np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(L["p"][k], np.float32))[None], torch.as_tensor(np.asarray(L["q"][k], np.float32))[None]))
        if not self.bare and getattr(u, "tool", None) is not None:
            u.tool.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(L["tool_p"][k], np.float32))[None], torch.as_tensor(np.asarray(L["tool_q"][k], np.float32))[None]))
        im = self.env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); sim = Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8)); d = ImageDraw.Draw(sim); F = L["F"][k] if k < len(L["F"]) else {}
        if self.style == "slimforce":
            for key, col in (("robot", (255, 140, 30)), ("step", (40, 210, 90))):
                f = F.get(key)
                if f and f[0] > 0.5:
                    x = np.asarray(f[4:7]); vec = np.asarray(f[1:4]); vec = vec / max(np.linalg.norm(vec), 1e-9) * min(0.03 + 0.0012 * f[0], 0.10)
                    a, b = np.asarray(v.project(x, self.cam, (v.VW, v.VH)), float), np.asarray(v.project(x + vec, self.cam, (v.VW, v.VH)), float)
                    d.line([tuple(a), tuple(b)], fill=(0, 0, 0), width=5); d.line([tuple(a), tuple(b)], fill=col, width=3); uu = (b - a) / max(np.linalg.norm(b - a), 1e-6); nrm = np.array([-uu[1], uu[0]]); d.polygon([tuple(b + 9 * uu), tuple(b + 5 * nrm), tuple(b - 5 * nrm)], fill=col, outline=(0, 0, 0))
                    lab = f"{f[0]:.0f} N"; tx, ty = b + 10 * uu + np.array([3, -7]); w_ = d.textlength(lab, font=f2); d.rectangle([tx - 2, ty - 1, tx + w_ + 2, ty + 14], fill=(20, 20, 20)); d.text((tx, ty), lab, font=f2, fill=col)
        can = Image.new("RGB", (v.VW + v.SB, v.VH), (18, 20, 24)); can.paste(sim, (0, 0)); dc = ImageDraw.Draw(can); x0 = v.VW + 8; y = 6; W = v.SB - 12
        name = method_name(r.get("ctrl")); head, _, rest = name.partition(" — "); hcol = HEADCOL.get(head.split(" ")[0], (220, 220, 220))
        if dc.textlength(head, font=f1) <= W:
            dc.text((x0, y), head, font=f1, fill=hcol); y += 22
        else:
            y = wrap(dc, head, x0, y, f2, hcol, W)
        if rest:
            y = wrap(dc, rest, x0, y, f2, hcol, W)
        y = wrap(dc, self.label, x0, y, f2, (220, 220, 220), W, sep=" · ") + 2
        dc.text((x0, y), "goal", font=f2, fill=(190, 190, 190)); dc.text((x0 + 100, y), "now", font=f2, fill=(190, 190, 190)); y += 15
        if self.gim is not None:
            can.paste(self.gim, (x0, y))
        else:
            dc.text((x0 + 4, y + 36), "orientation\nfree", font=f2, fill=(140, 180, 255))
        can.paste(self.TH.draw(wxyz_to_R(L["q"][k]).as_matrix()), (x0 + 100, y)); y += 98
        ok_now = r["success"] and r.get("t_success") is not None and k >= r["t_success"]; cut = self.n - 1 > self.cap; dropped = r.get("drop_tick") is not None and k >= r["drop_tick"]
        stx = "SUCCESS" if ok_now else ("DROP" if dropped else ("FAILURE" if k >= self.n - 1 else (f"cut at tick {self.cap} (record: {'success' if r['success'] else 'failure'})" if (cut and k >= self.cap) else "running"))); scol = (90, 220, 120) if stx == "SUCCESS" else ((240, 110, 90) if stx in ("FAILURE", "DROP") else (220, 220, 220))
        goal = "reposition" if t["family"] == "reposition" else (("reorient" if t["family"] == "reorientation" else t["family"]) + " · " + (GOAL.get(t.get("stratum"), "") or "move"))
        expo = exposure_label(t); fxl = fixture_label(r)
        lines = [(stx, scol, f1), (goal, (220, 220, 220), f2), (f"object: {v.short(r['asset'])}", (205, 205, 205), f2), (effector_label(r), (255, 205, 120) if self.bare else (205, 205, 205), f2), (fxl, (120, 220, 150) if fxl != "no fixture" else (160, 160, 160), f2),
                 (expo, (150, 190, 255) if "test" in expo else (160, 160, 160), f2)]
        lg_ = r.get("log", {}); eRl, epl = lg_.get("eR"), lg_.get("ep")
        if eRl is not None and epl is not None and k < len(eRl):
            # remaining goal error at this tick (logged by the evaluator; only the scored quantities), added 2026-11-16 for the sidebar standard
            er = ([f"{float(eRl[k]):.0f}°"] if t["family"] != "reposition" else []) + ([f"{100 * float(epl[k]):.1f} cm"] if t["family"] != "reorientation" else [])
            # compact form (fits the sidebar): rotation error in deg and planar position error in cm, scored quantities only
            lines.insert(2, ("remaining err " + " · ".join(er), (255, 225, 130), f2))
        if r.get("cond"):
            lines.append((f"condition: {COND.get(r['cond'], r['cond'])}", (255, 205, 120), f2))
        if r.get("object_collision") == "decomp":                                          # simulated object geometry (records before 2026-11-14: one convex hull)
            lines.append(("collision: convex pieces", (160, 160, 160), f2))
        elif r.get("asset") and r.get("tool") is not None:
            lines.append(("collision: one hull (pre-fix)", (255, 170, 120), f2))
        if r.get("phys"):                                                                   # Phase 3.9 randomized physics (simulated values; the controller sees nominal ones)
            ph = r["phys"]; o = ph["obj"]; g = CAT["grasps"].get(r.get("grasp_id"), {})
            lines.append((f"{g.get('family', '')} · {o['mass']:.2f} kg · x{o['scale']:.2f}", (200, 180, 230), f2))
            lines.append((f"mu obj {o['mu']:.2f} tab {ph['table_mu']:.2f} tool {ph['tool_mu']:.2f}", (200, 180, 230), f2))
        if self.style == "slimforce":
            lines.append(("sim. force ■ effector ■ fixture", (170, 170, 170), f2))
        lines += [(r["id"][:34], (130, 130, 130), f2), (f"sim {k / 10:.1f} s · tick {k} · 1.0×", (130, 130, 130), f2)]
        for s, col, f in lines:
            if s:
                while len(s) > 4 and dc.textlength(s, font=f) > W:
                    s = s[:-2] + "…"
                if s.startswith("sim. force"):
                    w1 = dc.textlength("sim. force ", font=f); w2 = dc.textlength("sim. force    effector ", font=f); dc.rectangle([x0 + w1, y + 4, x0 + w1 + 10, y + 14], fill=(255, 140, 30)); dc.rectangle([x0 + w2, y + 4, x0 + w2 + 10, y + 14], fill=(40, 210, 90))
                    s = s.replace("■", "  ")
                dc.text((x0, y), s, font=f, fill=col); y += 17 if f is f2 else 21
        return can


def grid36(spec, out, only=None, concat_only=False):
    """One slot per part file (resumable: existing parts are kept; --only i renders slot i), spec["slot_ticks"][i] fixes the shown ticks of slot i so
    that every panel of a slot (and paired mosaics) share the timing; concat stream-copies the parts."""
    import os, subprocess
    from PIL import ImageFont
    v.REP = {0.6: 5, 1.0: 3}[float(spec.get("speed", 1.0))]
    f1 = ImageFont.truetype(v.FONT, 17); f2 = ImageFont.truetype(v.FONT, 13); fonts = (f1, f2); tmpd = Path(out).with_suffix(".parts"); tmpd.mkdir(parents=True, exist_ok=True); parts = []
    for si, slot in enumerate(spec["slots"]):
        part = tmpd / f"slot_{si:03d}.mp4"; parts.append(part)
        if part.exists() or concat_only or (only is not None and si != only):
            continue
        cap = int((spec.get("slot_caps") or [spec.get("cap", 600)] * len(spec["slots"]))[si])
        eps = [Episode36(p["rec"], p.get("manifest", "p36"), p.get("style", "slimforce"), p.get("label", ""), int(p.get("cap", cap))) if p else v.Blank("no further qualifying episode", None) for p in slot]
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
    grid36(json.loads(Path(a.spec).read_text()), a.out, a.only, a.mode == "concat")
