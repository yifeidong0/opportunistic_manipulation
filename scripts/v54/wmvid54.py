"""Phase 5.4 world-model prediction video (CLAUDE_INSTRUCTIONS_54 §16.3). On chunks of the SEALED rail evaluation set (never trained on), for
identical states and recorded actions: the simulator (recorded rollout) beside each model's prediction (Phase 5.4 ensembles: Base54, the A1 DAgger
model, Full54, ...), kinematic replay on the rail layout — robot and tool at their recorded poses in every panel, the object at the predicted
member-mean pose over the 40-tick window (1.0×, 3 frames per tick at 30 fps); then a labelled CUT to the recorded settled end (held frame, no accelerated footage) where each model shows its settled-end prediction (terminal head; window models hold their 40-tick prediction, labelled as such).
Sidebar per model: rotation / position error at the window end and at the settled end, ensemble spread (uncertainty), predicted loss
probability, predicted vs true support face; physical mode and route of the chunk. Selection rule (fixed, model-independent): per physical
outcome mode (no motion / translation / yaw / face change / lost) the first --n chunks in sha256('wmvid54|ctx|scene|traj') order with ≥ 20
post-navigation ticks; manifest <out>.json.
  P39_CTX=p54 ... PYTHONPATH=src python scripts/v54/wmvid54.py --n 10 --models Base54:results/phase_5_4/wm/models/Base54 ... --out results/phase_5_4/videos/wm_predictions.mp4"""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v54"); sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "scripts/v5")
import scene54  # noqa: F401  (rail layout before render52 / play52)
import render52 as R52
import train54 as T54
from opportunistic_play.common import R_to_wxyz, wxyz_to_R
from opportunistic_play.models import so3
from opportunistic_play.phase312.ditwm312 import interp_tracks
from opportunistic_play.phase41.chunks41 import H41
from opportunistic_play.phase5 import chunks5 as C5
from opportunistic_play.phase54 import model54 as W

PW, PH, SB, FPS, REP = 640, 480, 430, 30, 3
FACE_TXT = ["+b0", "−b0", "+b1", "−b1", "+b2", "−b2"]


