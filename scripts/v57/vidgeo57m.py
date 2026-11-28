"""COPY of vidgeo57.py (2026-11-27 13:50) parametrised by env for the learned cross-category models: VG_ROOT (eval root, default eval/geo),
VG_TAG (run tag, default O_geo), VG_HEAD / VG_REST (sidebar method lines), VG_FLABEL (panel f label). Everything else unchanged.
Phase 5.7 item 4 qualitative overview: the privileged planner (simulated outcomes, Ours 5.6 settings; tag O_geo) on the other tool-object
combinations (results/phase_5_7/eval/geo/<combo>/<task>/O_geo/root_2NN.json + root_2NN_log.npz, scripts/v57/mpc57s.py) as a 2 x 3 mosaic,
one panel per combination a-f. Copy of the scripts/v56/vid56.py path (scripts/v55/mpcvid55.py Episode52 + scripts/v5/vid5.py grid5, both
imported unchanged) with the system of each record instead of the block system B:
  - system: res["system57"] (asset, tool, grasp id) and the registry it names (docs/cross_effector_wm_5_7/ASSETS_57.json, sha256 prefix checked);
    the system is injected into play5.ASSETS["systems"] exactly as mpc57s.load_system57 does (physics must equal ASSETS_5, asserted), and the
    scene is built as mpc57s builds it: Collector5(asset, tool, grasp, system id) -> make_rigid_env(tool, T_GT, grasp width, tool_collision
    "coacd", object spec, fixtures of the record). Rendering only replays logged states (robot joints, object pose, tool pose per 0.1 s tick);
    physics and outcomes are never touched.
  - sidebar: method, combination, goal / current 3D views (textured scan), measured outcome (after the 30-tick hold; from the record),
    termination, goal, remaining rotation error (and COM error when the goal scores a position), decision / family / phase, object (mass),
    tool and grasp, fixture, task and root, simulated tool -> object (orange) and rail -> object (green) forces, trial id, simulated time.
  - in-scene goal ghost and tabletop marker only when the goal scores a position (reposition, repose); none for reorientation.
  - timing: 1.0x (3 frames per 0.1 s control tick at 30 fps), synchronized rounds (every panel padded to the round's longest trial by
    freezing its final frame), 0.4 s white separators; per-panel segments are kept and concatenated into per-panel full-resolution videos.
Selection (fixed rule, mode `spec`): per combination 9 real counted trials, failures min(3, available) (lost trials first, then round-robin
over tasks reorient / reposition / repose in ascending root order), successes 9 - n_fail, round-robin over the tasks; within reorient and
repose the success list alternates even roots (no face change) and odd roots (face-change goals) in ascending order. Inside a panel the
successes come first (sorted by length so that rounds align), then the failures (sorted by length). Curated qualitative evidence, not a
success-rate estimate (rates: results/phase_5_7/analysis/geo57.md).
  env: P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
    python scripts/v57/vidgeo57.py spec   --out results/phase_5_7/videos/geo/spec_geo.json
    python scripts/v57/vidgeo57.py check  --spec results/phase_5_7/videos/geo/spec_geo.json --qa results/phase_5_7/videos/geo/qa
    python scripts/v57/vidgeo57.py grid   --spec results/phase_5_7/videos/geo/spec_geo.json --out results/phase_5_7/videos/geo_overview.mp4 [--only i]
    python scripts/v57/vidgeo57.py finish --spec results/phase_5_7/videos/geo/spec_geo.json --out results/phase_5_7/videos/geo_overview.mp4
  driver (one guarded unit, one python process at a time): bash scripts/v57/vidgeo57.sh"""
import argparse, hashlib, json, os, subprocess, sys, time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]; os.chdir(ROOT)
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts/v55")); sys.path.insert(0, str(ROOT / "scripts/v55b"))

GEO = Path(os.environ.get("VG_ROOT", "results/phase_5_7/eval/geo")); TAG = os.environ.get("VG_TAG", "O_geo"); TASKS = ("reorient", "reposition", "repose"); ROUNDS = 9; COLS = 3; CAP = 2000
COMBOS = [("a_B2_flat", "a", "wood block + flat screwdriver"), ("b_B2_knife", "b", "wood block + knife"), ("c_FB_phillips", "c", "foam brick + Phillips screwdriver"),
          ("d_OD_marker", "d", "ink-cartridge box + large marker"), ("e_CP_wrench", "e", "cosmetics box + adjustable wrench"), ("f_B2_phillips", "f", os.environ.get("VG_FLABEL", "wood block + Phillips screwdriver (matched block reference)"))]
