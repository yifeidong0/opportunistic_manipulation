"""Phase 5.5 Route B offline evaluation (PLAN_55 §10.2) on held-out recorded candidate groups (mpc55 / mpc55x --record decision files; default
the Dev55 teacher panels, never used for training). For every admissible simulated candidate: settled-end rotation (deg) and centre-of-mass
position (cm) error of the model's prediction (ensemble mean; mixture: probability-weighted centre of mass, most probable mode's rotation),
split by the TRUE outcome category: refinement (true settled motion < 2 cm and < 10 deg), face change (true support face differs from the
decision face), other motion. Flip precision / recall (predicted vs true support-face change), physical-loss Brier score, and same-root ranking
under the trial's true goal (settled goal cost without the preparation term): regret, top-1 recall within 5 cost units, Spearman rho.
Baseline 'no-motion': predicts the decision state for every candidate.
  python scripts/v55/wmoff55.py --models Full54=results/phase_5_4/wm/models/F_hybrid_term_A1 Bnew_all=results/phase_5_5/wm/models/Bnew_all --out results/phase_5_5/analysis/wmoff_dev55"""
import argparse, json, os, sys
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R
from scipy.stats import spearmanr

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55")
import rank55 as RK
from opportunistic_play.phase54 import model54 as W
from opportunistic_play.models import so3


def geod(Ra, Rb):
    return np.degrees((R.from_matrix(Ra) * R.from_matrix(Rb).inv()).magnitude())


