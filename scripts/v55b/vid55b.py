"""Phase 5.5b videos through the unchanged Phase 5.5 renderer (scripts/v55/mpcvid55.py: render-only replay of logged states, 1.0x, white
separators, synchronized freeze, goal/current sidebar, simulated tool and rail forces). This wrapper only adds the Phase 5.5b method names.
  P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src \\
    python scripts/v55b/vid55b.py spec --panel results/phase_5_5/eval/dev55/repose --arms Bcomb2_all PC_face OM_face T1a --order-arm OM_face --max-roots 6 --out results/phase_5_5b/videos/spec_repose
    python scripts/v55b/vid55b.py grid --spec results/phase_5_5b/videos/spec_repose_same.json --out results/phase_5_5b/videos/same_trials_repose.mp4"""
import argparse, json, os, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "v55"))
import mpcvid55 as V

V.METHOD55.update({
    "PC_face": "Diagnostic — planning-consistent outcome model (face head) + MPC",
    "PC_term": "Diagnostic — planning-consistent outcome model (plain head) + MPC",
    "PC_face_cal": "Diagnostic — planning-consistent face head, prior-corrected + MPC",
    "OM_face": "Privileged diagnostic — simulator landing face and loss + learned pose + MPC",
    "Bif": "Physical bifurcation — one primitive, block nudged ≤ 1 mm / 0.5°",
    "PC_face_flip": "Diagnostic — face head, planning-distribution data + teacher face changes (37 299) + MPC",
    "C_all": "Diagnostic — face head, all collected data incl. edge-state face changes (90 206) + MPC",
    "S20_f25": "Diagnostic — face head, 20 000 candidates with 25 % face changes + MPC",
    "PL_pc_face_flip": "Diagnostic — face head, planning-distribution data + teacher face changes (37 299) + MPC",
    "PL_C_all": "Diagnostic — face head, all collected data incl. edge-state face changes (90 206) + MPC",
    "PL_S20_f25": "Diagnostic — face head, 20 000 candidates with 25 % face changes + MPC",
    "PL_Bcomb2_all": "Ours B — teacher-bootstrapped dynamics (mixture + precision + ranking) + MPC",
})



