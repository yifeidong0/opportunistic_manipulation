"""Phase 3.8 Gate B: train and evaluate macro models on a seg38 dataset.
  train: OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v38/gateB38.py train --seg results/phase_3_8/segments/seg38_pilot.npz --tag pilot_s0 --seed 0 [--idcond] [--arms A,B] [--epochs 60]
  eval:  PYTHONPATH=src python scripts/v38/gateB38.py eval --seg ... --models pilot_s0 pilot_s1 --out results/phase_3_8/analysis/gateB_pilot.json
Models in results/phase_3_8/models/l2_<tag>/model.pt. Feature tables from --feat (default W36-G checkpoint: tables only, its weights unused)."""
import argparse, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src")
from opportunistic_play.phase38.macro38 import FeatWM, Macro38, load_seg, metrics, no_motion

SPLIT = json.load(open(os.environ.get("OPLAY_SPLIT", "docs/cross_object_2_8b/SPLIT_V3.json")))


def strata(D):
    out = {}
    for s in ("val", "ctx_holdout"):
        idx = np.where(D["split"] == s)[0]
        if len(idx):
            out[s] = idx
    out["train"] = np.where(D["split"] == "train")[0]; return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["train", "eval"]); ap.add_argument("--seg", required=True); ap.add_argument("--tag", default="pilot_s0"); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--idcond", action="store_true"); ap.add_argument("--arms", default=None); ap.add_argument("--epochs", type=int, default=60)
    ap.add_argument("--feat", default="results/phase_3_6/models/w36_G"); ap.add_argument("--models", nargs="*", default=[]); ap.add_argument("--out", default=None); ap.add_argument("--members", type=int, default=5); ap.add_argument("--frac", type=float, default=1.0); ap.add_argument("--loss", default="nll"); ap.add_argument("--overfit", type=int, default=0); ap.add_argument("--balance", type=float, default=0.0); ap.add_argument("--family", default="mlp"); ap.add_argument("--steps", type=int, default=10); x = ap.parse_args()
    dev = os.environ.get("OPLAY_DEVICE", "cpu"); D = load_seg(x.seg); meta = json.loads(Path(x.seg).with_suffix(".json").read_text()); feat = FeatWM(x.feat, dev); feat.ensure(meta["assets"], meta["tools"], SPLIT)
    oid, tid = feat.ids([meta["assets"][i] for i in D["oid"]], [meta["tools"][i] for i in D["tid"]]); D["oid"], D["tid"] = oid, tid
    if x.cmd == "train":
        if x.arms:
            keep = np.isin(D["arm"], x.arms.split(",")); D["split"] = np.where(keep, D["split"], "excluded")
        if x.frac < 1.0:
            rng = np.random.default_rng(x.seed + 7); tr = np.where(D["split"] == "train")[0]; drop = rng.choice(tr, int((1 - x.frac) * len(tr)), replace=False); D["split"][drop] = "excluded"
        if x.overfit:                                                                 # smallest-training-set test: train and evaluate on the same few rows (half of them face changes)
            rng = np.random.default_rng(x.seed); tr = np.where(D["split"] == "train")[0]; f_ = tr[D["FL"][tr, 0] > 0.5]; o_ = tr[D["FL"][tr, 0] <= 0.5]; keep = np.concatenate([rng.choice(f_, min(x.overfit // 2, len(f_)), replace=False), rng.choice(o_, x.overfit - min(x.overfit // 2, len(f_)), replace=False)])
            D["split"] = np.full(len(D["split"]), "excluded"); D["split"][keep] = "train"
        m = Macro38(feat, dict(M=x.members, idcond=x.idcond, seed=x.seed, loss=x.loss, balance=x.balance, family=("diff" if x.family == "diff" else "mlp"), steps=x.steps)); t0 = time.time(); m.train(D, epochs=x.epochs, seed=x.seed)
        out = Path("results/phase_3_8/models") / f"l2_{x.tag}"; m.save(out, extra=dict(seg=x.seg, seg_sha=meta["sha"], n_train=int((D["split"] == "train").sum()), arms=x.arms, frac=x.frac, wall_s=time.time() - t0, device=dev))
        S = strata(D); res = {s: metrics(m.predict(D["X"][i], oid[i], tid[i]), D, i, x.tag) for s, i in S.items() if len(i)}; (out / "metrics.json").write_text(json.dumps(res, indent=1)); print(json.dumps({s: {k: res[s][k] for k in ("n", "n_face", "rot_settled", "rot_settled_face", "pos_settled_cm", "ep_acc", "face_recall", "rank_rho", "rank_regret")} for s in res}, indent=1))
    else:
        S = strata(D); res = dict(seg=x.seg, seg_sha=meta["sha"], n=meta["n"], models={}, no_motion={s: metrics(no_motion(D, i), D, i, "no_motion") for s, i in S.items() if s != "train"})
        for name in x.models:
            m = Macro38.load(Path("results/phase_3_8/models") / f"l2_{name}", feat, dev); res["models"][name] = {s: metrics(m.predict(D["X"][i], oid[i], tid[i]), D, i, name) for s, i in S.items() if s != "train"}
            # action sensitivity: the primitive block (u, 135:157) permuted across rows; a model that ignores u keeps its metrics
            i = S["val"]; Xs = D["X"][i].copy(); rng = np.random.default_rng(1); Xs[:, 135:157] = Xs[rng.permutation(len(i)), 135:157]; Ps = m.predict(Xs, oid[i], tid[i]); P0 = m.predict(D["X"][i], oid[i], tid[i])
            res["models"][name]["val_u_shuffled"] = metrics(Ps, D, i, name + "_ushuf"); res["models"][name]["u_sensitivity_deg"] = float(np.degrees(np.linalg.norm(Ps["mu"].mean(0)[:, 6:9] - P0["mu"].mean(0)[:, 6:9], axis=1)).mean())
        if x.out:
            Path(x.out).parent.mkdir(parents=True, exist_ok=True); tmp = Path(x.out + ".tmp"); tmp.write_text(json.dumps(res, indent=1)); tmp.replace(x.out)
        for k, v in res["models"].items():
            print(k, json.dumps(v.get("val")))
        print("no_motion", json.dumps(res["no_motion"].get("val")))


if __name__ == "__main__":
    main()
