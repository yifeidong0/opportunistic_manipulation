"""Phase 5.5 copy of scripts/v54/mpcvid54.py: Phase 5.5 method names, panel-aware start labels (Smoke55 / Dev55 / RecoveryDev55 / Test55 / training), policy rows (no candidate pool; chunk index instead of decision / route). Render-only replay of logged states.
Phase 5.4 copy (scripts/v54/mpcvid54.py): rail layout, three tasks (panel/<task>/<controller>), goal kinds yaw / tilt / pos / full (ghost and
tabletop marker only when the goal scores a position), PHYSICAL loss status, Phase 5.4 method names, ordering by a chosen controller (--order-arm).
Original: Phase 5.2 MPC videos (CLAUDE_INSTRUCTIONS_52 §11.6): render-only replay of counted mpc52 trials recorded with --log (root_<r>.json +
root_<r>_log.npz) in the Phase 5.2 scene (play52 layout: interior step, finite table edge), 1.0× playback (3 frames per 0.1 s tick), 0.4 s white
separators, synchronised freeze of early-ending panels (video210b.render_slot via scripts/v5/vid5.py). Orientation-only goals draw NO in-scene
ghost (user standard: position-free goals show the goal orientation in the sidebar only); full-pose goals draw the goal ghost and the tabletop
COM marker. Sidebar: controller name, goal / current 3D views, measured status (after the 30-tick hold), remaining rotation (and COM) error, the
decided route and stage, decision index with the executing family and executor phase, simulated tool→object (orange) and step→object (green)
forces (style "slimforce"), trial id, simulated time.
Modes: `spec` builds the specs from a panel dir (same-trial 2×2 grids per root: WM-U52 | WM-Cov51R52 | WM-Ours52 | privileged simulator, roots
ordered WM-Ours52 successes first then failures; and a per-controller concatenation), `grid` / `concat` render a spec.
  P39_CTX=p52 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src \\
    python scripts/v52/mpcvid52.py spec --panel results/phase_5_2/mpc/dev24 --out results/phase_5_2/videos/spec_mpc
    python scripts/v52/mpcvid52.py grid --spec results/phase_5_2/videos/spec_mpc_same.json --out results/phase_5_2/videos/mpc_same_trials.mp4"""
import argparse, json, os, sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw
from scipy.spatial.transform import Rotation as R

ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts/v52")); sys.path.insert(0, str(ROOT / "scripts/v51")); sys.path.insert(0, str(ROOT / "scripts/v5"))
sys.path.insert(0, str(ROOT / "scripts/v54")); import scene54  # noqa: F401  (rail layout first)
import play52 as P52
_argv = list(sys.argv); sys.argv = [sys.argv[0]]
import vid5 as V5
sys.argv = _argv
v = V5.v; V36 = V5.V36; P5 = V5.P5; P38 = V5.P38; P39 = V5.P39
from opportunistic_play.common import geodesic_deg, wxyz_to_R
from opportunistic_play.objects import ObjectModel
from opportunistic_play.phase312 import chunks312 as C312
from opportunistic_play.reporting.scanthumb import ScanThumb

METHOD55 = {"T0": "Privileged teacher T0 — simulator ranking of the full candidate pool, one step", "T0ext": "Privileged teacher T0 — 24-decision protocol", "T1a": "Privileged teacher T1 — simulator ranking + refinement candidates + tolerance-aware cost", "T1": "Privileged teacher T1 — simulator ranking + refinement candidates + tolerance-aware cost",
            "Full54ext": "Baseline — Phase 5.4 learned dynamics (Full54) + MPC, 24 decisions", "Full54": "Baseline — Phase 5.4 learned dynamics (Full54) + MPC, Phase 5.4 decision limits", "Bnew_all": "Ablation — Full54 recipe on teacher-collected data + MPC", "Bnew_cap": "Ablation — Full54 recipe on size-matched teacher data + MPC", "Bcomb_all": "Ours B — teacher-bootstrapped dynamics (mixture + precision + ranking) + MPC", "Bmode_all": "Ablation — teacher data + mixture decoder + MPC", "Bcomb2_all": "Ours B — teacher-bootstrapped dynamics (mixture + precision + ranking) + MPC", "Bfinal": "Ours B — B-combined + one dynamics-aggregation round + MPC",
            "T0cf": "Counterfactual — T0 candidates simulated from one decision state", "A_DP_S1": "Ours A — goal-conditioned Diffusion Policy (successes)", "A_DP_SR": "Ours A — goal-conditioned Diffusion Policy (successes + recovery)", "A_DP_DA": "Ours A — goal-conditioned Diffusion Policy (+ policy DAgger)", "A_BC": "Baseline — Gaussian-mixture behaviour cloning (same data)"}
