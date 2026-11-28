"""Phase 5.7 video 2 -- world-model prediction accuracy of C_all (planning-consistent face head trained on all 90 206 collected candidates,
results/phase_5_5b/models/ctl/C_all) on HELD-OUT candidates of the natural evaluation set (Dev55 / ValPred55 decision groups, the pc55b
held-out cache results/phase_5_5b/data/pc_cache.pt Yv / Gv; C_all never trained on them).
Categories = the C_all metrics definition (scripts/v55b/pc55b.py evaluate, lost candidates excluded): face change = support face changes;
refinement = settled COM moves < 2 cm and rotation < 10 deg; other motion = everything else.
Selection rule (fixed): per category, held-out candidates whose trial has a saved decision snapshot, ordered by sha256(file|decision|candidate);
a candidate is accepted when its exact replay (scripts/v55b/predvid55b.py machinery) reproduces the recorded settled end (same support face,
< 3 deg, < 1.5 cm planar COM); otherwise it is skipped and listed. The first 3 accepted per category fill one row of a 3 x 3 grid (rows:
refinement, other motion, face change); a category with fewer than 3 accepted shrinks the grid (no blank panels).
In-scene ghosts are PREDICTIONS of the settled end pose, not trajectories: blue = C_all with its most likely landing face, green = C_all's pose
head given the TRUE landing face (privileged). Rendered by scripts/v55b/vid55b.py PredEpisode (ghosts) with a Phase 5.7 sidebar, 1.0x, through
scripts/v5/vid5.py grid5 (synchronized freeze, 0.4 s white separators).
  select: P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src python scripts/v57/wmvid57.py select --out results/phase_5_7/videos/wm
  render: ... python scripts/v57/wmvid57.py grid --spec results/phase_5_7/videos/wm/spec_wm.json --out results/phase_5_7/videos/wm_accuracy.mp4"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]; os.chdir(ROOT)
sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b"); sys.path.insert(0, "scripts/v57")

CATS = ("refine", "other", "face"); CAT_NAME = {"face": "face change", "refine": "refinement (small push / yaw)", "other": "other motion"}; CAT_COL = {"face": (255, 170, 60), "refine": (110, 220, 130), "other": (170, 200, 255)}
MODEL = "results/phase_5_5b/models/ctl/C_all"; TOL = dict(deg=3.0, cm=1.5)


def wxyz(Rm):
    from scipy.spatial.transform import Rotation as R
    q = R.from_matrix(np.asarray(Rm, float)).as_quat(); return [float(q[3]), float(q[0]), float(q[1]), float(q[2])]


def select(a):
    import torch
    import pc55b as PC
    import predict55b as PB
    from datavid57 import replay
    out = Path(a.out); (out / "cache").mkdir(parents=True, exist_ok=True); geod = PB.geod
    C = torch.load("results/phase_5_5b/data/pc_cache.pt", weights_only=False); Yv, Xv = C["Yv"], C["Xv"]; Gv = C["Gv"]; G = Gv.groups if hasattr(Gv, "groups") else Gv; del C
    has_snap = {}; pools = {c: [] for c in CATS}
    for i, y in enumerate(Yv):
        if y["lost"]:
            continue
        g = G[y["g"]]; f = g["file"]
        if f not in has_snap:
            r = json.loads(Path(f).read_text()); has_snap[f] = bool(r.get("snapshots")) and (Path(f).parent / str(r.get("snapshots"))).exists()
        if not has_snap[f]:
            continue
        mv_c = 100 * np.linalg.norm(y["ce"][:2] - y["com0"][:2]); mv_r = geod(y["Re"], y["R0"]); cat = "face" if PC.face_of(y["Re"]) != PC.face_of(y["R0"]) else ("refine" if (mv_c < 2 and mv_r < 10) else "other")
        pools[cat].append((hashlib.sha256(f"{f}|{g['d']}|{y['j']}".encode()).hexdigest(), i))
    n_all = {c: len(v) for c, v in pools.items()}; print("held-out non-lost candidates with snapshot per category", n_all, "of", len(Yv), "held-out; files with snapshot", sum(has_snap.values()), "/", len(has_snap), flush=True)
    order = {c: [i for _, i in sorted(v)][:a.max_tries] for c, v in pools.items()}; keys = {i: k for c in pools for k, i in pools[c]}; idx = sorted({i for v in order.values() for i in v})
    M = torch.load(Path(MODEL) / "model.pt", weights_only=False, map_location="cpu"); nets = [PC.Net(M["d_in"], M["head"]) for _ in M["nets"]]
    for n_, sd in zip(nets, M["nets"]):
        n_.load_state_dict(sd); n_.eval()
    mu = M["mu"].numpy() if hasattr(M["mu"], "numpy") else np.asarray(M["mu"]); sd_ = M["sd"].numpy() if hasattr(M["sd"], "numpy") else np.asarray(M["sd"])
    with torch.no_grad():
        P = PC.decode(torch.stack([n_(torch.as_tensor(np.clip((Xv[idx] - mu) / sd_, -8, 8), dtype=torch.float32)) for n_ in nets]), [Yv[i] for i in idx], M["head"])
    pos = {i: k for k, i in enumerate(idx)}
    P5 = PB.MP.P5; P38 = PB.MP.P38; split = json.loads(P38.P31.split_file().read_text()); sysd = P5.ASSETS["systems"]["B"]; grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]
    ns = argparse.Namespace(asset=sysd["asset"], tool=P5.ASSETS["tool"], seed=5590, pool=30, k=8, decisions=10, settle=14, scene_limit=900, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    Cc = P5.Collector5(ns, split, grasp, "B"); ctx = dict(PB=PB, PC=PC); acc = {c: [] for c in CATS}; skipped = []
    for c in CATS:
        for i in order[c]:
            if len(acc[c]) >= a.per_cat:
                break
            y = Yv[i]; g = G[y["g"]]; key = keys[i]; cf = out / "cache" / f"{key[:16]}.json"; fn = f"wm_{c}_r{g['root']}_d{g['d']}_c{y['j']}"
            uu_ci = None
            if cf.exists():
                res = json.loads(cf.read_text())
            else:
                r = json.loads(Path(g["file"]).read_text()); dec = next(x for x in r["decisions"] if int(x["decision"]) == g["d"])
                uu_ci = int(g["valid"][y["j"]]) if "valid" in g else next((q for q, x in enumerate(dec["cands"]) if x["u"] == g["cands"][y["j"]]), None)
                if uu_ci is None:
                    raise SystemExit(f"candidate {g['file']} d{g['d']} j{y['j']} not found in the record's decision")
                row = dict(file=g["file"], d=int(g["d"]), ci=int(uu_ci), Re=y["Re"], ce=y["ce"]); t0 = time.time(); ok, info, L = replay(Cc, row, out, ctx)
                res = dict(ok=ok, key=key, fn=fn, ci=int(uu_ci), **{kk: info[kk] for kk in ("replay_err_deg", "replay_err_cm", "same_face", "ticks")}, wall_s=round(time.time() - t0, 1))
                if ok:
                    np.savez_compressed(out / f"{fn}_log.npz", **L); k = pos[i]; f0 = PC.face_of(y["R0"]); ft = PC.face_of(y["Re"]); fi = PC.FACES.index(ft); fo = PC.face_of(P["R"][k]); c0 = np.asarray(y["com0"], float); ce = np.asarray(y["ce"], float)
                    own = dict(kind="full", scored_pos=True, needs_face=False, q_wxyz=wxyz(P["R"][k]), xy=np.asarray(P["com"][k][:2], float).tolist(), face=fo)
                    tru = dict(q_wxyz=wxyz(P["Rf"][k][fi]), xy=np.asarray(P["cf"][k][fi][:2], float).tolist(), face=ft)
                    pi = dict(i=int(i), cat=c, root=int(g["root"]), task=g["task"], tag=g["tag"], file=g["file"], d=int(g["d"]), j=int(y["j"]), ci=int(uu_ci), family=y["family"], start_face=f0, true_face=ft, pred_face=fo,
                              p_true_face=float(P["face_prob"][k][fi]), p_change=float(1 - P["face_prob"][k][PC.FACES.index(f0)]), p_lost=float(P["p_lost"][k]),
                              pred_rot_deg=geod(P["R"][k], y["R0"]), pred_com_cm=100 * float(np.linalg.norm(P["com"][k][:2] - c0[:2])), true_rot_deg=geod(P["Rf"][k][fi], y["R0"]), true_com_cm=100 * float(np.linalg.norm(P["cf"][k][fi][:2] - c0[:2])),
                              meas_rot_deg=geod(y["Re"], y["R0"]), meas_com_cm=100 * float(np.linalg.norm(ce[:2] - c0[:2])),
                              err_own_deg=geod(P["R"][k], y["Re"]), err_own_cm=100 * float(np.linalg.norm(P["com"][k][:2] - ce[:2])), err_true_face_deg=geod(P["Rf"][k][fi], y["Re"]), err_true_face_cm=100 * float(np.linalg.norm(P["cf"][k][fi][:2] - ce[:2])),
                              replay_err_deg=info["replay_err_deg"], replay_err_cm=info["replay_err_cm"])
                    pr = dict(task=g["task"], tag="PredGhost", root=int(g["root"]), arm="sim", goal=own, pred_true=tru, pred_info=pi, pool="full", start=dict(p=info["start_p"], q=info["start_q"], com=info["start_com"], face=f0), decisions=[], n_decisions=int(g["d"]) + 1, success=False, lost=False, face_change=c == "face", log=f"{fn}_log.npz", log_ticks=info["ticks"], scene=info["scene"], status="DONE")
                    tmp = out / f"{fn}.json.tmp"; tmp.write_text(json.dumps(pr)); os.replace(tmp, out / f"{fn}.json"); res["pred_info"] = pi
                tmp = Path(str(cf) + ".tmp"); tmp.write_text(json.dumps(res)); os.replace(tmp, cf)
            print(c, "ok" if res["ok"] else "SKIP", json.dumps({kk: res[kk] for kk in ("fn", "replay_err_deg", "replay_err_cm", "same_face", "ticks")}), res.get("wall_s"), flush=True)
            if res["ok"]:
                acc[c].append(dict(rec=str(out / f"{res['fn']}.json"), ticks=res["ticks"], info=res["pred_info"]))
            else:
                skipped.append(dict(category=c, file=g["file"], root=int(g["root"]), d=int(g["d"]), j=int(y["j"]), replay_err_deg=res["replay_err_deg"], replay_err_cm=res["replay_err_cm"], same_face=res["same_face"], reason="replay did not reproduce the recorded settled end (" + ("different support face" if not res["same_face"] else f"{res['replay_err_deg']:.1f} deg / {res['replay_err_cm']:.2f} cm") + f"; tolerance {TOL['deg']} deg / {TOL['cm']} cm, same face)"))
    keep = [c for c in CATS if len(acc[c]) >= a.per_cat]; slots = []; shown = []
    for c in keep:
        for e in acc[c][:a.per_cat]:
            pi = e["info"]; slots.append(dict(rec=e["rec"], style="slimforce", label=f"{'Dev55' if 'dev55' in pi['file'] else 'ValPred55'} {pi['task']} root {pi['root']} · dec {pi['d']} · cand {pi['ci']}")); shown.append(pi)
    rule = (f"per category (refinement / other motion / face change, C_all metrics definitions, lost excluded), held-out Dev55 / ValPred55 candidates of trials with a saved decision snapshot ordered by sha256(file|decision|candidate); "
            f"the first {a.per_cat} whose exact replay reproduces the recorded settled end (same support face, < {TOL['deg']} deg, < {TOL['cm']} cm planar COM)")
    spec = dict(cols=a.per_cat, cap=900, episode="wm", slots=[slots], slot_ticks=[min(max(json.loads(Path(p["rec"]).read_text())["log_ticks"] for p in slots), 901)], rule=rule)
    (out / "spec_wm.json").write_text(json.dumps(spec, indent=1))
    met = json.loads((Path(MODEL) / "metrics.json").read_text()); nat = met["natural"]
    cap = dict(video="results/phase_5_7/videos/wm_accuracy.mp4", what="World-model prediction accuracy of C_all on held-out candidates: each panel re-executes one held-out recorded candidate exactly from its saved decision snapshot at 1.0x; the ghosts are C_all's PREDICTED SETTLED END POSES (not trajectories): blue = most likely landing face, green = pose head given the true landing face (privileged).",
               model=dict(path=MODEL, description="planning-consistent outcome model, face head (scripts/v55b/pc55b.py, decode PC.decode), ensemble of 3 MLPs trained on all 90 206 collected candidates (results/phase_5_5b/data/grid_pool.pt)", training_n=met.get("n"), composition=met.get("composition"), by_source=met.get("by_source")),
               heldout_set="pc55b held-out cache (results/phase_5_5b/data/pc_cache.pt Yv): Dev55 / ValPred55 decision groups (roots outside the training range 1000-1999); C_all never trained on them", candidates_with_snapshot=n_all,
               selection_rule=rule, categories=list(keep), categories_dropped=[c for c in CATS if c not in keep], shown=shown, skipped=skipped,
               aggregate_heldout=dict(source=f"{MODEL}/metrics.json ['natural'] (n = {nat['detect']['n']} non-lost held-out candidates, {nat['n_groups']} decision groups)",
                                      median_settled_rotation_error_deg={c: round(nat[c]["rot_med"], 1) for c in ("refine", "other", "face")}, p90_settled_rotation_error_deg={c: round(nat[c]["rot_p90"], 1) for c in ("refine", "other", "face")},
                                      median_settled_com_error_cm={c: round(nat[c]["pos_med"], 2) for c in ("refine", "other", "face")}, n_by_category={c: nat[c]["n"] for c in ("refine", "other", "face")},
                                      face_change_detection=dict(average_precision=round(nat["detect"]["ap"], 3), auroc=round(nat["detect"]["auroc"], 3), recall_argmax=round(nat["detect"]["recall"], 3), precision_argmax=round(nat["detect"]["precision"], 3), landing_face_right_given_change=round(nat["detect"]["face_right"], 3), n_face_changes=nat["detect"]["n_face"])),
               caveat="The 9 panels are a fixed-rule sample of replay-verified candidates, not a performance estimate; use the aggregate numbers for accuracy. The green prediction uses the true landing face and is a privileged diagnostic.",
               rendering="scripts/v57/wmvid57.py grid -> scripts/v55b/vid55b.py PredEpisode ghosts -> scripts/v5/vid5.py grid5 (video210b.render_slot): 3 frames per 0.1 s simulation tick at 30 fps (1.0x), early-ending panels hold their final frame until the longest panel ends, 0.4 s white separator at the end")
    (out / "caption_wm.json").write_text(json.dumps(cap, indent=1)); print("SPEC_DONE", {c: len(acc[c]) for c in CATS}, "skipped", len(skipped), flush=True)


def grid(a):
    from PIL import ImageDraw, ImageFont
    import vid55b as VB
    V = VB.V; V.v.SB = 330; FC = {}
    sys.path.insert(0, "scripts/v57"); import lowmem57; lowmem57.install(V.v)                     # low-memory, resumable grid stacking

    def font(sz):
        if sz not in FC:
            FC[sz] = ImageFont.truetype(V.v.FONT, sz)
        return FC[sz]

    class WMEpisode(VB.PredEpisode):
        def frame(self, k, fonts):
            can = V.Episode52.frame(self, k, fonts); k = min(k, self.n - 1); dc = ImageDraw.Draw(can); x0 = V.v.VW + 8; W = V.v.SB - 14; dc.rectangle([V.v.VW, 0, V.v.VW + V.v.SB, V.v.VH], fill=(18, 20, 24)); pi = self.r["pred_info"]; y = 6

            def put(s, col, sz=13, dx=0, step=16, cols=None):
                nonlocal y
                f = font(sz)
                while dc.textlength(s, font=f) > W - dx and sz > 10:
                    sz -= 1; f = font(sz)
                if dc.textlength(s, font=f) > W - dx:
                    print("TRUNCATION", s, flush=True)
                dc.text((x0 + dx, y), s, font=f, fill=col)
                for cx, txt, cc in (cols or []):
                    dc.text((x0 + cx - dc.textlength(txt, font=f), y), txt, font=f, fill=cc)
                y += step
            Rk = V.wxyz_to_R(self.L["cube_q"][k]); R0 = V.wxyz_to_R(self.L["cube_q"][0]); ck = np.asarray(self.L["cube_p"][k], float) + Rk.apply(self.com_b); c0 = np.asarray(self.L["cube_p"][0], float) + R0.apply(self.com_b)
            put("Learned prediction vs simulation", (120, 180, 255), 16, step=20); put("C_all face head · held-out candidate, never trained on", (170, 170, 170), 11, step=14)
            put("category: " + CAT_NAME[pi["cat"]], CAT_COL[pi["cat"]], 14, step=18); put("primitive: " + V.FAM.get(pi["family"], pi["family"]), (215, 215, 215))
            put("ghosts = PREDICTED SETTLED POSE (not a path)", (255, 225, 130), 12, step=15)
            dc.text((x0, y), "blue pred.", font=font(11), fill=(120, 160, 255)); dc.text((x0 + 100, y), "green pred.", font=font(11), fill=(90, 220, 120)); dc.text((x0 + 200, y), "now (simulated)", font=font(11), fill=(200, 200, 200)); y += 14
            can.paste(self.gim, (x0, y)); can.paste(self.gim2, (x0 + 100, y)); can.paste(self.TH.draw(Rk.as_matrix()), (x0 + 200, y)); y += 94
            CR, CC, CF = 192, 252, 314; hd = (150, 150, 150)
            put("settled change from start", hd, 11, step=15, cols=[(CR, "rot", hd), (CC, "COM", hd), (CF, "face", hd)])
            rows = [("blue: model's likely face", (120, 160, 255), pi["pred_rot_deg"], pi["pred_com_cm"], pi["pred_face"]), ("green: given true face*", (90, 220, 120), pi["true_rot_deg"], pi["true_com_cm"], pi["true_face"]), ("measured (simulated)", (255, 255, 255), pi["meas_rot_deg"], pi["meas_com_cm"], pi["true_face"])]
            for lab, col, rr, cc, ff in rows:
                put(lab, col, 12, step=16, cols=[(CR, f"{rr:.0f}°", col), (CC, f"{cc:.1f} cm", col), (CF, ff, col)])
            put(f"start face {pi['start_face']}   ·   *privileged (true face given)", (150, 150, 150), 11, step=15)
            put("error vs measured end", hd, 11, step=15, cols=[(CR, "rot", hd), (CC, "COM", hd)])
            put("blue (deployable)", (120, 160, 255), 12, cols=[(CR, f"{pi['err_own_deg']:.1f}°", (255, 225, 130)), (CC, f"{pi['err_own_cm']:.1f} cm", (255, 225, 130))])
            put("green (privileged)", (90, 220, 120), 12, cols=[(CR, f"{pi['err_true_face_deg']:.1f}°", (255, 225, 130)), (CC, f"{pi['err_true_face_cm']:.1f} cm", (255, 225, 130))])
            put(f"P(face change) {pi['p_change']:.2f}  ·  P(true face) {pi['p_true_face']:.2f}", (215, 215, 215), 12)
            if pi["pred_face"] == pi["true_face"]:
                put("blue = green here (model's face is the true face)", (150, 150, 150), 11, step=15)
            put(f"now: {V.geodesic_deg(Rk, R0):.0f}° · {100 * np.linalg.norm(ck[:2] - c0[:2]):.1f} cm from start · face {VB_face(Rk.as_matrix())}", (205, 205, 205), 12)
            y = max(y, V.v.VH - 50); xx = x0
            for txt, sq in (("simulated contact force (N):", None), ("", (255, 140, 30)), ("tool", None), ("", (40, 210, 90)), ("rail", None)):
                if sq:
                    dc.rectangle([xx + 2, y + 3, xx + 12, y + 13], fill=sq); xx += 16
                else:
                    dc.text((xx, y), txt, font=font(11), fill=(170, 170, 170)); xx += dc.textlength(txt + " ", font=font(11))
            y += 15
            put(self.label, (130, 130, 130), 11, step=14); put(f"sim {k / 10:.1f} s · tick {k} · playback 1.0×", (130, 130, 130), 11)
            return can

    def VB_face(Rm):
        v_ = -np.asarray(Rm)[2, :]; q = int(np.argmax(np.abs(v_))); return f"{'+' if v_[q] >= 0 else '-'}c{q}"

    spec = json.loads(Path(a.spec).read_text()); V.V5.Episode5 = WMEpisode; Path(a.out).parent.mkdir(parents=True, exist_ok=True); V.V5.grid5(spec, a.out, a.only, False); print("GRID_DONE", a.out, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["select", "grid"]); ap.add_argument("--out", required=True); ap.add_argument("--spec", default=None); ap.add_argument("--per-cat", type=int, default=3); ap.add_argument("--max-tries", type=int, default=12); ap.add_argument("--only", type=int, default=None); a = ap.parse_args()
    select(a) if a.mode == "select" else grid(a)
