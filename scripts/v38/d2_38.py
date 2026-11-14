"""D2 analysis (pre-registered in PLAN_38.md): where the learned route ranking loses the oracle's decisive routes. Reads hyb38b_orc_log records:
every route-plan trace entry holds, for every candidate of the same pool at the same state, the simulated outcome (oracle: [family, endpoint,
measured terminal error]) and the learned scores (L2 depth-2 mean Jm / member spread Js, L2 top 2, L1 imagination error and failure rate).
Decisive plan = the oracle-best candidate (min measured error + 30 x failure endpoint) beats MPC36's predicted error e36 by the gate margin 10.
Stages of the plan_routes rule: (a) L2 shortlist (top 2), (b) L1 choice inside the shortlist, (c) gate (L1 error + 10 < e36 and Js <= 0.6).
  python scripts/v38/d2_38.py [--ctrl hyb38b_orc_log] [--json results/phase_3_8/analysis/d2_38.json]"""
import argparse, json, os
from pathlib import Path

import numpy as np

BAD = ("lost", "safety", "aborted", "timeout", "no_contact"); PIV = ("tpivot", "hpivot", "seat")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ctrl", default="hyb38b_orc_log"); ap.add_argument("--json", default=None); ap.add_argument("--margin", type=float, default=10.0); ap.add_argument("--sigma", type=float, default=0.6); ap.add_argument("--tol", type=float, default=5.0); x = ap.parse_args()
    ids = [l.strip() for l in open("docs/cross_effector_wm_3_8/FACE121_dev_ids.txt") if l.strip()]; rows = []
    for i in ids:
        f = Path(f"results/phase_3_8/eval/dev/{x.ctrl}/{i}.json")
        if not f.exists():
            continue
        r = json.loads(f.read_text())
        for h in r["planner"]["trace"]:
            O, L = h.get("oracle"), h.get("learned")
            if not O or not L or h.get("e36") is None:
                continue
            n = len(O); meas = np.array([np.inf if o is None else o[2] for o in O]); risk = np.array([0.0 if o is None else float(o[1] in BAD) for o in O]); fam = [None if o is None else o[0] for o in O]
            if not np.isfinite(meas).any():
                continue
            ob = int(np.argmin(meas + 30.0 * risk)); e36 = float(h["e36"]); decisive = bool(meas[ob] + x.margin < e36)
            e1 = np.array([np.inf if v is None else v for v in L["e38_l1"]]); r1 = np.array([0.0 if v is None else v for v in L["risk_l1"]]); Js = np.array(L["Js"]); top2 = [k for k in L["top2"] if k < n]
            c1 = min(top2, key=lambda k: e1[k] + 30.0 * r1[k]) if top2 else None                     # plan_routes choice inside the shortlist
            call = int(np.argmin(e1 + 30.0 * r1)) if np.isfinite(e1).any() else None                   # L1 over all candidates
            gate = lambda k: k is not None and np.isfinite(e1[k]) and e1[k] + x.margin < e36 and Js[k] <= x.sigma
            ok = lambda k: k is not None and np.isfinite(meas[k]) and meas[k] <= meas[ob] + x.tol
            rows.append(dict(id=i, tick=h.get("tick"), decisive=decisive, best_family=fam[ob], best_pivot=fam[ob] in PIV, n=n, in_top2=ob in top2, shortlist_ok=any(ok(k) for k in top2), l1_choice_ok=ok(c1),
                             l1_all_ok=ok(call), l1_all_regret=float(meas[call] - meas[ob]) if call is not None and np.isfinite(meas[call]) else None, gate_best=bool(gate(ob)), gate_best_err=bool(np.isfinite(e1[ob]) and e1[ob] + x.margin < e36), gate_best_sigma=bool(Js[ob] <= x.sigma),
                             e2e_open=bool(gate(c1)), e2e_ok=bool(gate(c1) and ok(c1)), l1all_gate_ok=bool(gate(call) and ok(call)), oracle_gain=float(e36 - meas[ob])))
    D = [r for r in rows if r["decisive"]]; out = dict(ctrl=x.ctrl, plans=len(rows), decisive=len(D), by={})
    def summ(S):
        if not S:
            return {}
        k = len(S); reg = [r["l1_all_regret"] for r in S if r["l1_all_regret"] is not None]
        stage = dict(shortlist_miss=sum(not r["shortlist_ok"] for r in S), l1_misrank_in_shortlist=sum(r["shortlist_ok"] and not r["l1_choice_ok"] for r in S), gate_closed_on_good_choice=sum(r["l1_choice_ok"] and not r["e2e_open"] for r in S), recovered=sum(r["e2e_ok"] for r in S))
        return dict(n=k, oracle_best_in_top2=sum(r["in_top2"] for r in S), good_in_shortlist=sum(r["shortlist_ok"] for r in S), l1_choice_ok=sum(r["l1_choice_ok"] for r in S), l1_all_ok=sum(r["l1_all_ok"] for r in S),
                    l1_all_regret_median=float(np.median(reg)) if reg else None, learned_gate_passes_best=sum(r["gate_best"] for r in S), gate_best_fails_err=sum(not r["gate_best_err"] for r in S), gate_best_fails_sigma=sum(not r["gate_best_sigma"] for r in S),
                    e2e_recovered=sum(r["e2e_ok"] for r in S), l1all_plus_gate_recovered=sum(r["l1all_gate_ok"] for r in S), loss_stage=stage)
    out["by"] = dict(all=summ(D), best_pivot_or_seat=summ([r for r in D if r["best_pivot"]]), best_slide_or_poke=summ([r for r in D if not r["best_pivot"]]))
    print(f"{x.ctrl}: {len(rows)} route plans with both scores, {len(D)} decisive (oracle best beats MPC36's prediction by {x.margin})")
    for k, v in out["by"].items():
        if v:
            print(f"  {k:20s} n={v['n']:4d}  best in L2 top2 {v['oracle_best_in_top2']}  good (≤{x.tol}) in top2 {v['good_in_shortlist']}  L1 choice good {v['l1_choice_ok']}  L1-all good {v['l1_all_ok']} (median regret {v['l1_all_regret_median']})  "
                  f"learned gate passes best {v['learned_gate_passes_best']} (fails err {v['gate_best_fails_err']}, sigma {v['gate_best_fails_sigma']})  end-to-end recovered {v['e2e_recovered']}  L1-all+gate {v['l1all_plus_gate_recovered']}  loss stage {v['loss_stage']}")
    if x.json:
        p = Path(x.json); t = p.with_suffix(".tmp"); t.write_text(json.dumps(dict(out, rows=rows), indent=1, default=lambda v: v.item() if hasattr(v, "item") else str(v))); os.replace(t, p)


if __name__ == "__main__":
    main()