METHOD = {"Base54": "Baseline — Phase 5.2-recipe ensemble on balanced play + MPC (Base54)", "A1_r2": "Ablation — Base54 + matched on-policy aggregation (DAgger, A1)", "Full54": "Ours — frozen Phase 5.4 stack: on-policy data + executor tokens + settled-end head, MPC (Full54)", "sim_full": "Privileged — simulator ranking of the full pool (diagnostic)", "WM-Ours52": "Ours — ensemble world model trained on staged rare-transition play + route-stage MPC", "WM-Cov51R52": "Baseline — same model trained on coverage-only play + route-stage MPC", "WM-U52": "Baseline — same model trained on uniform play + route-stage MPC", "WM-G3R52": "Baseline — same model trained on graph-continuation play + route-stage MPC", "WM-Ours52-matchedN": "Ablation — ours with the matched transition count",
          "sim": "Privileged — simulator ranking of the same candidates (diagnostic)", "random": "Baseline — random choice among the same candidates"}
FAM = dict(policy="policy chunk", pause="safety pause", root="start", slide="slide push", poke="poke", yawarc="yaw arc", tpivot="table pivot", hpivot="fixture pivot", seat="transport to step", to_edge="transport to edge", eflip5="edge flip", rand="random interaction", recontact="re-contact", hold="hold")


def panel_of(r):
    if r.get("continuation") or (r.get("start") or {}).get("root", {}) and isinstance((r.get("start") or {}).get("root"), dict) and (r["start"]["root"].get("start_file") or r["start"]["root"].get("continuation")):
        return "start: disturbed state (RecoveryDev55)" if 2_000_000 <= int(r["root"]) < 3_000_000 else "start: learner-visited state"
    rt = int(r["root"])
    return "start: sealed Test55 root (untouched)" if 500 <= rt <= 595 else ("start: Dev55 root" if 200 <= rt <= 223 else ("start: Smoke55 root" if 100 <= rt <= 107 else ("start: training root" if rt >= 1000 else f"start: root {rt}")))


def goal_text(g):
    k = g["kind"]
    if k == "yaw":
        return f"goal: yaw {g.get('yaw_deg') or 0:+.0f}° (orientation only)"
    if k == "tilt":
        return f"goal: 90° tilt → face {g['face']} (orientation only)"
    if k == "pos":
        return f"goal: move COM {100 * (g.get('dist_m') or 0):.0f} cm (rot ≤ 45°)"
    return f"goal: " + (f"face {g['face']} + " if g.get("needs_face") else "") + f"yaw {g.get('yaw_deg') or 0:+.0f}° + COM target"


