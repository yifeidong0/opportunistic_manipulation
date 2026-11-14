"""Offline replay of route-gate rules on the D2 logs (hyb38b_orc_log, 121 Phase 3.8 development face trials; tuning data, not a claim):
for every logged route plan, the candidate a rule would pick (L2 top-n shortlist, then L1 error + 30 x L1 failure rate) and whether its gate
(L1 error + margin < e36 and L2 member spread <= sigma) opens; outcome by the candidate's simulated terminal error: beneficial open =
measured + margin < e36, harmful open = measured >= e36 (no better than MPC36's own prediction).
  python scripts/v38/d2_sweep.py [--json results/phase_3_8/analysis/d2_sweep.json]"""
import argparse, json, os
from pathlib import Path

import numpy as np

BAD = ("lost", "safety", "aborted", "timeout", "no_contact")


def plans(ctrl="hyb38b_orc_log"):
    ids = [l.strip() for l in open("docs/cross_effector_wm_3_8/FACE121_dev_ids.txt") if l.strip()]
    for i in ids:
        r = json.loads(Path(f"results/phase_3_8/eval/dev/{ctrl}/{i}.json").read_text())
        for h in r["planner"]["trace"]:
            O, L = h.get("oracle"), h.get("learned")
            if O and L and h.get("e36") is not None:
                meas = np.array([np.inf if o is None else o[2] + 30.0 * float(o[1] in BAD) for o in O])
                yield dict(e36=float(h["e36"]), meas=meas, fam=[None if o is None else o[0] for o in O], e1=np.array([np.inf if v is None else v for v in L["e38_l1"]]), r1=np.array([0.0 if v is None else v for v in L["risk_l1"]]), Jm=np.array(L["Jm"]), Js=np.array(L["Js"]))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--json", default=None); x = ap.parse_args(); P = list(plans()); rows = []
    for n_top in (2, 4, 99):
        for sig in (0.6, 0.8, 1.0, 1.5, 99.0):
            for mg in (5.0, 10.0, 15.0):
                ben = harm = opens = piv = 0
                for p in P:
                    n = len(p["meas"]); top = list(np.argsort(p["Jm"])[:min(n_top, n)]); top = [k for k in top if np.isfinite(p["e1"][k])]
                    if not top:
                        continue
                    c = min(top, key=lambda k: p["e1"][k] + 30.0 * p["r1"][k])
                    if p["e1"][c] + mg < p["e36"] and p["Js"][c] <= sig:
                        opens += 1; ben += int(p["meas"][c] + mg < p["e36"]); harm += int(p["meas"][c] >= p["e36"]); piv += int(p["fam"][c] in ("tpivot", "hpivot", "seat"))
                rows.append(dict(n_top=n_top, sigma=sig, margin=mg, opens=opens, beneficial=ben, harmful=harm, pivot_opens=piv))
    print(f"{len(P)} plans; decisive (oracle) = {sum(1 for p in P if np.isfinite(p['meas']).any() and p['meas'].min() + 10 < p['e36'])}")
    for r in rows:
        print(f"  top {r['n_top']:2d} sigma {r['sigma']:4.1f} margin {r['margin']:4.1f}: opens {r['opens']:4d} beneficial {r['beneficial']:4d} harmful {r['harmful']:4d} net {r['beneficial'] - r['harmful']:4d} pivots {r['pivot_opens']}")
    if x.json:
        p = Path(x.json); t = p.with_suffix(".tmp"); t.write_text(json.dumps(rows, indent=1)); os.replace(t, p)


if __name__ == "__main__":
    main()
