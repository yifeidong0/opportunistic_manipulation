"""Phase 5.8 video: per-tick world-model (L1) rollouts against the simulator on HELD-OUT Gate A candidates (EXECUTION_58 deliverable
"predicted-vs-simulated per tick"; CLAUDE.md: WM prediction shown against the simulator as in Phase 2.9 / 5.4, kinematic replay).

Data: results/phase_5_8/data/ga58.pt validation split (root % 8 == 7; never trained on), wood block + Phillips screwdriver g0, 10 mm rail.
Selection rule (fixed, model-independent): non-lost validation episodes, categorised by the SIMULATED outcome -- face change (support face
changes), refinement (COM moves < 2 cm and rotation < 10 deg), other motion; per category ordered by sha256('wmvid58|task|root|d|j'); the first
--n per category whose recorded branch trajectory is found and reproduces the ga58 end state (< 1 deg, < 0.5 cm) are used.
One row (slot) per episode, three synchronized panels, kinematic replay (robot and held tool at their RECORDED poses in every panel):
  Simulator (recorded rollout) | L1-MLP prediction (3-member mean pose) | L1-DiT prediction (mean of 2 samples, 2 DDIM steps per tick)
Predictions use the closed-loop settings (scripts/v58/pred58.L1Core): planning-time start state, training-split first-tick mode prior,
cumulative end rule, clamp; the action input is the planning-time nominal command. Before the contact window (navigation ticks) every panel
shows the recorded pose; after a model's predicted end its pose is held and labelled. Sidebar: per-tick rotation / COM error of the
prediction against the simulator at the same tick, predicted vs simulated tool-contact mode, predicted loss probability. 1.0x (10 ticks/s,
3 frames per tick at 30 fps), synchronized freeze, white separators (scripts/v5/vid5.py grid5 + scripts/v57/lowmem57.py).
  select: P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=4 PYTHONPATH=src \\
          python scripts/v58/wmvid58.py select --out results/phase_5_8/videos/wm --n 3
  render: ... python scripts/v58/wmvid58.py grid --spec results/phase_5_8/videos/wm/spec_wm.json --out results/phase_5_8/videos/wm_per_tick.mp4"""
import argparse, glob, hashlib, json, os, sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]; os.chdir(ROOT)
for p in ("src", "scripts/v55", "scripts/v55b", "scripts/v57", "scripts/v58"):
    sys.path.insert(0, p)

MD = Path("results/phase_5_8/models"); MODE_NAMES = ("none", "impact", "sticking", "sliding", "pivoting", "rolling", "release", "unknown")
CAT_NAME = {"face": "face change", "refine": "refinement (< 2 cm, < 10°)", "other": "other motion"}
PANELS = {"SIM": "Simulator — recorded rollout (ground truth)", "L1_MLP": "World model — per-tick MLP ensemble (L1-MLP), member mean",
          "L1_DIT": "World model — per-tick diffusion transformer (L1-DiT), 2 samples x 2 steps"}
TOL = dict(deg=1.0, cm=0.5)


def atomic_json(p, obj):
    p = Path(p); t = p.with_suffix(".tmp"); t.write_text(json.dumps(obj, indent=1, default=float)); os.replace(t, p)


def geod(Ra, Rb):
    return float(np.degrees(np.arccos(np.clip((np.trace(np.asarray(Ra) @ np.asarray(Rb).T) - 1) / 2, -1, 1))))


def branch_dirs():
    return sorted(glob.glob("results/phase_5_5/data/branches/T0_*_b1") + glob.glob("results/phase_5_5/data/branches/T1rec_*") + glob.glob("results/phase_5_5/data/branches/Bagg1_*"))


def find_traj(tag, task, root, d, j, dirs):
    """The recorded branch trajectory of candidate j at decision d (scripts/v54/branch54.py store), as data58 joins it."""
    for bd in dirs:
        ixp = Path(bd) / "index.json"
        if not ixp.exists():
            continue
        ix = json.loads(ixp.read_text()); man = ix["manifest"]
        if man["tag"] != tag or man["task"] != task:
            continue
        ks = [k for k, s in enumerate(ix["scenes"]) if int(s["root"]) == int(root)]
        for k in ks:
            rf = Path(bd) / f"rec_{k:05d}.json"
            if not rf.exists():
                continue
            for e in json.loads(rf.read_text()):
                if e["branch"].get("perturb_of") or int(str(e["root"]).lstrip("r")) != int(root) or int(e["decision"]) != int(d) or int(e["transition_id"].split("b")[-1]) != int(j):
                    continue
                z = np.load(rf.with_name(rf.name.replace("rec_", "sc_").replace(".json", ".npz")))
                return {n: z[f"{e['traj']}/{n}"] for n in ("qpos", "cube_p", "cube_q", "tool_p", "tool_q", "tokens", "agg_J", "phase", "modes")}, dict(dir=bd, rec=rf.name, traj=e["traj"])
    return None, None