@torch.no_grad()
def predict(model, tok):
    P = model(tok); meta = tok["meta"]
    if model.cfg["head"] == "mix":
        pm = P["mode"].float().softmax(-1); dt = W.decode_term(P["term_m"].float(), dict(RF=meta["RF"][:, None], com_d=meta["com_d"][:, None], R_d=meta["R_d"][:, None])); com = (pm[..., None] * dt["com"]).sum(2).mean(0)
        k = pm.mean(0).argmax(-1); Rm = so3.mean_rotation(dt["R"][:, torch.arange(len(k)), k], 0); pl = (pm * dt["p_lost"]).sum(-1).mean(0)
    else:
        dt = W.decode_term(P["term"].float(), meta); com = dt["com"].mean(0); Rm = so3.mean_rotation(dt["R"], 0); pl = dt["p_lost"].mean(0)
    return com.cpu().numpy(), Rm.cpu().numpy(), pl.cpu().numpy()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--models", nargs="+", required=True); ap.add_argument("--groups", nargs="+", default=["results/phase_5_5/eval/dev55"]); ap.add_argument("--tags", nargs="*", default=["T0", "T1a", "T0ext"]); ap.add_argument("--out", required=True); ap.add_argument("--max-groups", type=int, default=2000); a = ap.parse_args()
    G = RK.Groups(a.groups, 0, split="any", max_groups=a.max_groups); keep = [i for i, g in enumerate(G.groups) if Path(g["file"]).parent.name in a.tags]; print(f"[wmoff55] {len(keep)} held-out groups ({a.tags})", flush=True)
    models = {"no-motion": None}; models.update({x.split("=")[0]: W.load(x.split("=")[1], "cpu", "best.pt") for x in a.models}); out = {}
    for name, m in models.items():
        E = dict(refine=[], face=[], other=[]); FP = TP = FN = 0; brier = []; reg = []; rec = []; rho = []
        for i in keep:
            g = G.groups[i]; ok = g["ok"]; tok = G.tokens(i, "cpu"); com0 = g["st"]["com"][0].astype(float); R0 = g["st"]["cR"][0].astype(float); f0 = RK.face_of(R0)
            if m is None:
                com_p = np.repeat(com0[None], len(ok), 0); R_p = np.repeat(R0[None], len(ok), 0); pl = np.zeros(len(ok))
            else:
                com_p, R_p, pl = predict(m, tok)
            Js = RK.cost_np(g["end_com"].astype(float), g["end_R"].astype(float), g["goal"], g["face_now"], g["lost"]); Jp = RK.cost_np(com_p.astype(float), R_p.astype(float), g["goal"], g["face_now"], pl)
            for j in np.where(ok)[0]:
                Rt = g["end_R"][j].astype(float); ct = g["end_com"][j].astype(float); mv_c = 100 * np.linalg.norm(ct[:2] - com0[:2]); mv_r = geod(Rt, R0); ft = RK.face_of(Rt); fp = RK.face_of(R_p[j])
                if bool(g["lost"][j]):
                    pass
                else:
                    cat = "face" if ft != f0 else ("refine" if (mv_c < 2.0 and mv_r < 10.0) else "other"); E[cat].append((geod(R_p[j], Rt), 100 * np.linalg.norm(com_p[j][:2] - ct[:2])))
                    TP += int(fp != f0 and ft != f0); FP += int(fp != f0 and ft == f0); FN += int(fp == f0 and ft != f0)
                brier.append((float(pl[j]) - float(g["lost"][j])) ** 2)
            Jp_ = np.where(ok, Jp, np.inf); Js_ = np.where(ok, Js, np.inf); k = int(np.argmin(Jp_)); best = float(Js_.min()); reg.append(float(Js_[k] - best)); rec.append(float(Js_[k] <= best + 5.0))
            if ok.sum() >= 3 and np.ptp(Js[ok]) > 1e-6 and np.ptp(Jp[ok]) > 1e-9:
                rho.append(float(spearmanr(Jp[ok], Js[ok]).correlation))
        st = lambda v, q: float(np.percentile(v, q)) if len(v) else None
        out[name] = dict({c: dict(n=len(v), rot_med=st([x[0] for x in v], 50), rot_p90=st([x[0] for x in v], 90), pos_med=st([x[1] for x in v], 50), pos_p90=st([x[1] for x in v], 90)) for c, v in E.items()},
                         flip_precision=(TP / (TP + FP)) if (TP + FP) else None, flip_recall=(TP / (TP + FN)) if (TP + FN) else None, n_true_flips=TP + FN, loss_brier=float(np.mean(brier)) if brier else None, n_lost=int(sum(int(x) for i in keep for x in G.groups[i]["lost"][G.groups[i]["ok"]])),
                         regret_mean=float(np.mean(reg)), regret_median=float(np.median(reg)), top1_recall=float(np.mean(rec)), spearman=float(np.nanmean(rho)) if rho else None, n_groups=len(reg))
        print(name, json.dumps(out[name]), flush=True)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True); Path(a.out + ".json.tmp").write_text(json.dumps(dict(groups=a.groups, tags=a.tags, n_groups=len(keep), results=out), indent=1)); os.replace(a.out + ".json.tmp", a.out + ".json")
    L = ["| Model | Refinement rot / pos median (p90) | Face change rot / pos median (p90) | Other rot / pos median | Flip P / R | Loss Brier | Regret mean / median | Top-1 recall | Spearman |", "|---|---|---|---|---|---|---|---|---|"]
    f = lambda x: "–" if x is None else f"{x:.1f}"
    for n_, r in out.items():
        L.append(f"| {n_} | {f(r['refine']['rot_med'])}° / {f(r['refine']['pos_med'])} cm ({f(r['refine']['rot_p90'])}° / {f(r['refine']['pos_p90'])}) | {f(r['face']['rot_med'])}° / {f(r['face']['pos_med'])} cm ({f(r['face']['rot_p90'])}° / {f(r['face']['pos_p90'])}) | {f(r['other']['rot_med'])}° / {f(r['other']['pos_med'])} cm | {f(None if r['flip_precision'] is None else 100 * r['flip_precision'])} / {f(None if r['flip_recall'] is None else 100 * r['flip_recall'])} % | {r['loss_brier']:.3f} | {r['regret_mean']:.1f} / {r['regret_median']:.1f} | {100 * r['top1_recall']:.0f} % | {f(r['spearman'])} |")
    L.append(""); L.append(f"Held-out groups: {len(keep)} decisions from {a.groups} (tags {a.tags}); candidates per category: " + ", ".join(f"{c} {out['no-motion'][c]['n']}" for c in ("refine", "face", "other")) + ".")
    Path(a.out + ".md").write_text("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
