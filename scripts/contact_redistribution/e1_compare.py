"""E1: robust LP ranking vs the nominal top-8 prior on the tumble, same seeds. Reads plans/cube_dc1_jaw_none_flipx-90_e1_s<k> (robust) and
plans/cube_dc1_jaw_none_flipx-90_p2c_s<k> (nominal), arm wvm_teacher_WVM; prints per-seed held-out, means with Wilson intervals, paired sign test,
and the chosen contact (s, h) per seed. Writes results/wvm/e1_compare.json.
  python scripts/contact_redistribution/e1_compare.py"""
import glob, json
from math import comb
from pathlib import Path

import numpy as np

PL = Path("results/contact_redistribution/plans"); ARM = "wvm_teacher_WVM"


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def load(tag, seed):
    f = PL / f"cube_dc1_jaw_none_flipx-90_{tag}_s{seed}" / "plans.json"
    if not f.exists():
        return None
    d = json.loads(f.read_text()); r = d["methods"][ARM]
    pf = f.parent / f"{ARM}_{r['best_graph'].replace('+', '_')}.json"; p = json.loads(pf.read_text())["predicted"]
    return dict(heldout=r["heldout"]["success_rate"], rtfs=p.get("rollouts_to_first_success"), P=r["P"][0])


def main():
    rows = []
    for s in range(10):
        a, b = load("e1", s), load("p2c", s)
        if a is None or b is None:
            continue
        rows.append((s, a, b))
    if not rows:
        print("no E1 runs yet"); return
    ha = [a["heldout"] for _, a, _ in rows]; hb = [b["heldout"] for _, _, b in rows]
    pos = sum(1 for x, y in zip(ha, hb) if x > y); neg = sum(1 for x, y in zip(ha, hb) if x < y); m = pos + neg
    p_sign = sum(comb(m, k) for k in range(pos, m + 1)) / 2 ** m if m else 1.0
    fa = sum(1 for _, a, _ in rows if a["rtfs"] is not None); fb = sum(1 for _, _, b in rows if b["rtfs"] is not None)
    out = dict(seeds=len(rows), robust_mean=float(np.mean(ha)), robust_ci=wilson(int(round(np.mean(ha) * 32)), 32), nominal_mean=float(np.mean(hb)), nominal_ci=wilson(int(round(np.mean(hb) * 32)), 32),
               robust_found=fa, nominal_found=fb, robust_better=pos, nominal_better=neg, sign_p=p_sign,
               per_seed=[dict(seed=s, robust=a["heldout"], nominal=b["heldout"], robust_sh=(round(a["P"][1], 2), round(a["P"][2], 2)), nominal_sh=(round(b["P"][1], 2), round(b["P"][2], 2))) for s, a, b in rows])
    Path("results/wvm/e1_compare.json").write_text(json.dumps(out, indent=1))
    print("E1 robust vs nominal, %d seeds: held-out %.3f [%.2f, %.2f] vs %.3f [%.2f, %.2f]; found %d vs %d; robust better on %d, worse on %d, sign p = %.3f" % (
        len(rows), out["robust_mean"], *out["robust_ci"], out["nominal_mean"], *out["nominal_ci"], fa, fb, pos, neg, p_sign))
    for r in out["per_seed"]:
        print("  seed %d: robust %.2f (s,h=%s)  nominal %.2f (s,h=%s)" % (r["seed"], r["robust"], r["robust_sh"], r["nominal"], r["nominal_sh"]))


if __name__ == "__main__":
    main()
