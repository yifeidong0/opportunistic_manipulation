"""Phase 3.11 L2 training (from scratch, or --init38 from the historical Macro38 checkpoint; Huber loss and support-change balance 3 as the historical recipe; root-level bootstrap ensemble, M = 3) on one or more seg311 datasets, and the offline physical
evaluation used by GATES_311 G2 (held-out lineages 'val' and unseen in-domain combinations 'ctx_holdout'; no-motion baseline; settled
rotation error overall / at support changes / elsewhere, endpoint accuracy, face-change recall, duration error, within-group ranking).
  train: OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v311/train311_l2.py train --seg results/phase_3_11/segments/seg311_G2_s0.npz --tag G2_s0 [--epochs 60] [--seed 0]
  eval:  PYTHONPATH=src python scripts/v311/train311_l2.py eval --seg <npz> --models G2_s0 P_s0 ... --out results/phase_3_11/analysis/l2eval_<tag>.json"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src")
from opportunistic_play.phase38.macro38 import FeatWM, metrics, no_motion
from opportunistic_play.phase311.macro311 import Macro311

SPLIT = json.load(open(os.environ.get("OPLAY_SPLIT", "docs/cross_object_2_8b/SPLIT_V3.json"))); MD = Path("results/phase_3_11/models")


def load(paths):
    Ds = [dict(np.load(p, allow_pickle=False)) for p in paths]; D = {}
    for k in ("X", "Y", "FL", "EP", "FAM", "split", "arm", "ctx", "grp"):
        D[k] = np.concatenate([d[k] for d in Ds])
    D["asset"] = np.concatenate([d["assets"][d["oid"]] for d in Ds]); D["tool"] = np.concatenate([d["tools"][d["tid"]] for d in Ds]); D["root"] = np.array([c + "|" + g.split("|")[1] for c, g in zip(D["ctx"], D["grp"])]); return D


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["train", "eval"]); ap.add_argument("--seg", nargs="+", required=True); ap.add_argument("--tag", default=None); ap.add_argument("--epochs", type=int, default=60); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--M", type=int, default=3)
    ap.add_argument("--loss", default="huber"); ap.add_argument("--balance", type=float, default=3.0); ap.add_argument("--lr", type=float, default=1e-3); ap.add_argument("--init38", default=None, help="historical initialisation from this Macro38 checkpoint dir"); ap.add_argument("--models", nargs="*", default=[]); ap.add_argument("--out", default=None); x = ap.parse_args()
    dev = os.environ.get("OPLAY_DEVICE", "cpu")
    if dev == "cuda" and os.environ.get("OPLAY_GPU_FRACTION"):
        torch.cuda.set_per_process_memory_fraction(float(os.environ["OPLAY_GPU_FRACTION"]))
    D = load(x.seg); data_sha = hashlib.sha256(np.ascontiguousarray(D["X"]).tobytes()[:10_000_000] + np.ascontiguousarray(D["Y"]).tobytes()).hexdigest()[:16]
    feat = FeatWM("results/phase_3_6/models/w36_G", dev); feat.ensure(sorted(set(D["asset"])), sorted(set(D["tool"])), SPLIT); oid, tid = feat.ids(list(D["asset"]), list(D["tool"])); D["oid"] = oid; D["tid"] = tid
    print(json.dumps(dict(rows=len(D["X"]), split={s: int((D["split"] == s).sum()) for s in ("train", "val", "ctx_holdout")}, data_sha=data_sha)), flush=True)
    if x.cmd == "train":
        out = MD / f"l2_{x.tag}"
        if (out / "model.pt").exists():
            print("exists", out); return
        m = Macro311(feat, dict(M=x.M, seed=x.seed, loss=x.loss, balance=x.balance)); t0 = time.time()
        if x.init38:
            m.init_from_38(x.init38)
        m.train(D, epochs=x.epochs, seed=x.seed, lr=x.lr)
        m.save(out, extra=dict(seg=x.seg, data_sha=data_sha, n_train=int((D["split"] == "train").sum()), epochs=x.epochs, seed=x.seed, lr=x.lr, loss=x.loss, balance=x.balance, init38=x.init38, wall_s=round(time.time() - t0, 1), device=dev))
        res = {}
        for sp in ("val", "ctx_holdout"):
            idx = np.where(D["split"] == sp)[0]
            if len(idx):
                res[sp] = metrics(m.predict(D["X"][idx], oid[idx], tid[idx]), D, idx, x.tag); res[sp + "_nomotion"] = metrics(no_motion(D, idx), D, idx, "no_motion")
        (out / "eval.json").write_text(json.dumps(res, indent=1, default=float)); print(json.dumps(res, default=float)[:2000], flush=True)
    else:
        res = dict(seg=x.seg, data_sha=data_sha, models={})
        for sp in ("val", "ctx_holdout"):
            idx = np.where(D["split"] == sp)[0]
            if not len(idx):
                continue
            res["models"].setdefault("no_motion", {})[sp] = metrics(no_motion(D, idx), D, idx, "no_motion")
            for name in x.models:
                m = Macro311.load(MD / f"l2_{name}", feat, dev); res["models"].setdefault(name, {})[sp] = metrics(m.predict(D["X"][idx], oid[idx], tid[idx]), D, idx, name)
            # historical macro model (Phase 3.8 L2 38b_all_s0, Macro38) on the rows it can encode (Phase 3.8 families: the first 22 parameter dims
            # of u_vec311 are its u_vec); every model is also scored on that same subset for a matched comparison
            old = idx[D["FAM"][idx] < 6]
            if len(old):
                from opportunistic_play.phase38.macro38 import Macro38
                h = Macro38.load(Path("results/phase_3_8/models/l2_38b_all_s0"), feat, dev); X38 = np.concatenate([D["X"][old, :135], D["X"][old, 135:157]], 1)
                res["models"].setdefault("hist_38b", {})[sp + "_oldfam"] = metrics(h.predict(X38, oid[old], tid[old]), D, old, "hist_38b")
                res["models"]["no_motion"][sp + "_oldfam"] = metrics(no_motion(D, old), D, old, "no_motion")
                for name in x.models:
                    m = Macro311.load(MD / f"l2_{name}", feat, dev); res["models"][name][sp + "_oldfam"] = metrics(m.predict(D["X"][old], oid[old], tid[old]), D, old, name)
        if x.out:
            Path(x.out).parent.mkdir(parents=True, exist_ok=True); tmp = Path(x.out + ".tmp"); tmp.write_text(json.dumps(res, indent=1, default=float)); os.replace(tmp, x.out)
        for n_, r in res["models"].items():
            print(n_, json.dumps({sp: {k: (round(v, 3) if isinstance(v, float) else v) for k, v in rr.items() if k in ("n", "rot_settled", "rot_settled_face", "rot_settled_nonface", "pos_settled_cm", "ep_acc", "face_recall", "rank_regret", "rank_rho")} for sp, rr in r.items()}))


if __name__ == "__main__":
    main()
