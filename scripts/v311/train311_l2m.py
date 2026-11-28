"""Phase 3.11 steps 2/3 (user plan 2026-11-17 23:16): train and evaluate the contact-mode-conditioned macro model (phase311/macro311m.py)
against the averaging macro model on the SAME pooled data (the four seed-0 collectors' seg311 files; sibling groups and root lineages are
keyed per collector so that identical context names in different collectors never merge). Development only.
  train: python scripts/v311/train311_l2m.py train --tag <tag> --kind avg|mode [--lambda-rank 0.3] [--epochs 20]   (historical init, GPU)
  eval:  python scripts/v311/train311_l2m.py eval --models <tag> ... --out results/phase_3_11/analysis/l2m_eval.json
Metrics on val (held-out lineages) and ctx_holdout (unseen in-domain combinations): settled rotation error at support changes / elsewhere
(macro38.metrics) for the most-probable-mode prediction (mu_top), the probability-weighted average (mu_avg, what averaging yields) and the
true-mode head (mu_oracle: upper bound of mode conditioning); mode accuracy, NLL and Brier score; ranking within same-start groups (Spearman,
top-1 regret) with the score each model would rank by (averaging model: |rot| of its mean; mode model: E_k[p_k |rot_k|]); the historical L2
on the rows it can encode (Phase 3.8 families)."""
import argparse, json, os, sys, time
from pathlib import Path

import numpy as np
import torch
from scipy.stats import spearmanr

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v311")
from opportunistic_play.phase38.macro38 import FeatWM, metrics, no_motion
from opportunistic_play.phase311.macro311 import Macro311
from opportunistic_play.phase311.macro311m import Macro311M, modes
import train311_l2 as T

SEGS = [f"results/phase_3_11/segments/seg311_{a}_s0.npz" for a in ("U", "P", "G1", "G2")]; MD = Path("results/phase_3_11/models")


def load():
    D = T.load(SEGS); D["grp_key"] = np.array([a + "|" + g for a, g in zip(D["arm"], D["grp"])]); D["root"] = np.array([a + "|" + r for a, r in zip(D["arm"], D["root"])]); return D