def h16(s):
    return int(hashlib.sha256(s.encode()).hexdigest()[:16], 16)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--eval-root", default="results/phase_5_4/runs/eval"); ap.add_argument("--n", type=int, default=10); ap.add_argument("--models", nargs="+", required=True, help="label:dir"); ap.add_argument("--out", required=True); ap.add_argument("--modes", default="face,yaw,translate,none,lost"); a = ap.parse_args()
    D = W.Data54([a.eval_root]); e = D.e; keys = [tuple(k) for k in json.loads(Path("results/phase_5_4/manifests/set52_eval.json").read_text())["episodes"]]
    idx_of = {(str(e["ctx"][i]), int(e["scene"][i]), int(e["traj"][i])): i for i in range(D.n_ep)}; ctx_dirs = {p.name: p for p in Path(a.eval_root).iterdir() if (p / "index.json").exists()}; recs = {}; cand = {}
    for k in keys:
        i = idx_of.get(k)
        if i is None or int(e["T"][i]) - 1 - int(e["t_acq"][i]) < 20:
            continue
        ctx, si, j = str(k[0]), int(k[1]), int(k[2])
        if (ctx, si) not in recs:
            recs[(ctx, si)] = {r["traj"]: r for r in json.loads((ctx_dirs[ctx] / f"rec_{si:05d}.json").read_text()) if r.get("traj") is not None}
        r = recs[(ctx, si)].get(j)
        if r is not None:
            cand.setdefault(W.MODES[int(D.mode[i])], []).append((h16(f"wmvid54|{ctx}|{si}|{j}"), i, ctx, si, j, r))
    sel = []
    for md in a.modes.split(","):
        sel += [(md,) + x for x in sorted(cand.get(md, []))[:a.n]]
    models = [(nm, W.load(p, "cpu", "best.pt")) for nm, p in (m.split(":", 1) for m in a.models)]; n_m = len(models); cols = 2 if n_m <= 3 else 3; rows = (1 + n_m + cols - 1) // cols
    sc = R52.Scene(size=(PW, PH)); com_b = sc.com_b; out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_suffix(".tmp.mp4"); f1, f2, f3 = R52.font(17), R52.font(13), R52.font(12); CW, CH = cols * PW + SB, rows * PH; man = []; nf = 0
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{CW}x{CH}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-preset", "medium", "-movflags", "+faststart", str(tmp)], stdin=subprocess.PIPE)
    try:
        for md, _, i, ctx, si, j, r in sel:
            Z = np.load(ctx_dirs[ctx] / f"sc_{si:05d}.npz"); k_ = lambda nm: Z[f"{j}/{nm}"]; T = int(e["T"][i]); t_acq = int(e["t_acq"][i]); t_end = min(t_acq + H41, T - 1); spec = D.fixed41([i]); tok = T54.batch(D, spec, "cpu", np.random.default_rng(0), 0.0); meta = tok["meta"]; tau = meta["tau"][0]
            R0 = wxyz_to_R(k_("cube_q")[t_acq]); com0 = np.asarray(k_("cube_p")[t_acq], float) + R0.apply(com_b); Rt = wxyz_to_R(k_("cube_q")[t_end]); comt = np.asarray(k_("cube_p")[t_end], float) + Rt.apply(com_b); Rs = wxyz_to_R(k_("cube_q")[T - 1]); coms = np.asarray(k_("cube_p")[T - 1], float) + Rs.apply(com_b)
            face_true = FACE_TXT[int(D.face_end[i])]; lost_true = bool(e["lost"][i]); preds = []
            for nm, m in models:
                with torch.no_grad():
                    P = m(tok)
                S = P["fut"].float(); comA = []; RA = []
                for q in range(S.shape[0]):
                    c_, R_ = C5.decode_future(S[q], meta); comA.append(c_); RA.append(R_)
                cp, cR = interp_tracks(meta["com_d"], meta["R_d"], torch.stack(comA), torch.stack(RA), tau, H41); cp = cp[:, 0].numpy(); cR = cR[:, 0].numpy(); Pm = cp.mean(0); Rm = so3.mean_rotation(torch.as_tensor(cR), 0).numpy()
                spread = float(np.degrees(np.mean([(R.from_matrix(cR[q, -1]) * R.from_matrix(Rm[-1]).inv()).magnitude() for q in range(cR.shape[0])])))
                if m.cfg["head"] != "tick":
                    with torch.no_grad():
                        pr = T54.term_predict(m, tok)
                    Rset = pr["R"][0].numpy(); cset = pr["com"][0].numpy(); pl = float(pr["p_lost"][0]); fpred = FACE_TXT[int(pr["face"][0].argmax())]; term = True
                else:
                    Rset = Rm[-1]; cset = Pm[-1]; pl = float((S[:, 0, -1, 79] > 0).float().mean()); fpred = FACE_TXT[int(W.face_id(-Rm[-1][2, :]))]; term = False
                hw = t_end - t_acq; Rl = R.from_matrix(Rm[hw - 1]); ew = float(np.degrees((Rl * Rt.inv()).magnitude())); pw = 100 * float(np.linalg.norm(Pm[hw - 1][:2] - comt[:2])); es = float(np.degrees((R.from_matrix(Rset) * Rs.inv()).magnitude())); ps = 100 * float(np.linalg.norm(cset[:2] - coms[:2]))
                preds.append(dict(name=nm, P=Pm, R=Rm, Rset=Rset, cset=cset, spread=spread, p_lost=pl, face=fpred, term=term, err_win=ew, pos_win=pw, err_set=es, pos_set=ps))
            seg = dict(mode=md, ctx=ctx, scene=si, traj=j, family=r["family"], route=str(D.route[i]), t_acq=t_acq, t_end=t_end, T=T, face_true=face_true, lost_true=lost_true, models={p["name"]: {k: p[k] for k in ("err_win", "pos_win", "err_set", "pos_set", "spread", "p_lost", "face", "term")} for p in preds})
            ticks = list(range(t_end + 1)) + ([T - 1] if T - 1 > t_end else [])                       # 1.0× window, then a labelled cut to the settled end (no accelerated footage)
            for t in ticks:
                settled = t > t_end; tiles = [sc.frame(k_("qpos")[t], k_("cube_p")[t], k_("cube_q")[t], k_("tool_p")[t], k_("tool_q")[t])]
                for p in preds:
                    if t <= t_acq:
                        tiles.append(tiles[0])
                    elif not settled:
                        h = min(t - t_acq - 1, H41 - 1); Rc = R.from_matrix(p["R"][h]); tiles.append(sc.frame(k_("qpos")[t], p["P"][h] - Rc.apply(com_b), R_to_wxyz(Rc), k_("tool_p")[t], k_("tool_q")[t]))
                    else:
                        Rc = R.from_matrix(p["Rset"]); tiles.append(sc.frame(k_("qpos")[t], p["cset"] - Rc.apply(com_b), R_to_wxyz(Rc), k_("tool_p")[t], k_("tool_q")[t]))
                can = Image.new("RGB", (CW, CH), (18, 20, 24)); d = ImageDraw.Draw(can); labs = ["SIMULATOR (recorded)"] + [f"PREDICTED · {p['name']}" + (" · settled-end head" if (settled and p["term"]) else (" · window prediction held" if settled else "")) for p in preds]
                for q, (tile, lab) in enumerate(zip(tiles, labs)):
                    x, y = (q % cols) * PW, (q // cols) * PH; can.paste(tile, (x, y)); d.rectangle([x + 4, y + 4, x + 6.6 * len(lab) + 14, y + 22], fill=(0, 0, 0)); d.text((x + 8, y + 5), lab, font=f3, fill=(255, 225, 130) if q == 0 else (255, 255, 255))
                x0 = cols * PW + 10; yy = 10
                rows_ = [("World models vs simulator (rail)", f1, (230, 230, 230)), ("sealed evaluation chunks · same inputs", f2, (200, 200, 200)), ("", f2, None), (f"physical mode: {md} · {r['family']} · route {D.route[i] or '–'}", f2, (255, 225, 130)), (f"true settled face {face_true} · {'OBJECT LOST' if lost_true else 'on table'}", f2, (255, 225, 130)),
                         (("SETTLED END (after the 40-tick window)" if settled else f"40-tick window from pre-contact tick {t_acq}"), f2, (150, 200, 255)), ("", f2, None), ("model: window err / settled err (deg) · pos (cm)", f3, (205, 205, 205))]
                rows_ += [(f"  {p['name'][:12]:12s} {p['err_win']:4.0f}° / {p['err_set']:4.0f}° · {p['pos_set']:4.1f} cm", f3, (150, 200, 255)) for p in preds]
                rows_ += [("", f2, None), ("uncertainty · p(loss) · predicted settled face", f3, (205, 205, 205))] + [(f"  {p['name'][:12]:12s} sp {p['spread']:3.0f}° · {p['p_lost']:.2f} · {p['face']}{'' if p['term'] else ' (window)'}", f3, (150, 200, 255)) for p in preds]
                rows_ += [("", f2, None), ("err = SO(3) geodesic to the simulator pose", f3, (130, 130, 130)), ("robot and tool: recorded poses in every panel", f3, (130, 130, 130)), (f"tick {t} / {T - 1} · 1.0× (sim time); settled end = labelled cut", f3, (130, 130, 130))]
                for s_, ft, col in rows_:
                    if s_:
                        d.text((x0, yy), s_, font=ft, fill=col)
                    yy += 23 if ft is f1 else (18 if ft is f2 else 15)
                if settled:
                    d.rectangle([0, 0, cols * PW, 26], fill=(60, 60, 60)); d.text((10, 5), f"CUT → settled end of the primitive (+{(T - 1 - t_end) * 0.1:.1f} s simulated time; held frame)", font=f2, fill=(255, 255, 255))
                b = np.asarray(can, np.uint8).tobytes()
                for _ in range(REP * (15 if settled else (8 if t == ticks[-1] else 1))):
                    proc.stdin.write(b); nf += 1
            wb = np.full((CH, CW, 3), 255, np.uint8).tobytes()
            for _ in range(int(0.4 * FPS)):
                proc.stdin.write(wb); nf += 1
            man.append(seg); print(json.dumps(seg), flush=True)
    finally:
        sc.close()
    proc.stdin.close(); proc.wait(); tmp.replace(out); out.with_suffix(".json").write_text(json.dumps(dict(segments=man, rule="per physical mode the first n sealed-evaluation chunks in sha256('wmvid54|ctx|scene|traj') order with >= 20 post-navigation ticks", models=a.models, frames=nf, seconds=nf / FPS), indent=1)); print("done", nf / FPS, "s", flush=True)


if __name__ == "__main__":
    main()