class Episode52(V5.Episode5):
    def __init__(self, rec_path, style="slimforce", label="", cap=1500, seed=0):
        self.cap = cap; self.style = style; self.label = label; rec_path = Path(rec_path); self.r = json.loads(rec_path.read_text()); self.L = dict(np.load(rec_path.parent / self.r["log"], allow_pickle=True)); self.n = int(len(self.L["phase"])); self.id = f"{self.r['task']}/{self.r['tag']}/root {self.r['root']}"
        sysd = P5.ASSETS["systems"]["B"]; self.sysd = sysd; self.asset = sysd["asset"]; self.tool = P5.ASSETS["tool"]; self.grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]; r = self.r
        q = r["goal"]["q_wxyz"]; self.Rg = R.from_quat([q[1], q[2], q[3], q[0]]); self.goal_xy = np.asarray(r["goal"]["xy"], float); q0 = r["start"]["q"]; self.R0 = R.from_quat([q0[1], q0[2], q0[3], q0[0]]); self.full = bool(r["goal"].get("scored_pos", r["goal"]["kind"] == "full"))
        F = C312.feature_builder(); spec = dict(asset=self.asset, scale=1.0, name=f"{self.asset}@s1.0", kind="mesh"); o = F.add_object(spec["name"], ObjectModel.from_spec(spec)); self.com_b = np.asarray(F.O["com"][o], float); self.spec = spec; self.obj = ObjectModel.from_spec(spec)
        Rm = R.from_quat(self.L["cube_q"][:, [1, 2, 3, 0]]); com = self.L["cube_p"] + Rm.apply(np.tile(self.com_b, (self.n, 1))) if self.n else self.L["cube_p"]
        self.eR = np.array([geodesic_deg(Rm[k], self.Rg) for k in range(self.n)]); self.ep = 100.0 * np.linalg.norm(com[:, :2] - self.goal_xy[None], axis=1); self.dec_route = {d["decision"]: (d.get("route"), d.get("selected_route"), d.get("need_prep")) for d in r["decisions"]}

    def open(self):
        if "scene" not in self.r:                                                                     # Phase 5.4 records do not store the scene: rebuild it exactly as mpc54 did (Collector5 seed 5290, scene5(root))
            C0 = P5.Collector5(argparse.Namespace(asset=self.asset, tool=self.tool, seed=5290, pool=30, k=1, decisions=1, settle=14, scene_limit=1, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True), json.loads(P38.P31.split_file().read_text()), self.grasp, "B"); self.r["scene"] = C0.scene5(int(self.r["root"]))
        sc = self.r["scene"]; C = P5.Collector5(argparse.Namespace(asset=self.asset, tool=self.tool, seed=int(sc["seed"]), pool=30, k=1, decisions=1, settle=14, scene_limit=1, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True), json.loads(P38.P31.split_file().read_text()), self.grasp, "B")
        P39._cur["phys"] = C.phys5; fx = [dict(name=f"fx{k}", center=f["center"], half=f["half"], yaw=f.get("yaw", 0.0), mu=f.get("mu", 0.6)) for k, f in enumerate(sc["fixtures"])]; start_xy = np.asarray(self.r["start"]["com"][:2], float); self.cam = V5.cam5(start_xy, self.goal_xy)
        gh = []; mk = []
        if self.full:                                                                                      # ghost and marker only when the goal scores a position
            z = -self.Rg.apply(np.asarray(self.obj.hull.vertices))[:, 2].min() + 0.0006; p_goal = self.goal_xy - self.Rg.apply(self.com_b)[:2]
            gh = [dict(q_xyzw=self.Rg.as_quat().tolist(), p=[float(p_goal[0]), float(p_goal[1]), float(z)], color=[0.15, 0.9, 0.4, 1.0], emission=[0.1, 0.6, 0.25, 1.0])]; mk = [dict(xy=self.goal_xy.tolist())]
        self.env = P38.make_rigid_env(self.tool, C.T_GT, grasp_width=self.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx, render=True, render_size=(v.VW, v.VH), cam=self.cam, markers=mk, ghosts=gh); self.u = self.env.unwrapped; self.env.reset(seed=int(sc["seed"]))
        self.TH = ScanThumb(self.asset, 1.0, 90); self.gim = self.TH.draw(self.Rg.as_matrix())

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
        name = METHOD55.get(r["tag"]) or next((v_ for k_, v_ in sorted(METHOD55.items(), key=lambda kv: -len(kv[0])) if r["tag"].startswith(k_)), None) or r["tag"]; head, _, rest = name.partition(" — "); hcol = V36.HEADCOL.get(head.split(" ")[0], (220, 220, 220))
        y = V36.wrap(dc, head, x0, y, f1 if dc.textlength(head, font=f1) <= W else f2, hcol, W, step=22 if dc.textlength(head, font=f1) <= W else 16)
        if rest:
            y = V36.wrap(dc, rest, x0, y, f2, hcol, W)
        if self.label:
            y = V36.wrap(dc, self.label, x0, y, f2, (220, 220, 220), W, sep=" · ")
        y += 2; dc.text((x0, y), "goal", font=f2, fill=(190, 190, 190)); dc.text((x0 + 100, y), "now", font=f2, fill=(190, 190, 190)); y += 15
        can.paste(self.gim, (x0, y)); can.paste(self.TH.draw(wxyz_to_R(L["cube_q"][k]).as_matrix()), (x0 + 100, y)); y += 98
        last = k >= self.n - 1; stx = ("SUCCESS" if r["success"] else ("LOST" if r["lost"] else ("FACE CHANGED, goal missed" if r.get("face_change") else "FAILURE"))) if last else ("hold" if L["phase"][k] == "HOLD" else "running"); scol = (90, 220, 120) if stx == "SUCCESS" else ((240, 110, 90) if stx in ("FAILURE", "LOST") else (220, 220, 220))
        if r.get("status_text"):                                                                         # counterfactual branch view: the branch's own outcome, not a task verdict
            stx = r["status_text"] if last else "candidate running"; scol = tuple(r.get("status_color", (220, 220, 220)))
        fam = FAM.get(str(L["family"][k]), str(L["family"][k])); ph = str(L["phase"][k]).lower(); di = int(L["decision"][k]); dec = di + 1; hold = str(L["family"][k]) == "hold"; rt = self.dec_route.get(di, (None, None, None))
        g = r["goal"]; lines = [(stx, scol, f1), (goal_text(g), (220, 220, 220), f2), (f"remaining rotation err {self.eR[k]:.0f}°" + (f" · COM err {self.ep[k]:.1f} cm" if self.full else ""), (255, 225, 130), f2),
                                (f"decided route {rt[0] or '–'}" + (" (preparation)" if rt[2] else "") + f" · executing {rt[1] or 'library'}", (150, 200, 255), f2), ((f"hold after {r['n_decisions']} decisions" if hold else f"decision {dec} / {r['n_decisions']}: {fam} · {ph}"), (205, 205, 205), f2),
                                (f"object: {v.short(self.asset)} ({self.sysd['mass_kg']:.2f} kg)", (205, 205, 205), f2), (f"tool {V36.tool_name(self.tool)} grasp g0 · rail 10 × 10 mm", (205, 205, 205), f2), (panel_of(r), (160, 160, 160), f2), ((f"task {r['task']} · pool {r.get('pool', 'fixed')} (same pool for every selector)") if r.get("arm") != "policy" else f"task {r['task']} · native commands, 2 of 16 executed per chunk", (160, 160, 160), f2)]
        if r.get("arm") == "policy":
            lines[3] = ("policy: no candidate pool, no world model", (150, 200, 255), f2); lines[4] = (("hold (stop rule met)" if hold else f"chunk {di} · {ph}"), (205, 205, 205), f2)
        if self.style == "slimforce":
            lines.append(("sim. force ■ tool ■ rail", (170, 170, 170), f2))
        lines += [(self.id[:34], (130, 130, 130), f2), (f"sim {k / 10:.1f} s · tick {k} · 1.0×", (130, 130, 130), f2)]
        for s, col, f in lines:
            while len(s) > 4 and dc.textlength(s, font=f) > W:
                s = s[:-2] + "…"
            if s.startswith("sim. force"):
                w1 = dc.textlength("sim. force ", font=f); w2 = dc.textlength("sim. force    tool ", font=f); dc.rectangle([x0 + w1, y + 4, x0 + w1 + 10, y + 14], fill=(255, 140, 30)); dc.rectangle([x0 + w2, y + 4, x0 + w2 + 10, y + 14], fill=(40, 210, 90)); s = s.replace("■", "  ")
            dc.text((x0, y), s, font=f, fill=col); y += 17 if f is f2 else 21
        return can