def ranking(score, D, idx):
    g = D["grp_key"][idx]; t = np.degrees(np.linalg.norm(D["Y"][idx, 6:9], axis=1)); rho = []; reg = []
    for u in np.unique(g):
        ii = np.where(g == u)[0]
        if len(ii) >= 3 and t[ii].std() > 1.0:
            r = spearmanr(score[ii], t[ii]).correlation
            if np.isfinite(r):
                rho.append(r)
            reg.append(t[ii].max() - t[ii][np.argmax(score[ii])])
    return dict(rank_rho=round(float(np.mean(rho)), 4) if rho else None, rank_regret=round(float(np.mean(reg)), 3) if reg else None, n_groups=len(reg))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["train", "eval"]); ap.add_argument("--tag", default=None); ap.add_argument("--kind", default="mode", choices=("avg", "mode", "axis", "axisprior")); ap.add_argument("--lambda-rank", type=float, default=0.0)
    ap.add_argument("--epochs", type=int, default=20); ap.add_argument("--lr", type=float, default=3e-4); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--models", nargs="*", default=[]); ap.add_argument("--out", default=None); x = ap.parse_args()
    dev = os.environ.get("OPLAY_DEVICE", "cpu")
    if dev == "cuda" and os.environ.get("OPLAY_GPU_FRACTION"):
        torch.cuda.set_per_process_memory_fraction(float(os.environ["OPLAY_GPU_FRACTION"]))
    D = load(); feat = FeatWM("results/phase_3_6/models/w36_G", dev); feat.ensure(sorted(set(D["asset"])), sorted(set(D["tool"])), T.SPLIT); oid, tid = feat.ids(list(D["asset"]), list(D["tool"])); D["oid"] = oid; D["tid"] = tid
    MO = modes(D); print(json.dumps(dict(rows=len(D["X"]), modes={k: int((MO == k).sum()) for k in range(3)}, split={s: int((D["split"] == s).sum()) for s in ("train", "val", "ctx_holdout")})), flush=True)
    if x.cmd == "train":
        out = MD / f"l2_{x.tag}"
        if (out / "model.pt").exists():
            print("exists", out); return
        t0 = time.time()
        if x.kind == "avg":
            m = Macro311(feat, dict(M=3, seed=x.seed, loss="huber", balance=3.0)); m.init_from_38("results/phase_3_8/models/l2_38b_all_s0"); m.train(D, epochs=x.epochs, seed=x.seed, lr=x.lr)
        else:
            md = "axis" if x.kind in ("axis", "axisprior") else "coarse"; m = Macro311M(feat, dict(M=3, seed=x.seed, balance=3.0, lambda_rank=x.lambda_rank, K=8 if md == "axis" else 3, mode_def=md, prior=x.kind == "axisprior")); m.init_from_38("results/phase_3_8/models/l2_38b_all_s0"); m.train(D, epochs=x.epochs, seed=x.seed, lr=x.lr)
        m.save(out, extra=dict(segs=SEGS, kind=x.kind, lambda_rank=x.lambda_rank, epochs=x.epochs, lr=x.lr, seed=x.seed, n_train=int((D["split"] == "train").sum()), wall_s=round(time.time() - t0, 1), device=dev)); print("saved", out, flush=True); return
    res = dict(segs=SEGS, models={})
    from opportunistic_play.phase38.macro38 import Macro38
    h = Macro38.load(Path("results/phase_3_8/models/l2_38b_all_s0"), feat, dev)
    for sp in ("val", "ctx_holdout"):
        idx = np.where(D["split"] == sp)[0]; old = idx[D["FAM"][idx] < 6]
        res["models"].setdefault("no_motion", {})[sp] = metrics(no_motion(D, idx), D, idx, "no_motion"); res["models"]["no_motion"][sp + "_oldfam"] = metrics(no_motion(D, old), D, old, "no_motion")
        X38 = np.concatenate([D["X"][old, :135], D["X"][old, 135:157]], 1); Ph = h.predict(X38, oid[old], tid[old]); r = metrics(Ph, D, old, "hist_38b"); r.update({f"own_{k}": v for k, v in ranking(np.degrees(np.linalg.norm(Ph["mu"].mean(0)[:, 6:9], axis=1)), D, old).items()}); res["models"].setdefault("hist_38b", {})[sp + "_oldfam"] = r
        for name in x.models:
            d_ = torch.load(MD / f"l2_{name}" / "model.pt", map_location="cpu", weights_only=False); is_mode = d_["cfg"].get("family") == "mode"
            m = (Macro311M if is_mode else Macro311).load(MD / f"l2_{name}", feat, dev); R_ = res["models"].setdefault(name, {})
            for key, ii in ((sp, idx), (sp + "_oldfam", old)):
                P = m.predict(D["X"][ii], oid[ii], tid[ii])
                if is_mode:
                    Km = int(d_["cfg"].get("K", 3)); mo = modes(D, d_["cfg"].get("mode_def", "coarse"))[ii]; Po = P["mu_modes"][:, np.arange(len(ii)), mo]; pk = P["pk"].mean(0)
                    r = metrics(dict(mu=P["mu_top"]), D, ii, name); r["avg"] = metrics(dict(mu=P["mu_avg"]), D, ii, name); r["oracle_mode"] = metrics(dict(mu=Po), D, ii, name)
                    r.update(mode_acc=round(float((pk.argmax(1) == mo).mean()), 4), mode_nll=round(float(-np.log(pk[np.arange(len(ii)), mo] + 1e-6).mean()), 4), mode_brier=round(float(((pk - np.eye(Km)[mo]) ** 2).sum(1).mean()), 4))
                    mag = np.degrees(np.linalg.norm(P["mu_modes"].mean(0)[..., 6:9], axis=-1)); score = (pk * mag).sum(1)
                else:
                    r = metrics(P, D, ii, name); score = np.degrees(np.linalg.norm(P["mu"].mean(0)[:, 6:9], axis=1))
                r.update({f"own_{k}": v for k, v in ranking(score, D, ii).items()}); R_[key] = r
    if x.out:
        Path(x.out).parent.mkdir(parents=True, exist_ok=True); tmp = Path(x.out + ".tmp"); tmp.write_text(json.dumps(res, indent=1, default=float)); os.replace(tmp, x.out)
    for n_, r in res["models"].items():
        for sp_, rr in r.items():
            print(n_, sp_, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in rr.items() if k in ("n", "rot_settled", "rot_settled_face", "rot_settled_nonface", "own_rank_rho", "own_rank_regret", "mode_acc", "mode_brier")}, ("avg_face", round(rr["avg"]["rot_settled_face"], 2), "oracle_face", round(rr["oracle_mode"]["rot_settled_face"], 2)) if "avg" in rr else "")


if __name__ == "__main__":
    main()