def select(a):
    import torch
    import dit57 as D7
    import l158 as L
    import pc55b as PC
    import pred58 as PR
    from scipy.spatial.transform import Rotation as R
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); torch.set_num_threads(int(os.environ.get("OMP_NUM_THREADS", "4")))
    D = torch.load("results/phase_5_8/data/ga58.pt", weights_only=False); P = torch.load("results/phase_5_5b/data/grid_pool.pt", weights_only=False); G = P["G"]; Y = P["Y"]
    va = np.where((D["split"] == "val") & (D["lost"] == 0))[0]; cats = {c: [] for c in CAT_NAME}
    for e in va:
        y = Y[int(D["pool"][e])]; ang = geod(y["Re"], y["R0"]); dc = 100 * float(np.linalg.norm(np.asarray(y["ce"]) - np.asarray(y["com0"])))
        c = "face" if PC.face_of(y["Re"]) != PC.face_of(y["R0"]) else ("refine" if dc < 2 and ang < 10 else "other")
        cats[c].append((hashlib.sha256(f"wmvid58|{D['task'][e]}|{D['root'][e]}|{D['d'][e]}|{D['j'][e]}".encode()).hexdigest(), int(e)))
    dirs = branch_dirs(); chosen = []; skipped = []
    for c in CAT_NAME:
        got = 0
        for _, e in sorted(cats[c]):
            if got >= a.n:
                break
            y = Y[int(D["pool"][e])]; g = G.groups[y["g"]]; tr, src = find_traj(g["tag"], str(D["task"][e]), int(D["root"][e]), int(D["d"][e]), int(D["j"][e]), dirs)
            if tr is None:
                skipped.append(dict(e=e, why="no branch trajectory")); continue
            com_b = np.asarray(json.loads((Path(g["file"]).parent / "manifest.json").read_text())["com_b"], float)
            Rl = R.from_quat(np.asarray(tr["cube_q"][-1])[[1, 2, 3, 0]]).as_matrix(); cl = np.asarray(tr["cube_p"][-1]) + Rl @ com_b
            er, ep = geod(Rl, y["Re"]), 100 * float(np.linalg.norm(cl - np.asarray(y["ce"])))
            if er > TOL["deg"] or ep > TOL["cm"]:
                skipped.append(dict(e=e, why=f"end mismatch {er:.2f} deg {ep:.2f} cm")); continue
            chosen.append(dict(e=e, cat=c, tr=tr, src=src, g=g, y=y, com_b=com_b)); got += 1
    print(f"selected {len(chosen)}; skipped {len(skipped)}", flush=True)
    E = np.array([ch["e"] for ch in chosen]); C = torch.as_tensor(D["C"][E]); m0 = np.asarray(json.loads(PR.M0_PRIOR.read_text())["prior"]); s0, m0b = L.plan_state(C, m0)
    A = torch.as_tensor(D["A_nom"][E]); nom = torch.as_tensor(D["nominal"][E]); preds = {}
    for name, tag, smp, stp in (("L1_MLP", "GA_L1_MLP", 1, 2), ("L1_DIT", "GA_L1_DIT", 2, 2)):
        model, _ = L.load(MD / tag, "cpu")
        with torch.no_grad():
            o = L.rollout(model, s0, m0b, A, nom, C, samples=smp, steps=stp, seed=0, end_rule="cum", clamp=True, record=True)
        Sq = o["S_seq"].numpy(); Mq = o["M_seq"].numpy(); PLq = o["PL_seq"].numpy(); nt = o["n_ticks"].numpy()           # (M, B, T, 30), (M, B, T, 3, 8), (M, B, T), (M, B)
        Mm, B_, T = Sq.shape[:3]; com, Rw = PR.world_pose(Sq.reshape(Mm, B_ * T, 30), np.repeat(D["RF"][E], T, 0), np.repeat(D["com0"][E], T, 0))
        com = com.reshape(Mm, B_, T, 3); Rw = Rw.reshape(Mm, B_, T, 3, 3)
        preds[name] = dict(com=com.mean(0), R=np.asarray(D7.proj_so3(torch.as_tensor(Rw.mean(0)))), n=nt.max(0), n_members=nt, mode_tool=Mq[:, :, :, 0, :].mean(0), plost=PLq.mean(0))
    spec = dict(episode="wm58", cap=a.cap, cols=3, slots=[], slot_ticks=[]); man = []
    for b, ch in enumerate(chosen):
        tr = ch["tr"]; y = ch["y"]; g = ch["g"]; e = ch["e"]; n_rec = len(tr["phase"]); t0 = int(D["t0"][e]); rec = json.loads(Path(g["file"]).read_text())
        Rrec = R.from_quat(np.asarray(tr["cube_q"])[:, [1, 2, 3, 0]]).as_matrix(); crec = np.asarray(tr["cube_p"]) + Rrec @ ch["com_b"]; true_mode = np.asarray(tr["modes"])[:, 0].astype(int)
        slot = []; n_all = max([n_rec] + [t0 + 1 + int(preds[k]["n"][b]) for k in preds])
        for name in ("SIM",) + tuple(preds):
            idx = np.minimum(np.arange(n_all), n_rec - 1); L_ = {k: np.asarray(tr[k])[idx] for k in ("qpos", "tool_p", "tool_q", "tokens", "agg_J")}; L_["phase"] = np.asarray(tr["phase"])[idx].astype(str)
            cp, cq = np.asarray(tr["cube_p"])[idx].copy(), np.asarray(tr["cube_q"])[idx].copy(); er = np.zeros(n_all); ec = np.zeros(n_all); pm = np.full(n_all, -1); pl = np.zeros(n_all); stt = np.array(["recorded"] * n_all, dtype=object)
            if name == "SIM":
                stt[n_rec:] = "simulation ended (held)"
            else:
                pr = preds[name]; npred = int(pr["n"][b])
                for k in range(t0, n_all):
                    t = min(k - t0 - 1, npred - 1); kr = min(k, n_rec - 1)
                    if k == t0:
                        Rk, ck = Rrec[t0], crec[t0]; stt[k] = "prediction starts"; pm[k] = -1
                    else:
                        Rk, ck = pr["R"][b, t], pr["com"][b, t]; stt[k] = "predicting" if k - t0 - 1 < npred else "predicted end (held)"; pm[k] = int(np.argmax(pr["mode_tool"][b, t])); pl[k] = float(pr["plost"][b, t])
                    po = ck - Rk @ ch["com_b"]; q = R.from_matrix(Rk).as_quat(); cp[k] = po; cq[k] = [q[3], q[0], q[1], q[2]]
                    er[k] = geod(Rk, Rrec[kr]); ec[k] = 100 * float(np.linalg.norm(ck - crec[kr]))
            sm = np.full(n_all, -1); sm[:n_rec] = true_mode
            L_.update(cube_p=cp, cube_q=cq, err_rot=er, err_com=ec, pred_mode=pm, sim_mode=sm, plost=pl, status=stt.astype(str), family=np.array([str(D["family"][e])] * n_all), decision=np.full(n_all, int(D["d"][e])))
            fn = f"wm_{b:02d}_{name}"; np.savez_compressed(out / f"{fn}_log.npz", **L_)
            q0 = cq[0]; r = dict(task=rec["task"], tag=name, root=int(D["root"][e]), arm=name, scene=rec["scene"], log=f"{fn}_log.npz", decisions=[], n_decisions=1, success=False, lost=False, status_text="per-tick prediction",
                                 start=dict(q=list(map(float, q0)), com=crec[0].tolist(), face=PC.face_of(Rrec[0])), goal=dict(kind="yaw", scored_pos=False, q_wxyz=list(map(float, np.asarray(tr["cube_q"][-1]))), xy=crec[-1][:2].tolist()),
                                 wm=dict(cat=ch["cat"], family=str(D["family"][e]), d=int(D["d"][e]), j=int(D["j"][e]), t0=t0, n_rec=n_rec, n_pred=(None if name == "SIM" else int(preds[name]["n"][b])),
                                         end_err_deg=float(er[-1]), end_err_cm=float(ec[-1]), start_face=PC.face_of(Rrec[0]), end_face=PC.face_of(Rrec[-1]), pred_end_face=(None if name == "SIM" else PC.face_of(R.from_quat(np.asarray(cq[-1])[[1, 2, 3, 0]]).as_matrix()))))
            atomic_json(out / f"{fn}.json", r); slot.append(dict(rec=str(out / f"{fn}.json"), style="slimforce" if name == "SIM" else "clean", label=f"held-out root {int(D['root'][e])} d{int(D['d'][e])} c{int(D['j'][e])}"))
            if name != "SIM":
                man.append(dict(slot=b, panel=name, cat=ch["cat"], root=int(D["root"][e]), task=rec["task"], d=int(D["d"][e]), j=int(D["j"][e]), family=str(D["family"][e]), n_rec=n_rec, t0=t0, n_pred=int(preds[name]["n"][b]),
                                end_err_deg=float(er[-1]), end_err_cm=float(ec[-1]), start_face=r["wm"]["start_face"], end_face=r["wm"]["end_face"], pred_end_face=r["wm"]["pred_end_face"], src=ch["src"]))
        spec["slots"].append(slot); spec["slot_ticks"].append(int(min(n_all, a.cap + 1)))
    atomic_json(out / "spec_wm.json", spec); atomic_json(out / "selection.json", dict(rule=__doc__.split("Selection rule")[1].split("One row")[0].strip(), panels=man, skipped=skipped, n_per_cat=a.n))
    for m in man:
        print(json.dumps({k: m[k] for k in ("slot", "panel", "cat", "root", "family", "n_rec", "t0", "n_pred", "end_err_deg", "end_err_cm", "end_face", "pred_end_face")}, default=float), flush=True)


