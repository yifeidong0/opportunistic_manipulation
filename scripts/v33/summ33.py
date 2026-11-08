"""Phase 3.3 summary of evaluation records: per controller SR over valid trials (30 deg / 3 cm, 3 settled ticks, tool retained), by goal stratum, drops,
and the paired difference against a reference controller on trials valid for both (McNemar exact p, bootstrap 95 % interval).
  python scripts/v33/summ33.py --set dev --ref b32 [--ctrl c1 f1 ...] [--subset slot0]    (--set bench --ref p32 compares with the Phase 3.2 physical records)"""
import argparse, glob, json
from pathlib import Path

import numpy as np
from scipy.stats import binomtest


def load(set_, ctrl):
    d = Path("results/phase_3_2/eval/w32/physical") if ctrl == "p32" else Path(f"results/phase_3_3/eval/{set_}/{ctrl}/physical"); out = {}
    for f in glob.glob(str(d / "*.json")):
        r = json.load(open(f)); out[r["id"]] = dict(ok=bool(r.get("success")), valid=not r.get("acquisition_failed") and not r.get("invalid_start"), fam=r.get("family"), st=r.get("stratum"), drop=r.get("drop_tick") is not None,
                                                    split=r.get("grasp_split"), reason=r.get("reason"), slot=r["id"])
    return out


def stratum(x):
    return "reposition" if x["fam"] == "reposition" else f"{x['fam'][:5]}-{x['st']}"


def paired(A, B, ids):
    a = np.array([A[i]["ok"] for i in ids], float); b = np.array([B[i]["ok"] for i in ids], float)
    if len(ids) == 0:
        return None
    n10 = int(((a == 1) & (b == 0)).sum()); n01 = int(((a == 0) & (b == 1)).sum()); p = binomtest(n10, n10 + n01).pvalue if n10 + n01 else 1.0
    rng = np.random.default_rng(0); bs = [float((a[k] - b[k]).mean()) for k in (rng.integers(0, len(ids), len(ids)) for _ in range(2000))]
    return dict(n=len(ids), d=100 * float((a - b).mean()), lo=100 * np.percentile(bs, 2.5), hi=100 * np.percentile(bs, 97.5), n10=n10, n01=n01, p=p)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--set", default="dev"); ap.add_argument("--ref", default="b32"); ap.add_argument("--ctrl", nargs="*"); ap.add_argument("--subset", default="all"); ap.add_argument("--json"); a = ap.parse_args()
    ctrls = a.ctrl or sorted(Path(f"results/phase_3_3/eval/{a.set}").iterdir().__iter__().__class__ and [p.name for p in Path(f"results/phase_3_3/eval/{a.set}").iterdir() if p.is_dir()])
    ref = load(a.set, a.ref); res = {}
    keep = (lambda i: "_00_" in i or "_01_" in i or "_02_" in i or "_03_" in i or "_04_" in i or "_05_" in i) if False else (lambda i: True)
    for c in [a.ref] + [c for c in ctrls if c != a.ref]:
        X = load(a.set, c) if c != a.ref else ref
        if a.subset == "slot0":
            X = {k: v for k, v in X.items() if any(k.startswith(p) for p in [t["id"] for t in []]) or True}
        V = {k: v for k, v in X.items() if v["valid"]}; n = len(V); s = sum(v["ok"] for v in V.values())
        line = f"{c:8s} records {len(X):4d} valid {n:4d} SR {s}/{n} = {100 * s / max(n, 1):5.1f} %  drops {sum(v['drop'] for v in V.values()):3d}"
        by = {}
        for v in V.values():
            k = stratum(v); by.setdefault(k, [0, 0]); by[k][0] += v["ok"]; by[k][1] += 1
        line += "  | " + "  ".join(f"{k} {x[0]}/{x[1]}" for k, x in sorted(by.items()))
        sp = {}
        for v in V.values():
            sp.setdefault(v["split"], [0, 0]); sp[v["split"]][0] += v["ok"]; sp[v["split"]][1] += 1
        line += "  | " + "  ".join(f"{k} {x[0]}/{x[1]}={100 * x[0] / x[1]:.1f}" for k, x in sorted(sp.items()))
        res[c] = dict(n=n, s=s, by=by, split=sp)
        if c != a.ref:
            ids = [i for i in V if i in ref and ref[i]["valid"]]; pr = paired(X, ref, ids)
            if pr:
                line += f"\n         paired vs {a.ref}: {pr['n']} trials, {pr['d']:+.1f} pp [{pr['lo']:+.1f}, {pr['hi']:+.1f}], discordant {pr['n10']}/{pr['n01']}, McNemar p {pr['p']:.3f}"
                bys = {}
                for i in ids:
                    bys.setdefault(stratum(X[i]), []).append(i)
                line += "\n         by stratum: " + "  ".join(f"{k} {paired(X, ref, v)['d']:+.0f} ({len(v)})" for k, v in sorted(bys.items()))
                res[c]["paired"] = pr
        print(line)
    if a.json:
        Path(a.json).write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