OBJ_NAME = {"036_wood_block": "wood block", "061_foam_brick": "foam brick", "Office_Depot_HP_74XL75_Remanufactured_Ink_Cartridges_BlackTriColor_2_count": "ink-cartridge box",
            "Perricone_MD_Cold_Plasma_Body": "cosmetics box"}                                        # display names only (sidebar text)
TOOL_NAME = {"ycb:044_flat_screwdriver": "flat screwdriver", "ycb:032_knife": "knife", "ycb:043_phillips_screwdriver": "Phillips screwdriver", "ycb:040_large_marker": "large marker", "ycb:042_adjustable_wrench": "adjustable wrench"}
METHOD_HEAD = os.environ.get("VG_HEAD", "Privileged planner (simulated outcomes)"); METHOD_REST = os.environ.get("VG_REST", "Ours 5.6 settings · not deployable")
SIDEBAR = 300                                                                                           # px (video210b default; vid5 uses 250, too narrow for these labels)
SUCCESS = dict(rot_deg=15.0, pos_cm=3.0, loose_rot_deg=45.0)                                          # = mpc57s SUCCESS54 (record field success_rule, asserted)
LOSS = dict(dz_m=0.12, xy_max_m=0.6)                                                                   # = mpc57s LOSS54 (record field loss_rule, asserted)
SEG_PARAMS = ["-crf", "18", "-preset", "fast", "-threads", "1"]                                       # per-panel segments (kept as the per-panel videos)
MOSAIC_PARAMS = ["-crf", "20", "-preset", "medium", "-threads", "2", "-x264-params", "rc-lookahead=10"]
PART_MB = 95.0


def combo_of(rec):
    return Path(rec).parents[2].name


def atomic_json(obj, path):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True); tmp = path.with_suffix(path.suffix + ".tmp"); tmp.write_text(json.dumps(obj, indent=1, default=str)); os.replace(tmp, path)


# ----------------------------------------------------------------------------------------------------------------------------------- selection
def interleave(a, b):
    out = []
    for i in range(max(len(a), len(b))):
        out += a[i:i + 1] + b[i:i + 1]
    return out


