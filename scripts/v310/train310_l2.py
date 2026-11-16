"""Phase 3.10 macro-model variants (fine-tuned from the anchor's L2 38b_all_s0 on CF310) and their offline Gate B evaluation.
  train: OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v310/train310_l2.py train --variant ft|rank --tag 310_ft_s0 [--epochs 30] [--seed 0]
  eval:  PYTHONPATH=src python scripts/v310/train310_l2.py eval --models 38b_all_s0 310_ft_s0 310_rank_s0 --out results/phase_3_10/analysis/gateB310.json [--split train]
  scaling diagnostic: train ... --frac 0.25 (first quarter of training trials in a fixed sha256 order)
Models: results/phase_3_10/models/l2_<tag>/model.pt (anchor checkpoint read from results/phase_3_8/models). Data: results/phase_3_10/data/cf310."""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src")
from opportunistic_play.phase38.macro38 import FeatWM, Macro38
from opportunistic_play.phase310.rank310 import finetune, group_metrics, load_cf

SPLIT = json.load(open(os.environ.get("OPLAY_SPLIT", "docs/cross_object_2_8b/SPLIT_V3.json"))); BASE = "38b_all_s0"; ROOTS = {BASE: Path("results/phase_3_8/models")}


def model_dir(tag):
    return ROOTS.get(tag, Path("results/phase_3_10/models")) / f"l2_{tag}"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["train", "eval"]); ap.add_argument("--variant", default="ft"); ap.add_argument("--tag", default=None); ap.add_argument("--epochs", type=int, default=30); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--lam", type=float, default=1.0)
    ap.add_argument("--models", nargs="*", default=[]); ap.add_argument("--out", default=None); ap.add_argument("--data", default="results/phase_3_10/data/cf310")
    ap.add_argument("--split", default="val", choices=["val", "train"]); ap.add_argument("--frac", type=float, default=1.0); x = ap.parse_args()
    dev = os.environ.get("OPLAY_DEVICE", "cpu")
    if dev == "cuda" and os.environ.get("OPLAY_GPU_FRACTION"):
        torch.cuda.set_per_process_memory_fraction(float(os.environ["OPLAY_GPU_FRACTION"]))
    D = load_cf(x.data); n_tr = int((D["split"] == "train").sum()); print(json.dumps(dict(rows=len(D["X"]), train=n_tr, val=int((D["split"] == "val").sum()), groups=len(np.unique(D["grp"])), trials=len(np.unique(D["trial"])))), flush=True)
    if x.frac < 1.0:
        # data-scaling diagnostic: keep the first frac of training trials in sha256 order (fixed, seed-free); the others become unused
        tr_t = sorted(set(D["trial"][D["split"] == "train"]), key=lambda t: hashlib.sha256((t + ":310frac").encode()).hexdigest()); keep = set(tr_t[:int(round(x.frac * len(tr_t)))])
        D["split"] = np.where((D["split"] == "train") & ~np.isin(D["trial"], list(keep)), "unused", D["split"]); n_tr = int((D["split"] == "train").sum()); print(json.dumps(dict(frac=x.frac, train_trials=len(keep), train_rows=n_tr)), flush=True)
    data_sha = hashlib.sha256(np.ascontiguousarray(D["X"]).tobytes()[:10_000_000] + np.ascontiguousarray(D["Y"]).tobytes()).hexdigest()[:16]
    feat = FeatWM("results/phase_3_6/models/w36_G", dev); feat.ensure(sorted(set(D["asset"])), sorted(set(D["tool"])), SPLIT); oid, tid = feat.ids(list(D["asset"]), list(D["tool"]))
    if x.cmd == "train":
        m = Macro38.load(model_dir(BASE), feat, dev); t0 = time.time(); hist = finetune(m, D, oid, tid, variant=x.variant, epochs=x.epochs, seed=x.seed, lam=x.lam)
        out = Path("results/phase_3_10/models") / f"l2_{x.tag}"; m.save(out, extra=dict(base=BASE, variant=x.variant, lam=x.lam, data=x.data, data_sha=data_sha, n_train=n_tr, frac=x.frac, epochs=x.epochs, seed=x.seed, wall_s=round(time.time() - t0, 1), device=dev))
        va = np.where(D["split"] == "val")[0]; res = group_metrics(m.predict(D["X"][va], oid[va], tid[va]), D, va); res.pop("regret_list", None); (out / "gateB_val.json").write_text(json.dumps(res, indent=1)); print("val", json.dumps(res), flush=True)
    else:
        va = np.where(D["split"] == x.split)[0]; res = dict(data=x.data, data_sha=data_sha, split=x.split, rows_val=len(va), models={})
        for name in x.models:
            m = Macro38.load(model_dir(name), feat, dev); r = group_metrics(m.predict(D["X"][va], oid[va], tid[va]), D, va); res["models"][name] = r; print(name, json.dumps({k: v for k, v in r.items() if k != "regret_list"}), flush=True)
        # reference rankers on the same groups: random choice (expected values) and the measured noise floor from CF310 test-retest pairs
        g = D["grp"][va]; meas = D["e38"][va] + 30.0 * np.isin(D["EP"][va], [2, 4, 5, 6, 7]); rr = []; t1 = []
        for u_ in np.unique(g):
            ii = np.where(g == u_)[0]
            if len(ii) >= 3 and meas[ii].std() >= 1.0:
                rr.append(float(meas[ii].mean() - meas[ii].min())); t1.append(1.0 / len(ii))
        res["random"] = dict(regret=float(np.mean(rr)), top1=float(np.mean(t1)), n_groups=len(rr))
        if x.out:
            Path(x.out).parent.mkdir(parents=True, exist_ok=True); tmp = Path(x.out + ".tmp"); tmp.write_text(json.dumps(res, indent=1)); os.replace(tmp, x.out)
        print("random", json.dumps(res["random"]))


if __name__ == "__main__":
    main()
