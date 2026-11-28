"""Phase 5.2 world-model prediction video (CLAUDE_INSTRUCTIONS_52 §11.5): on held-out chunks of the SEALED evaluation collection (the set52_eval
manifest gate52 scores) the measured simulator future beside the member-mean prediction of EVERY data-trained ensemble (WM-U52, WM-G3R52,
WM-Cov51R52, WM-Ours52, WM-Ours52 matched-count), kinematic replay in the Phase 5.2 scene: the robot and tool at their RECORDED poses in every
panel (recorded commands), the object at the PREDICTED pose; the ensemble spread of the end rotation (uncertainty) and the rotation / position /
contact-activity errors per model in the sidebar. Selection rule (fixed, model-independent): per group (table pivot, fixture pivot, edge flip,
transport / push, yaw arc) the first --n chunks in sha256('wmvid52|ctx|scene|traj') order among chunks with a face change, then without, with
>= 20 post-navigation ticks. 1.0× (3 frames per tick at 30 fps), last frame held 0.8 s, 0.4 s white between segments. Manifest <out>.json.
  P39_CTX=p52 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src \\
    python scripts/v52/wmvid52.py --n 2 --models U52:results/phase_5_2/wm/models/U52 G3R52:... Cov51R52:... Ours52:... Ours52_matchedN:... --out results/phase_5_2/videos/wm_predictions.mp4"""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "scripts/v5")
import render52 as R52
import train52 as T52
from opportunistic_play.common import R_to_wxyz, wxyz_to_R
from opportunistic_play.models import so3
from opportunistic_play.phase312.ditwm312 import interp_tracks
from opportunistic_play.phase41.chunks41 import H41
from opportunistic_play.phase52 import chunks52 as C52, ens52 as E52

PW, PH, SB, FPS, REP = 400, 300, 360, 30, 3
LAB = {"U52": "WM-U52 (uniform play data)", "G3R52": "WM-G3R52 (graph continuation data)", "Cov51R52": "WM-Cov51R52 (coverage-only data)", "Ours52": "WM-Ours52 (staged rare-transition data)", "Ours52_matchedN": "WM-Ours52 matched count"}
GRP = dict(tpivot="table pivot", hpivot="fixture pivot", eflip5="edge flip", yawarc="yaw arc", slide="transport / push", poke="transport / push", seat="transport / push", to_edge="transport / push", recontact="transport / push", rand="transport / push")