def select_combo(c):
    R = {t: [(f, json.loads(f.read_text())) for f in sorted((GEO / c / t / TAG).glob("root_2??.json"))] for t in TASKS}
    for t in TASKS:
        for f, r in R[t]:
            assert r["status"] == "DONE" and (f.parent / r["log"]).exists(), f
    succ, fail = {}, {}
    for t in TASKS:
        s = [x for x in R[t] if x[1]["success"]]; fail[t] = [x for x in R[t] if not x[1]["success"]]
        succ[t] = s if t == "reposition" else interleave([x for x in s if x[1]["root"] % 2 == 0], [x for x in s if x[1]["root"] % 2 == 1])
    nf = min(ROUNDS // 3, sum(len(v) for v in fail.values())); ns = ROUNDS - nf
    F = []; lost = {t: [x for x in fail[t] if x[1]["lost"]] for t in TASKS}; rest = {t: [x for x in fail[t] if not x[1]["lost"]] for t in TASKS}
    for pool in (lost, rest):                                                                       # vidgeo57m fix: lost first, round-robin over tasks, capped at nf
        while len(F) < nf and any(pool[t] for t in TASKS):
            for t in TASKS:
                if pool[t] and len(F) < nf:
                    F.append(pool[t].pop(0))
    S = []; it = {t: 0 for t in TASKS}
    while len(S) < ns:
        before = len(S)
        for t in TASKS:
            if it[t] < len(succ[t]) and len(S) < ns:
                S.append(succ[t][it[t]]); it[t] += 1
        assert len(S) > before, f"{c}: not enough successes"
    S.sort(key=lambda x: (x[1]["log_ticks"], x[1]["task"], x[1]["root"])); F.sort(key=lambda x: (x[1]["log_ticks"], x[1]["task"], x[1]["root"]))
    n_tot = sum(len(v) for v in R.values()); n_s = sum(len([x for x in R[t] if x[1]["success"]]) for t in TASKS)
    return S + F, dict(n_trials=n_tot, n_success=n_s, n_fail=n_tot - n_s, shown_success=len(S), shown_fail=len(F))


def outcome_word(r):
    return "success" if r["success"] else ("lost" if r["lost"] else "failure")


def build_spec(out):
    slots = [[] for _ in range(ROUNDS)]; panels = {}
    for c, letter, name in COMBOS:
        sel, cnt = select_combo(c)
        assert len(sel) == ROUNDS, (c, len(sel))
        panels[c] = dict(letter=letter, name=name, counts=cnt, trials=[dict(rec=str(f), task=r["task"], root=r["root"], goal=r["goal"]["kind"], face_goal=bool(r["goal"].get("needs_face")), outcome=outcome_word(r),
                                                                          termination=r.get("termination"), log_ticks=int(r["log_ticks"])) for f, r in sel])
        for i, (f, r) in enumerate(sel):
            slots[i].append(dict(rec=str(f), style="slimforce", label=f"{letter} · {name}", cap=CAP))
    slot_ticks = [max(min(json.loads(Path(p["rec"]).read_text())["log_ticks"], CAP + 1) for p in s) for s in slots]
    spec = dict(kind="vidgeo57", tag=TAG, eval_root=str(GEO), created=time.strftime("%Y-%m-%d %H:%M"), cols=COLS, cap=CAP, slots=slots, slot_ticks=slot_ticks, panels=panels,
                rule=__doc__.split("Selection (fixed rule, mode `spec`): ")[1].split("\n  env:")[0].replace("\n", " "),
                method=f"{METHOD_HEAD} — {METHOD_REST}", timing=dict(fps=30, frames_per_tick=3, tick_s=0.1, separator_s=0.4, playback="1.0x"),
                duration_s=round(sum(t * 3 + 12 for t in slot_ticks) / 30.0, 1))
    atomic_json(spec, out); print(json.dumps(dict(slot_ticks=slot_ticks, duration_s=spec["duration_s"], panels={c: [(x["task"], x["root"], x["outcome"], x["log_ticks"]) for x in v["trials"]] for c, v in panels.items()}), indent=1))


# ----------------------------------------------------------------------------------------------------------------------------------- renderer
def load_renderer():
    import vid55b as VB                                                                                # unchanged Phase 5.5 / 5.5b renderer stack (imports mpcvid55, vid5, video36, video210b)
    V = VB.V
    return V


V = None; Episode57 = None


def install():
    global V, Episode57
    V = load_renderer(); P5 = V.P5; P38 = V.P38; v = V.v; v.SB = SIDEBAR

    def inject_system(s57):
        ap_ = Path(s57["assets_file"]); A = json.loads(ap_.read_text()); assert hashlib.sha256(ap_.read_bytes()).hexdigest()[:16] == s57["assets_sha"], f"{ap_} changed since the run"
        for k in ("density", "obj_mu", "table_mu", "tool_mu", "fixture_mu", "scale"):
            assert abs(float(A["physics"][k]) - float(P5.ASSETS["physics"][k])) < 1e-12, f"{ap_}: physics {k} differs from ASSETS_5"
        sid = s57["id"]; sysd = A["systems"][sid]
        if sid in P5.ASSETS["systems"]:
            assert json.dumps(P5.ASSETS["systems"][sid], sort_keys=True) == json.dumps(sysd, sort_keys=True), f"system {sid} differs from the registry"
        else:
            P5.ASSETS["systems"][sid] = sysd
        assert sysd["asset"] == s57["asset"] and abs(float(sysd["mass_kg"]) - float(s57["mass_kg"])) < 1e-9, (sysd["asset"], s57["asset"])
        return P5.ASSETS["systems"][sid]

    class _Episode57(V.Episode52):
        def __init__(self, rec_path, style="slimforce", label="", cap=CAP, seed=0):
            from scipy.spatial.transform import Rotation as R
            from opportunistic_play.common import geodesic_deg
            from opportunistic_play.objects import ObjectModel
            self.cap = cap; self.style = style; self.label = label; rec_path = Path(rec_path); self.rec_path = rec_path; self.r = r = json.loads(rec_path.read_text())
            self.L = dict(np.load(rec_path.parent / r["log"], allow_pickle=True)); self.n = int(len(self.L["phase"])); assert self.n == int(r["log_ticks"]), (rec_path, self.n, r["log_ticks"])
            self.combo = combo_of(rec_path); self.id = f"{self.combo}/{r['task']}/root {r['root']}"
            s57 = r["system57"]; self.s57 = s57; self.sysd = inject_system(s57); self.asset = s57["asset"]; self.tool = s57["tool"]
            self.grasp = P38.CAT["grasps"][s57["grasp_id"]]; assert self.grasp["tool"] == self.tool and abs(float(self.grasp["width"]) - float(s57["grasp_width"])) < 1e-9, (self.grasp["tool"], self.tool)
            assert r["success_rule"] == SUCCESS and r["loss_rule"] == LOSS, (r["success_rule"], r["loss_rule"])
            q = r["goal"]["q_wxyz"]; self.Rg = R.from_quat([q[1], q[2], q[3], q[0]]); self.goal_xy = np.asarray(r["goal"]["xy"], float); q0 = r["start"]["q"]; self.R0 = R.from_quat([q0[1], q0[2], q0[3], q0[0]])
            self.full = bool(r["goal"].get("scored_pos", r["goal"]["kind"] == "full"))
            F = V.C312.feature_builder(); spec = dict(asset=self.asset, scale=1.0, name=f"{self.asset}@s1.0", kind="mesh"); o = F.add_object(spec["name"], ObjectModel.from_spec(spec)); self.com_b = np.asarray(F.O["com"][o], float); self.spec = spec; self.obj = ObjectModel.from_spec(spec)
            man = json.loads((rec_path.parent / "manifest.json").read_text()); assert np.allclose(self.com_b, man["com_b"], atol=2e-6), (self.com_b, man["com_b"])
            Rm = R.from_quat(self.L["cube_q"][:, [1, 2, 3, 0]]); self.com = self.L["cube_p"] + Rm.apply(np.tile(self.com_b, (self.n, 1)))
            self.eR = np.array([geodesic_deg(Rm[k], self.Rg) for k in range(self.n)]); self.ep = 100.0 * np.linalg.norm(self.com[:, :2] - self.goal_xy[None], axis=1); self.dec_route = {}

        def open(self):
            sc = self.r["scene"]; P39 = V.P39
            ns = argparse.Namespace(asset=self.asset, tool=self.tool, seed=int(sc["seed"]), pool=30, k=1, decisions=1, settle=14, scene_limit=1, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
            C = P5.Collector5(ns, json.loads(P38.P31.split_file().read_text()), self.grasp, self.s57["id"]); assert C.spec["asset"] == self.asset, (C.spec, self.asset)
            P39._cur["phys"] = C.phys5; fx = [dict(name=f"fx{k}", center=f["center"], half=f["half"], yaw=f.get("yaw", 0.0), mu=f.get("mu", 0.6)) for k, f in enumerate(sc["fixtures"])]
            start_xy = np.asarray(self.r["start"]["com"][:2], float); self.cam = V.V5.cam5(start_xy, self.goal_xy); gh = []; mk = []
            if self.full:                                                                              # ghost and marker only when the goal scores a position
                z = -self.Rg.apply(np.asarray(self.obj.hull.vertices))[:, 2].min() + 0.0006; p_goal = self.goal_xy - self.Rg.apply(self.com_b)[:2]
                gh = [dict(q_xyzw=self.Rg.as_quat().tolist(), p=[float(p_goal[0]), float(p_goal[1]), float(z)], color=[0.15, 0.9, 0.4, 1.0], emission=[0.1, 0.6, 0.25, 1.0])]; mk = [dict(xy=self.goal_xy.tolist())]
            self.env = P38.make_rigid_env(self.tool, C.T_GT, grasp_width=self.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx, render=True, render_size=(v.VW, v.VH), cam=self.cam, markers=mk, ghosts=gh)
            self.u = self.env.unwrapped; self.env.reset(seed=int(sc["seed"])); self.TH = V.ScanThumb(self.asset, 1.0, 90); self.gim = self.TH.draw(self.Rg.as_matrix())

        def sim_image(self, k, f2):
            """Scene render of logged tick k (robot joints, object pose, tool pose set from the log) with the simulated force arrows."""
            import torch
            from PIL import Image, ImageDraw
            from mani_skill.utils.structs.pose import Pose
            from opportunistic_play.common import wxyz_to_R
            L = self.L; u = self.u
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
            return sim

        def frame(self, k, fonts):
            k = min(k, self.n - 1); return self.sidebar(self.sim_image(k, fonts[1]), k, fonts)

        def sidebar(self, sim, k, fonts):
            from PIL import Image, ImageDraw
            from opportunistic_play.common import wxyz_to_R
            if not hasattr(self, "TH"):                                                                 # layout check without a scene
                self.TH = V.ScanThumb(self.asset, 1.0, 90); self.gim = self.TH.draw(self.Rg.as_matrix())
            k = min(k, self.n - 1); L = self.L; r = self.r; f1, f2 = fonts
            can = Image.new("RGB", (v.VW + v.SB, v.VH), (18, 20, 24)); can.paste(sim, (0, 0)); dc = ImageDraw.Draw(can); x0 = v.VW + 8; y = 6; W = v.SB - 12; V36 = V.V36
            y = V36.wrap(dc, METHOD_HEAD, x0, y, f1, (150, 200, 255), W, step=21); y = V36.wrap(dc, METHOD_REST, x0, y, f2, (150, 200, 255), W)
            y = V36.wrap(dc, self.label, x0, y + 2, f2, (255, 225, 130), W)
            y += 2; dc.text((x0, y), "goal", font=f2, fill=(190, 190, 190)); dc.text((x0 + 100, y), "now", font=f2, fill=(190, 190, 190)); y += 15
            can.paste(self.gim, (x0, y)); can.paste(self.TH.draw(wxyz_to_R(L["cube_q"][k]).as_matrix()), (x0 + 100, y)); y += 98
            last = k >= self.n - 1; g = r["goal"]
            if last:                                                                                    # measured outcome of the record (after the 30-tick hold)
                stx = "SUCCESS" if r["success"] else ("LOST" if r["lost"] else "FAILURE"); scol = (90, 220, 120) if r["success"] else (240, 110, 90)
                why = None if r["success"] else ("object left the table / workspace" if r["lost"] else {"decision_limit": f"decision limit ({r['limit']['decisions']}) reached", "tick_cap": f"tick cap ({r['limit']['cap']} ticks) reached"}.get(r.get("termination"), str(r.get("termination"))))
            else:
                stx = "hold (measuring)" if str(L["phase"][k]) == "HOLD" else "running"; scol = (220, 220, 220); why = None
            lines = [(stx, scol, f1)]
            if why:
                lines.append((why, (240, 150, 130), f2))
            lines.append((V.goal_text(g), (220, 220, 220), f2))
            if last and not r["lost"]:                                                                  # final measured errors against the success thresholds (record final == last logged state, checked)
                rt = SUCCESS["loose_rot_deg"] if g["kind"] == "pos" else SUCCESS["rot_deg"]; okr = self.eR[k] <= rt
                lines.append((f"final rot err {self.eR[k]:.1f}° {'≤' if okr else '>'} {rt:.0f}°", (255, 225, 130) if okr else (240, 150, 130), f2))
                if self.full:
                    okp = self.ep[k] <= SUCCESS["pos_cm"]; lines.append((f"final COM err {self.ep[k]:.2f} cm {'≤' if okp else '>'} {SUCCESS['pos_cm']:.0f} cm", (255, 225, 130) if okp else (240, 150, 130), f2))
            elif not (last and r["lost"]):
                lines.append((f"rot err {self.eR[k]:.0f}°" + (f" · COM err {self.ep[k]:.1f} cm" if self.full else ""), (255, 225, 130), f2))
            fam = V.FAM.get(str(L["family"][k]), str(L["family"][k])); ph = str(L["phase"][k]).lower(); dec = int(L["decision"][k]) + 1; hold = str(L["family"][k]) == "hold"
            lines += [((f"hold after {r['n_decisions']} decisions" if hold else f"decision {dec} / {r['n_decisions']}: {fam} · {ph}"), (205, 205, 205), f2),
                      (f"object: {OBJ_NAME.get(self.asset, self.asset)} ({self.sysd['mass_kg']:.2f} kg)", (205, 205, 205), f2), (f"tool: {TOOL_NAME.get(self.tool, self.tool)}, grasp {self.s57['grasp_id'].split(':')[-1]}", (205, 205, 205), f2),
                      ("fixture: rail 10 × 10 mm", (205, 205, 205), f2), (f"task {r['task']} · root {r['root']}", (205, 205, 205), f2)]
            if self.style == "slimforce":
                lines.append(("sim. force ■ tool ■ rail", (170, 170, 170), f2))
            lines += [("panel: successes, then failures (curated)", (130, 130, 130), f2), (f"sim {k / 10:.1f} s · tick {k} · 1.0×", (130, 130, 130), f2)]
            for s, col, f in lines:
                if s.startswith("sim. force"):
                    w1 = dc.textlength("sim. force ", font=f); w2 = dc.textlength("sim. force    tool ", font=f); dc.rectangle([x0 + w1, y + 4, x0 + w1 + 10, y + 14], fill=(255, 140, 30)); dc.rectangle([x0 + w2, y + 4, x0 + w2 + 10, y + 14], fill=(40, 210, 90)); s = s.replace("■", "  ")
                    dc.text((x0, y), s, font=f, fill=col); y += 17; continue
                y = V36.wrap(dc, s, x0, y, f, col, W, step=17 if f is f2 else 21)                     # wrap, never truncate
            assert y <= v.VH, f"sidebar overflow ({y} px > {v.VH}) at {self.id} tick {k}"
            return can

    Episode57 = _Episode57; V.V5.Episode5 = _Episode57                                                 # grid5 instantiates Episode5 by name
    install_render_slot(v)


def nframes(path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", str(path)], capture_output=True, text=True, timeout=300).stdout.strip()
        return int(out)
    except Exception:
        return -1


def install_render_slot(v):
    """Copy of scripts/v57/lowmem57.py render_slot (same frames, timing, synchronized freeze, white separators) that KEEPS every panel segment
    (<out>.panels/<combo>/<slot>.mp4, x264 CRF 18) for the per-panel videos, refuses blank cells, and stacks with ffmpeg at CRF 20."""
    import imageio
    from PIL import Image

    def render_slot(eps, ticks, out, cols, title, fonts):
        W = v.VW + v.SB; Hm = v.VH; need = ticks * v.REP + v.SEP; segs = []; slot = Path(out).name.split(".")[0]           # out = <parts>/slot_XXX.mp4.tmp.mp4
        pdir = Path(str(Path(out).parent).replace(".parts", ".panels"))
        for j, e in enumerate(eps):
            seg = pdir / e.combo / f"{slot}.mp4"; seg.parent.mkdir(parents=True, exist_ok=True); segs.append(str(seg))
            if seg.exists() and nframes(seg) == need:
                print("reuse", seg, flush=True); continue
            t0 = time.time(); e.open(); tmp = str(seg) + ".w.mp4"
            try:
                wr = imageio.get_writer(tmp, fps=v.FPS, codec="libx264", pixelformat="yuv420p", quality=None, macro_block_size=2, output_params=list(SEG_PARAMS))
                last = None
                for k in range(ticks):
                    if last is not None and k > e.n - 1:
                        a = last                                                                    # synchronized freeze: identical final frame
                    else:
                        can = Image.new("RGB", (W, Hm), (18, 20, 24)); can.paste(e.frame(k, fonts), (0, 0)); a = np.asarray(can)
                        if k >= e.n - 1:
                            last = a
                    for _ in range(v.REP):
                        wr.append_data(a)
                white = np.full((Hm, W, 3), 255, np.uint8)
                for _ in range(v.SEP):
                    wr.append_data(white)
                wr.close(); os.replace(tmp, seg)
            finally:
                e.close()
            print(f"{time.strftime('%H:%M:%S')} segment {seg} ticks {ticks} (trial {e.n}) {time.time() - t0:.0f}s", flush=True)
        n = len(segs); rows = (n + cols - 1) // cols
        if n < rows * cols:
            raise SystemExit("vidgeo57: grid with empty cells requested -- never leave a panel blank")
        lay = "|".join(f"{(i % cols) * W}_{(i // cols) * Hm}" for i in range(n)); ins = sum([["-threads", "1", "-i", x] for x in segs], [])
        flt = "".join(f"[{i}:v]" for i in range(n)) + f"xstack=inputs={n}:layout={lay}[v]"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-filter_threads", "1", *ins, "-filter_complex", flt, "-map", "[v]", "-c:v", "libx264", "-pix_fmt", "yuv420p", *MOSAIC_PARAMS, "-movflags", "+faststart", out], check=True)

    v.render_slot = render_slot


# ----------------------------------------------------------------------------------------------------------------------------------- check
def measured_from_state(ep, k):
    """Rotation / COM error and loss of logged tick k recomputed with the mpc57s rules (cost54 / phys_lost / success54)."""
    r = ep.r; g = r["goal"]; com = ep.com[k]; com0 = np.asarray(r["start"]["com"], float); edge_y = float(r["scene"]["edge_y"])
    lost = bool(abs(com[2] - com0[2]) > LOSS["dz_m"] or com[1] < edge_y or np.linalg.norm(com[:2]) > LOSS["xy_max_m"])
    rot = float(ep.eR[k]); pos = float(ep.ep[k]) if g["scored_pos"] else 0.0
    if lost:
        succ = False
    elif g["kind"] == "pos":
        succ = pos <= SUCCESS["pos_cm"] and rot <= SUCCESS["loose_rot_deg"]
    else:
        succ = rot <= SUCCESS["rot_deg"] and (not g["scored_pos"] or pos <= SUCCESS["pos_cm"])
    return dict(rot=rot, pos_cm=pos, lost=lost, success=bool(succ))


def check(spec_path, qa):
    """(1) every trial of the spec: the logged final state (last tick, after the hold) reproduces the record's measured final errors, loss flag
    and success; (2) one trial per combination (its first failure, else its last success) is opened in the render scene: object / tool /
    grasp of the record are loaded, the replayed final pose read back from the scene equals the log, the control step is 0.1 s, and start /
    middle / final frames are written to <qa>/ for inspection."""
    from PIL import ImageFont
    import torch
    install(); v = V.v; f1 = ImageFont.truetype(v.FONT, 17); f2 = ImageFont.truetype(v.FONT, 13); spec = json.loads(Path(spec_path).read_text()); qa = Path(qa); qa.mkdir(parents=True, exist_ok=True)
    rep = dict(created=time.strftime("%Y-%m-%d %H:%M"), numeric=[], scene=[]); bad = 0
    for s in spec["slots"]:
        for p in s:
            e = Episode57(p["rec"], p["style"], p["label"], p["cap"]); m = measured_from_state(e, e.n - 1); fin = e.r["final"]
            ok = (m["success"] == bool(e.r["success"])) and (m["lost"] == bool(e.r["lost"])) and (e.r["lost"] or (abs(m["rot"] - fin["rot"]) < 0.05 and abs(m["pos_cm"] - fin["pos_cm"]) < 0.02))
            bad += 0 if ok else 1; rep["numeric"].append(dict(id=e.id, ok=bool(ok), record=dict(success=e.r["success"], lost=e.r["lost"], rot=fin.get("rot"), pos_cm=fin.get("pos_cm")), replay=m))
            print(("OK  " if ok else "BAD ") + e.id, m, "record", dict(success=e.r["success"], lost=e.r["lost"], rot=fin.get("rot"), pos_cm=fin.get("pos_cm")), flush=True)
    from PIL import Image
    blank = Image.new("RGB", (v.VW, v.VH), (0, 0, 0)); n_lay = 0
    for s in spec["slots"]:                                                                            # sidebar layout (wrap, no overflow) at the first, last and longest-text ticks of every trial
        for p in s:
            e = Episode57(p["rec"], p["style"], p["label"], p["cap"]); dl = [len(f"{e.L['family'][k]} {e.L['phase'][k]}") for k in range(e.n)]
            for k in sorted({0, e.n - 2, e.n - 1, int(np.argmax(dl))}):
                e.sidebar(blank, k, (f1, f2)); n_lay += 1
    rep["layout_frames_checked"] = n_lay; print("sidebar layout OK on", n_lay, "frames", flush=True)
    picks = {}
    for c, pv in spec["panels"].items():
        fails = [t for t in pv["trials"] if t["outcome"] != "success"]; picks[c] = (fails[0] if fails else pv["trials"][-1])["rec"]
    for c, rec in picks.items():
        e = Episode57(rec, "slimforce", f"{spec['panels'][c]['letter']} · {spec['panels'][c]['name']}", CAP); e.open()
        try:
            u = e.u; dt = float(u.control_timestep); obj_name = str((u.object_spec or {}).get("asset")); tool_name = str(getattr(u, "tool_id", "")); urdf = str(getattr(u, "tool_asset", ""))
            ident_ok = obj_name == e.asset and tool_name == e.tool
            for k, tag in ((0, "start"), (e.n // 2, "mid"), (e.n - 1, "end")):
                im = e.frame(k, (f1, f2)); im.save(qa / f"{c}_{e.r['task']}_root{e.r['root']}_{tag}_t{k / 10:.1f}s.png")
            pp = u.cube.pose.p[0].cpu().numpy() if torch.is_tensor(u.cube.pose.p) else np.asarray(u.cube.pose.p)[0]; qq = u.cube.pose.q[0].cpu().numpy() if torch.is_tensor(u.cube.pose.q) else np.asarray(u.cube.pose.q)[0]
            dp = float(np.linalg.norm(pp - e.L["cube_p"][-1])); dq = float(min(np.linalg.norm(qq - e.L["cube_q"][-1]), np.linalg.norm(qq + e.L["cube_q"][-1])))
            m = measured_from_state(e, e.n - 1); ok = ident_ok and dp < 1e-5 and dq < 1e-5 and abs(dt - 0.1) < 1e-9 and m["success"] == bool(e.r["success"]) and m["lost"] == bool(e.r["lost"])
            bad += 0 if ok else 1
            row = dict(combo=c, id=e.id, ok=bool(ok), control_timestep_s=dt, scene_pose_vs_log=dict(dp_m=dp, dq=dq), object_actor=obj_name, tool_actor=tool_name, tool_urdf=urdf, asset=e.asset, tool=e.tool, grasp=e.s57["grasp_id"],
                       identity_ok=bool(ident_ok), mass_kg=e.sysd["mass_kg"], replay=m, record=dict(success=e.r["success"], lost=e.r["lost"], termination=e.r.get("termination"), final=e.r["final"]), ghost=e.full)
            rep["scene"].append(row); print(("OK  " if ok else "BAD ") + json.dumps(row, default=str), flush=True)
        finally:
            e.close()
    rep["n_bad"] = bad; atomic_json(rep, qa / "check.json"); print("CHECK", "PASS" if bad == 0 else f"FAIL ({bad})", flush=True)
    if bad:
        raise SystemExit(1)


# ----------------------------------------------------------------------------------------------------------------------------------- finish
def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate,nb_frames:format=duration,size", "-of", "json", str(path)], capture_output=True, text=True, check=True).stdout
    j = json.loads(out); s = j["streams"][0]; return dict(width=s["width"], height=s["height"], fps=s["r_frame_rate"], frames=int(s.get("nb_frames", 0)), duration_s=round(float(j["format"]["duration"]), 2), size_mb=round(int(j["format"]["size"]) / 1e6, 1))


def concat(files, out):
    out = Path(out); lst = out.with_suffix(".list.txt"); lst.write_text("".join(f"file '{Path(f).resolve()}'\n" for f in files)); tmp = str(out) + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", "-movflags", "+faststart", tmp], check=True); os.replace(tmp, out); lst.unlink()


def groups_under(files, limit_mb):
    G = [[]]; acc = 0.0
    for f in files:
        mb = Path(f).stat().st_size / 1e6
        if G[-1] and acc + mb > limit_mb:
            G.append([]); acc = 0.0
        G[-1].append(f); acc += mb
    return G


def finish(spec_path, out):
    spec = json.loads(Path(spec_path).read_text()); out = Path(out); parts = out.with_suffix(".parts"); pdir = out.with_suffix(".panels"); ns = len(spec["slots"])
    slots = [parts / f"slot_{i:03d}.mp4" for i in range(ns)]; miss = [s for s in slots if not s.exists()]
    if miss:
        raise SystemExit(f"missing slots: {miss}")
    need = [t * 3 + 12 for t in spec["slot_ticks"]]
    for s, nf in zip(slots, need):
        got = nframes(s); assert got == nf, (s, got, nf)
    concat(slots, out); info = dict(created=time.strftime("%Y-%m-%d %H:%M"), spec=str(spec_path), mosaic=dict(path=str(out), **probe(out)), parts=[], panels={})
    G = groups_under(slots, PART_MB) if info["mosaic"]["size_mb"] > PART_MB else [slots]
    if len(G) > 1:
        for i, g in enumerate(G):
            p = out.with_name(f"{out.stem}_part{i + 1}.mp4"); concat(g, p); info["parts"].append(dict(path=str(p), rounds=[int(Path(x).stem.split("_")[1]) + 1 for x in g], **probe(p)))
    pout = out.with_name(f"{out.stem}_panels"); pout.mkdir(parents=True, exist_ok=True)
    for c, pv in spec["panels"].items():
        segs = [pdir / c / f"slot_{i:03d}.mp4" for i in range(ns)]; assert all(s.exists() for s in segs), c
        full = pout / f"{c}.mp4"; concat(segs, full); row = dict(path=str(full), **probe(full), trials=[f"{t['task']} root {t['root']} {t['outcome']}" for t in pv["trials"]], parts=[])
        if row["size_mb"] > PART_MB:
            for i, g in enumerate(groups_under(segs, PART_MB)):
                p = pout / f"{c}_part{i + 1}.mp4"; concat(g, p); row["parts"].append(dict(path=str(p), rounds=[int(Path(x).stem.split("_")[1]) + 1 for x in g], **probe(p)))
        info["panels"][c] = row
    atomic_json(info, out.with_name(f"{out.stem}_files.json")); print(json.dumps(info, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["spec", "check", "grid", "finish"]); ap.add_argument("--spec", default="results/phase_5_7/videos/geo/spec_geo.json"); ap.add_argument("--out", default="results/phase_5_7/videos/geo_overview.mp4")
    ap.add_argument("--qa", default="results/phase_5_7/videos/geo/qa"); ap.add_argument("--only", type=int, default=None); a = ap.parse_args()
    if a.mode == "spec":
        build_spec(a.out if a.out.endswith(".json") else a.spec)
    elif a.mode == "check":
        check(a.spec, a.qa)
    elif a.mode == "grid":
        install(); Path(a.out).parent.mkdir(parents=True, exist_ok=True); V.V5.grid5(json.loads(Path(a.spec).read_text()), a.out, a.only, False)
    else:
        finish(a.spec, a.out)