V5.Episode5 = Episode52                                                                                 # grid5 instantiates Episode5 by name


def build_specs(panel, out, arms=("random", "Base54", "Full54", "sim"), cap=1500, max_roots=None, order_arm=None):
    panel = Path(panel); recs = {}; order_arm = order_arm or arms[min(2, len(arms) - 1)]
    for arm in arms:
        for f in sorted((panel / arm).glob("root_*.json")):  # panel = <panel dir>/<task>
            r = json.loads(f.read_text())
            if r.get("status") == "DONE" and r.get("log") and (f.parent / r["log"]).exists():
                recs.setdefault(arm, {})[r["root"]] = (f, r)
    common = sorted(set.intersection(*[set(recs.get(a, {})) for a in arms])) if all(a in recs for a in arms) else []
    key = lambda rt: (0 if recs[order_arm][rt][1]["success"] else 1, rt); roots = sorted(common, key=key)
    if max_roots:                                                                                     # mosaic convention: first two thirds successes of the ordering controller, then one third failures (root order inside each group)
        succ = [rt for rt in roots if recs[order_arm][rt][1]["success"]]; fail = [rt for rt in roots if not recs[order_arm][rt][1]["success"]]; n_s = min(len(succ), int(round(2 * max_roots / 3))); n_f = min(len(fail), max_roots - n_s); n_s = min(len(succ), max_roots - n_f); roots = succ[:n_s] + fail[:n_f]
    same = dict(cols=2, cap=cap, slots=[], slot_ticks=[]); outcomes = {}
    for rt in roots:
        slot = []; n_max = 0
        for arm in arms:
            f, r = recs[arm][rt]; n = int(r.get("log_ticks", 0)); n_max = max(n_max, min(n, cap + 1)); slot.append(dict(rec=str(f), style="slimforce", label=f"root {rt} · {r['goal']['kind']} goal · {'success' if r['success'] else ('lost' if r['lost'] else 'failure')}")); outcomes.setdefault(arm, {})[rt] = dict(success=r["success"], face_change=r.get("face_change"), lost=r["lost"])
        same["slots"].append(slot); same["slot_ticks"].append(n_max)
    Path(str(out) + "_same.json").write_text(json.dumps(same, indent=1)); concat = {}
    for arm in arms:
        rs = sorted(recs.get(arm, {}), key=lambda rt: (0 if recs[arm][rt][1]["success"] else 1, rt)); concat[arm] = dict(cols=1, cap=cap, slots=[[dict(rec=str(recs[arm][rt][0]), style="slimforce", label=f"root {rt} · {recs[arm][rt][1]['goal']['kind']} goal")] for rt in rs], slot_ticks=[min(int(recs[arm][rt][1].get("log_ticks", 0)), cap + 1) for rt in rs])
        Path(str(out) + f"_concat_{arm}.json").write_text(json.dumps(concat[arm], indent=1))
    Path(str(out) + "_outcomes.json").write_text(json.dumps(dict(roots=roots, order=f"{order_arm}: first two thirds successes (root order), then one third failures — curated qualitative selection, not a success-rate estimate", outcomes=outcomes), indent=1)); print("specs", len(roots), "common roots;", {a: len(recs.get(a, {})) for a in arms})


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["spec", "grid", "concat"]); ap.add_argument("--spec", default=None); ap.add_argument("--panel", default=None); ap.add_argument("--out", required=True); ap.add_argument("--only", type=int, default=None); ap.add_argument("--max-roots", type=int, default=None); ap.add_argument("--arms", nargs="*", default=None); ap.add_argument("--order-arm", default=None); a = ap.parse_args()
    if a.mode == "spec":
        build_specs(a.panel, a.out, tuple(a.arms) if a.arms else ("random", "Base54", "Full54", "sim"), max_roots=a.max_roots, order_arm=a.order_arm)
    else:
        V5.grid5(json.loads(Path(a.spec).read_text()), a.out, a.only, a.mode == "concat")