def install_episode():
    import mpcvid55 as V
    from PIL import ImageDraw

    class WMEpisode58(V.Episode52):
        def frame(self, k, fonts):
            can = super().frame(k, fonts); k = min(k, self.n - 1); f1, f2 = fonts; dc = ImageDraw.Draw(can); x0 = V.v.VW + 8; W = V.v.SB - 12; L = self.L; w = self.r["wm"]; name = self.r["tag"]
            dc.rectangle([V.v.VW, 0, V.v.VW + V.v.SB, V.v.VH], fill=(18, 20, 24)); y = 6; head, _, rest = PANELS[name].partition(" — ")
            col = (120, 220, 140) if name == "SIM" else ((120, 170, 255) if name == "L1_MLP" else (240, 160, 90))
            y = V.V36.wrap(dc, head, x0, y, f1, col, W, step=22); y = V.V36.wrap(dc, rest, x0, y, f2, (205, 205, 205), W)
            y += 2; can.paste(self.TH.draw(V.wxyz_to_R(L["cube_q"][k]).as_matrix()), (x0, y)); dc.text((x0 + 98, y + 4), "this panel", font=f2, fill=(170, 170, 170)); dc.text((x0 + 98, y + 20), "now", font=f2, fill=(170, 170, 170)); y += 98
            lines = [(f"held-out candidate · {CAT_NAME[w['cat']]}", (255, 225, 130)), (f"primitive: {w['family']}", (205, 205, 205)), (f"start face {w['start_face']} → sim. end {w['end_face']}", (205, 205, 205))]
            st = str(L["status"][k]); sm = int(L["sim_mode"][k])
            if name == "SIM":
                lines += [(f"tool contact (sim.): {MODE_NAMES[sm] if sm >= 0 else '-'}", (220, 220, 220)), (st, (170, 170, 170)), ("sim. force ■ tool ■ rail", (170, 170, 170))]
            else:
                pm = int(L["pred_mode"][k]); pre = k < w["t0"]
                lines += [("before contact window: recorded pose" if pre else st, (255, 225, 130) if "end" in st else (220, 220, 220))]
                if not pre:
                    lines += [(f"error vs sim.: {L['err_rot'][k]:.0f}° · {L['err_com'][k]:.1f} cm", (255, 255, 255)), (f"tool contact pred. {MODE_NAMES[pm] if pm >= 0 else '-'} · sim. {MODE_NAMES[sm] if sm >= 0 else '-'}", (220, 220, 220)),
                              (f"P(lost) {L['plost'][k]:.2f} · predicted end tick {w['t0'] + w['n_pred']}", (200, 200, 200))]
                if k >= self.n - 1:
                    lines += [(f"end: pred. face {w['pred_end_face']} · error {w['end_err_deg']:.0f}°, {w['end_err_cm']:.1f} cm", (255, 225, 130))]
            lines += [(self.label[:44], (130, 130, 130)), (f"tick {k} · {k / 10:.1f} s · 1.0× · contact window from tick {w['t0']}", (130, 130, 130))]
            for s, c in lines:
                if s.startswith("sim. force"):
                    w1 = dc.textlength("sim. force ", font=f2); w2 = dc.textlength("sim. force    tool ", font=f2); dc.rectangle([x0 + w1, y + 4, x0 + w1 + 10, y + 14], fill=(255, 140, 30)); dc.rectangle([x0 + w2, y + 4, x0 + w2 + 10, y + 14], fill=(40, 210, 90)); s = s.replace("■", "  ")
                y = V.V36.wrap(dc, s, x0, y, f2, c, W, step=17)
            return can

    V.V5.Episode5 = WMEpisode58; return V


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["select", "grid", "concat"]); ap.add_argument("--out", required=True); ap.add_argument("--spec", default=None)
    ap.add_argument("--n", type=int, default=3); ap.add_argument("--cap", type=int, default=400); ap.add_argument("--only", type=int, default=None); a = ap.parse_args()
    if a.mode == "select":
        select(a)
    else:
        V = install_episode(); import lowmem57; lowmem57.install(V.v); Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        V.V5.grid5(json.loads(Path(a.spec).read_text()), a.out, a.only, a.mode == "concat")