class PredEpisode(V.Episode52):
    """Held-out candidate replay (scripts/v55b/predvid55b.py) with two in-scene ghosts: blue = predicted settled pose with the model's most
    likely landing face, green = predicted pose given the true landing face (privileged). The sidebar replaces the task view: predicted vs
    current orientation, the model's face probabilities, and at the settled end the rotation error of both predictions."""

    def __init__(self, rec_path, style="slimforce", label="", cap=1500, seed=0):
        super().__init__(rec_path, style, label, cap, seed); q = self.r["pred_true"]["q_wxyz"]; self.Rt = V.R.from_quat([q[1], q[2], q[3], q[0]]); self.xy_t = np.asarray(self.r["pred_true"]["xy"], float)

    def open(self):
        sc = self.r["scene"]; C = V.P5.Collector5(argparse.Namespace(asset=self.asset, tool=self.tool, seed=int(sc["seed"]), pool=30, k=1, decisions=1, settle=14, scene_limit=1, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True), json.loads(V.P38.P31.split_file().read_text()), self.grasp, "B")
        V.P39._cur["phys"] = C.phys5; fx = [dict(name=f"fx{k}", center=f["center"], half=f["half"], yaw=f.get("yaw", 0.0), mu=f.get("mu", 0.6)) for k, f in enumerate(sc["fixtures"])]; start_xy = np.asarray(self.r["start"]["com"][:2], float)
        self.cam = V.V5.cam5(start_xy, 0.5 * (self.goal_xy + self.xy_t)); gh = []; hull = np.asarray(self.obj.hull.vertices)
        for Rq, xy, col, em in ((self.Rg, self.goal_xy, [0.25, 0.5, 1.0, 1.0], [0.12, 0.25, 0.75, 1.0]), (self.Rt, self.xy_t, [0.15, 0.9, 0.4, 1.0], [0.1, 0.6, 0.25, 1.0])):
            z = -Rq.apply(hull)[:, 2].min() + 0.0006; p0 = xy - Rq.apply(self.com_b)[:2]; gh.append(dict(q_xyzw=Rq.as_quat().tolist(), p=[float(p0[0]), float(p0[1]), float(z)], color=col, emission=em))
        self.env = V.P38.make_rigid_env(self.tool, C.T_GT, grasp_width=self.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx, render=True, render_size=(V.v.VW, V.v.VH), cam=self.cam, markers=[], ghosts=gh); self.u = self.env.unwrapped; self.env.reset(seed=int(sc["seed"]))
        self.TH = V.ScanThumb(self.asset, 1.0, 90); self.gim = self.TH.draw(self.Rg.as_matrix()); self.gim2 = self.TH.draw(self.Rt.as_matrix())

    def frame(self, k, fonts):
        from PIL import ImageDraw
        can = super().frame(k, fonts); k = min(k, self.n - 1); f1, f2 = fonts; dc = ImageDraw.Draw(can); x0 = V.v.VW + 8; W = V.v.SB - 12; dc.rectangle([V.v.VW, 0, V.v.VW + V.v.SB, V.v.VH], fill=(18, 20, 24)); y = 6
        pi = self.r["pred_info"]; Rk = V.wxyz_to_R(self.L["cube_q"][k]); last = k >= self.n - 1
        y = V.V36.wrap(dc, "Learned prediction vs simulation", x0, y, f1, (120, 180, 255), W, step=22); y = V.V36.wrap(dc, os.environ.get("PRED_MODEL_NAME", "planning-consistent face head") + "; held-out Dev55 candidate", x0, y, f2, (200, 200, 200), W)
        y += 2; dc.text((x0, y), "blue pred.", font=f2, fill=(120, 160, 255)); dc.text((x0 + 100, y), "green pred.", font=f2, fill=(90, 220, 120)); y += 15
        can.paste(self.gim, (x0, y)); can.paste(self.gim2, (x0 + 100, y)); y += 96; dc.text((x0, y), "now (simulated)", font=f2, fill=(190, 190, 190)); y += 15; can.paste(self.TH.draw(Rk.as_matrix()), (x0, y)); y += 96
        lines = [(f"blue: model's face {pi['pred_face']}", (120, 160, 255)), (f"green: true face {pi['true_face']} (privileged)", (90, 220, 120)), (f"P(change) {pi['p_change']:.2f}", (220, 220, 220)), (f"P(true face) {pi['p_true_face']:.2f}", (220, 220, 220)),
                 (f"start face {pi['start_face']}", (205, 205, 205)), (V.FAM.get(pi['family'], pi['family']), (205, 205, 205))]
        if last:
            lines += [(f"settled on face {pi['true_face']}", (255, 225, 130)), (f"error blue {pi['err_own_deg']:.0f}° · green {pi['err_true_face_deg']:.0f}°", (255, 225, 130))]
        else:
            lines += [(f"to blue {V.geodesic_deg(V.R.from_matrix(Rk.as_matrix()), self.Rg):.0f}° · to green {V.geodesic_deg(V.R.from_matrix(Rk.as_matrix()), self.Rt):.0f}°", (220, 220, 220))]
        lines += [("sim. force ■ tool ■ rail", (170, 170, 170)), (self.label[:40], (130, 130, 130)), (f"sim {k / 10:.1f} s · tick {k} · 1.0×", (130, 130, 130))]
        for s, col in lines:
            while len(s) > 4 and dc.textlength(s, font=f2) > W:
                s = s[:-2] + "…"
            if s.startswith("sim. force"):
                w1 = dc.textlength("sim. force ", font=f2); w2 = dc.textlength("sim. force    tool ", font=f2); dc.rectangle([x0 + w1, y + 4, x0 + w1 + 10, y + 14], fill=(255, 140, 30)); dc.rectangle([x0 + w2, y + 4, x0 + w2 + 10, y + 14], fill=(40, 210, 90)); s = s.replace("■", "  ")
            dc.text((x0, y), s, font=f2, fill=col); y += 17
        return can


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["spec", "grid", "concat"]); ap.add_argument("--spec", default=None); ap.add_argument("--panel", default=None); ap.add_argument("--out", required=True); ap.add_argument("--only", type=int, default=None); ap.add_argument("--max-roots", type=int, default=None); ap.add_argument("--arms", nargs="*", default=None); ap.add_argument("--order-arm", default=None); a = ap.parse_args()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    if a.mode == "spec":
        V.build_specs(a.panel, a.out, tuple(a.arms), max_roots=a.max_roots, order_arm=a.order_arm)
    else:
        spec = json.loads(Path(a.spec).read_text())
        if spec.get("episode") == "pred":
            V.V5.Episode5 = PredEpisode
        V.V5.grid5(spec, a.out, a.only, a.mode == "concat")
