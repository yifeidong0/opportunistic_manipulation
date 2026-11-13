"""Gate B audit (RESULTS §4.9): tick-model closed-loop imagination (l1imag38 output + per-row predictions) and the macro model scored on EXACTLY
the same seg38 rows, split into held-out roots ('val') and held-out contexts ('ctx_holdout'), with the no-motion baseline on the same rows.
For an imagination output without per-row predictions (runs before 2026-11-13 18:00) only the pooled L2 metrics on its rows are added.
  OPLAY_SPLIT=... PYTHONPATH=src python scripts/v38/l1l2_rows.py --seg results/phase_3_8/segments/seg38_fullEp2.npz --l2 fullEp2_all_s0 \
      --imag results/phase_3_8/analysis/l1imag_fullEp2_ho.json results/phase_3_8/analysis/l1imag_fullEp2.json --out results/phase_3_8/analysis/l1l2_rows.json"""
import argparse, json, os, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "src")
from opportunistic_play.phase38.macro38 import FeatWM, Macro38, load_seg, metrics, no_motion

SPLIT = json.load(open(os.environ.get("OPLAY_SPLIT", "docs/cross_object_2_8b/SPLIT_V3.json")))
KEYS = ("n", "n_face", "rot_settled_face", "rot_settled_nonface", "pos_settled_cm", "rank_rho", "rank_regret", "ep_acc")


def short(m):
    return {k: m.get(k) for k in KEYS}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--seg", required=True); ap.add_argument("--l2", required=True); ap.add_argument("--imag", nargs="+", required=True); ap.add_argument("--feat", default="results/phase_3_6/models/w36_G"); ap.add_argument("--out", required=True); x = ap.parse_args()
    dev = os.environ.get("OPLAY_DEVICE", "cpu"); D = load_seg(x.seg); meta = json.loads(Path(x.seg).with_suffix(".json").read_text()); feat = FeatWM(x.feat, dev); feat.ensure(meta["assets"], meta["tools"], SPLIT)
    oid, tid = feat.ids([meta["assets"][i] for i in D["oid"]], [meta["tools"][i] for i in D["tid"]]); D["oid"], D["tid"] = oid, tid
    m2 = Macro38.load(Path("results/phase_3_8/models") / f"l2_{x.l2}", feat, dev); res = dict(seg=x.seg, l2=x.l2, runs={})
    for f in x.imag:
        J = json.loads(Path(f).read_text()); pf = Path(f).with_name(Path(f).stem + "_pred.npz"); r = dict(tag=J["tag"], wm=J["wm"], failed=J["failed"])
        if pf.exists():
            z = np.load(pf); rows = z["rows"]; assert np.array_equal(rows, np.asarray(J["rows"])), "prediction rows differ from the JSON rows"
            for s in ("val", "ctx_holdout", "all"):
                k = np.arange(len(rows)) if s == "all" else np.where(D["split"][rows] == s)[0]
                if not len(k):
                    continue
                i = rows[k]; r[s] = dict(L1=short(metrics(dict(mu=z["mu"][:, k], ep=z["ep"][:, k]), D, i, J["tag"])), L2=short(metrics(m2.predict(D["X"][i], oid[i], tid[i]), D, i, x.l2)), no_motion=short(metrics(no_motion(D, i), D, i, "no_motion")))
        else:
            i = np.asarray(J["rows"]); r["all"] = dict(L1=short(J["val"]), L2=short(metrics(m2.predict(D["X"][i], oid[i], tid[i]), D, i, x.l2)), no_motion=short(J["no_motion_same_rows"])); r["note"] = "no per-row predictions: pooled rows only"
        res["runs"][J["tag"]] = r
        for s in ("val", "ctx_holdout", "all"):
            if s in r:
                print(f"{J['tag']:22s} {s:12s} n={r[s]['L1']['n']:5d} face L1 {r[s]['L1']['rot_settled_face']:.1f}  L2 {r[s]['L2']['rot_settled_face']:.1f}  no-motion {r[s]['no_motion']['rot_settled_face']:.1f} | regret L1 {r[s]['L1']['rank_regret']:.1f} L2 {r[s]['L2']['rank_regret']:.1f} nm {r[s]['no_motion']['rank_regret']:.1f}", flush=True)
    tmp = Path(x.out + ".tmp"); tmp.write_text(json.dumps(res, indent=1, default=float)); tmp.replace(x.out)


if __name__ == "__main__":
    main()