def h16(s):
    return int(hashlib.sha256(s.encode()).hexdigest()[:8], 16)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--eval-root", default="results/phase_5_2/runs/eval"); ap.add_argument("--n", type=int, default=2); ap.add_argument("--models", nargs="+", required=True, help="name:dir"); ap.add_argument("--out", required=True); a = ap.parse_args()
    from mani_skill.utils.structs.pose import Pose
    D = C52.Data52([a.eval_root], verbose=False); D.feat.to("cpu"); e = D.e; man_f = Path("results/phase_5_2/manifests/set52_eval.json"); keys = [tuple(k) for k in json.loads(man_f.read_text())["episodes"]] if man_f.exists() else [(str(e["ctx"][i]), int(e["scene"][i]), int(e["traj"][i])) for i in range(D.n_ep)]
    idx_of = {(str(e["ctx"][i]), int(e["scene"][i]), int(e["traj"][i])): i for i in range(D.n_ep)}; ctx_dirs = {p.name: p for p in Path(a.eval_root).iterdir() if (p / "index.json").exists()}; recs = {}; cand = {}
    for k in keys:
        i = idx_of.get(k)
        if i is None:
            continue
        ctx, si, j = str(k[0]), int(k[1]), int(k[2])
        if (ctx, si) not in recs:
            recs[(ctx, si)] = {r["traj"]: r for r in json.loads((ctx_dirs[ctx] / f"rec_{si:05d}.json").read_text()) if r.get("traj") is not None}
        r = recs[(ctx, si)].get(j)
        if r is None or int(e["T"][i]) - 1 - int(e["t_acq"][i]) < 20:
            continue
        g = GRP.get(r["family"], "transport / push"); cand.setdefault(g, []).append((int(not bool(e["face"][i])), h16(f"wmvid52|{ctx}|{si}|{j}"), i, ctx, si, j, r))
    sel = []
    for g in ("table pivot", "fixture pivot", "edge flip", "transport / push", "yaw arc"):
        sel += sorted(cand.get(g, []), key=lambda x: (x[0], x[1]))[:a.n]
    models = [(nm, E52.load(p, "cpu", name="best.pt")) for nm, p in (m.split(":", 1) for m in a.models)]; n_m = len(models); cols = 3; rows = (1 + n_m + cols - 1) // cols
    sc = R52.Scene(size=(PW, PH)); u = sc.u; env = sc.env; com_b = sc.com_b; out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_suffix(".tmp.mp4"); f1, f2, f3 = R52.font(17), R52.font(13), R52.font(12); CW, CH = cols * PW + SB, rows * PH; man = []; nf = 0
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{CW}x{CH}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "21", "-pix_fmt", "yuv420p", "-preset", "medium", "-movflags", "+faststart", str(tmp)], stdin=subprocess.PIPE)
    try:
        for _, _, i, ctx, si, j, r in sel:
            Z = np.load(ctx_dirs[ctx] / f"sc_{si:05d}.npz"); k_ = lambda nm: Z[f"{j}/{nm}"]; T = int(e["T"][i]); t_acq = int(e["t_acq"][i]); t_end = min(t_acq + H41, T - 1); spec = D.fixed41([i]); tok = T52.batch(D, spec, "cpu", np.random.default_rng(0), 0.0); meta = tok["meta"]; tau = meta["tau"][0]
            preds = []
            for nm, m in models:
                with torch.no_grad():
                    S = m(tok)
                comA = []; RA = []
                for q in range(S.shape[0]):
                    c_, R_ = C52.decode_future(S[q], meta); comA.append(c_); RA.append(R_)
                cp, cR = interp_tracks(meta["com_d"], meta["R_d"], torch.stack(comA), torch.stack(RA), tau, H41); cp = cp[:, 0].numpy(); cR = cR[:, 0].numpy(); Pm = cp.mean(0); Rm = so3.mean_rotation(torch.as_tensor(cR), 0).numpy()
                spread = float(np.degrees(np.mean([(R.from_matrix(cR[q, -1]) * R.from_matrix(Rm[-1]).inv()).magnitude() for q in range(cR.shape[0])]))); act_pred = (S[..., -1, 24:75:17].mean(0)[0] > 0).numpy(); preds.append(dict(name=nm, P=Pm, R=Rm, spread=spread, act=act_pred))
            R0 = wxyz_to_R(k_("cube_q")[t_acq]); com0 = np.asarray(k_("cube_p")[t_acq], float) + R0.apply(com_b); hw = t_end - t_acq; Rt = wxyz_to_R(k_("cube_q")[t_end]); comt = np.asarray(k_("cube_p")[t_end], float) + Rt.apply(com_b)
            rot_true = float(np.degrees((Rt * R0.inv()).magnitude())); dis_true = 100 * float(np.linalg.norm(comt[:2] - com0[:2])); act_true = k_("tokens")[t_end][:, 0] > 0.5; an = D.route[i]; seg = dict(ctx=ctx, scene=si, traj=j, family=r["family"], route=str(an), face_change=bool(e["face"][i]), t_acq=t_acq, t_end=t_end, rot_true=rot_true, dis_true_cm=dis_true, models={})
            for p in preds:
                Rl = R.from_matrix(p["R"][hw - 1]); p["rot"] = float(np.degrees((Rl * R0.inv()).magnitude())); p["err"] = float(np.degrees((Rl * Rt.inv()).magnitude())); p["perr"] = 100 * float(np.linalg.norm(p["P"][hw - 1][:2] - comt[:2])); p["act_ok"] = int((p["act"] == act_true).sum()); seg["models"][p["name"]] = dict(rot=p["rot"], err=p["err"], pos_err_cm=p["perr"], spread=p["spread"], contact_pairs_correct=p["act_ok"])
            for t in range(t_end + 1):
                tiles = [sc.frame(k_("qpos")[t], k_("cube_p")[t], k_("cube_q")[t], k_("tool_p")[t], k_("tool_q")[t])]
                for p in preds:
                    if t <= t_acq:
                        tiles.append(tiles[0])
                    else:
                        h = min(t - t_acq - 1, H41 - 1); Rc = R.from_matrix(p["R"][h]); tiles.append(sc.frame(k_("qpos")[t], p["P"][h] - Rc.apply(com_b), R_to_wxyz(Rc), k_("tool_p")[t], k_("tool_q")[t]))
                can = Image.new("RGB", (CW, CH), (18, 20, 24)); d = ImageDraw.Draw(can); labs = ["SIMULATOR (recorded)"] + [f"PREDICTED · {LAB.get(p['name'], p['name'])}" for p in preds]
                for q, (tile, lab) in enumerate(zip(tiles, labs)):
                    x, y = (q % cols) * PW, (q // cols) * PH; can.paste(tile, (x, y)); d.rectangle([x + 4, y + 4, x + 6.6 * len(lab) + 14, y + 22], fill=(0, 0, 0)); d.text((x + 8, y + 5), lab, font=f3, fill=(255, 225, 130) if q == 0 else (255, 255, 255))
                    if q > 0 and t > t_acq:
                        sp = preds[q - 1]["spread"]; d.ellipse([x + PW - 46, y + 8, x + PW - 46 + 2 * min(18, 2 + sp), y + 8 + 2 * min(18, 2 + sp)], outline=(255, 140, 30), width=2); d.text((x + PW - 92, y + 26), f"spread {sp:.0f}°", font=f3, fill=(255, 140, 30))
                x0 = cols * PW + 10; y = 10
                rows_ = [("World models vs simulator", f1, (230, 230, 230)), ("every ensemble: same inputs, same chunk", f2, (200, 200, 200)), ("sealed evaluation collection (Ours52 seed 9)", f3, (170, 170, 170)), ("", f2, None), (f"primitive: {r['family']} · route {an or '–'}", f2, (255, 225, 130)), (f"face change: {'yes' if e['face'][i] else 'no'}", f2, (255, 225, 130)), (f"window: 40 ticks from pre-contact tick {t_acq}", f3, (205, 205, 205)), ("", f2, None), ("window end: rotation from start · COM move", f2, (150, 200, 255)), (f"  simulator   {rot_true:5.0f}° · {dis_true:4.1f} cm", f2, (150, 200, 255))]
                rows_ += [(f"  {p['name'][:14]:14s} {p['rot']:4.0f}° err {p['err']:3.0f}° {p['perr']:4.1f} cm sp {p['spread']:.0f}° c{p['act_ok']}/3", f3, (150, 200, 255)) for p in preds]
                rows_ += [("", f2, None), ("err = SO(3) geodesic to the simulator end pose;", f3, (130, 130, 130)), ("sp = member spread (uncertainty); c = contact pairs", f3, (130, 130, 130)), ("(tool / table / step) predicted correctly at the end", f3, (130, 130, 130)), ("robot and tool: recorded poses in every panel", f3, (130, 130, 130)), ("object: predicted pose from the pre-contact tick", f3, (130, 130, 130)), (f"tick {t} / {t_end} · 1.0× (sim time)", f3, (130, 130, 130))]
                for s_, ft, col in rows_:
                    if s_:
                        d.text((x0, y), s_, font=ft, fill=col)
                    y += 23 if ft is f1 else (18 if ft is f2 else 15)
                b = np.asarray(can, np.uint8).tobytes()
                for _ in range(REP * (8 if t == t_end else 1)):
                    proc.stdin.write(b); nf += 1
            wb = np.full((CH, CW, 3), 255, np.uint8).tobytes()
            for _ in range(int(0.4 * FPS)):
                proc.stdin.write(wb); nf += 1
            man.append(seg); print(json.dumps(seg), flush=True)
    finally:
        sc.close()
    proc.stdin.close(); proc.wait(); tmp.replace(out); out.with_suffix(".json").write_text(json.dumps(dict(segments=man, rule="per group (table pivot, fixture pivot, edge flip, transport / push, yaw arc) the first n sealed-evaluation chunks in sha256 order, face-change chunks first, >= 20 post-navigation ticks", models=a.models, frames=nf, seconds=nf / FPS), indent=1)); print("done", nf / FPS, "s", flush=True)


if __name__ == "__main__":
    main()
