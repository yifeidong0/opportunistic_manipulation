"""World-model selection quality against the simulator (Phase 2.4): for recorded decisions with dual scoring (model prediction and closed-loop
oracle outcome for the SAME candidates) report top-1 agreement, Spearman rank correlation, regret in degrees (oracle outcome of the model's pick
minus the oracle-best outcome), and the model's predicted-vs-realised end error; split by goal class and by whether the oracle-best candidate
changed the resting face (a contact switch). Reads candidate_traces.json of eval cells run with --planner-json '{"log_oracle": true}'.
  python -m opportunistic_play.reporting.ranking_accuracy results/oplay24/eval_rank/*/* """
from __future__ import annotations

import glob, json, sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr


def analyse(dirs):
    rows = defaultdict(list)
    for d in dirs:
        ct = Path(d) / "candidate_traces.json"
        if not ct.exists():
            continue
        eff = Path(d).name
        for tr in json.loads(ct.read_text()):
            for dec in tr["decisions"]:
                du = dec.get("dual")
                if not du or not du.get("th_oracle_end"):
                    continue
                om = np.array([x if x is not None else np.nan for x in du["th_oracle_end"]]); mm = np.array([x if x is not None else np.nan for x in du["th_model_end"]]); jm = np.array(du["J_model"])
                ok = ~np.isnan(om) & ~np.isnan(mm)
                if ok.sum() < 3:
                    continue
                om, mm, jm = om[ok], mm[ok], jm[ok]
                k_model = int(np.argmin(jm)); k_or = int(np.argmin(om))
                rho = spearmanr(jm, om).correlation
                switch = bool((dec["th_now"] - om.min()) > 45)
                r = dict(eff=eff, goal=tr["goal_class"], top1=int(k_model == k_or), rho=float(rho) if not np.isnan(rho) else 0.0, regret=float(om[k_model] - om.min()),
                         pred_err=float(abs(mm[k_model] - om[k_model])), gain_pred=float(dec["th_now"] - mm[k_model]), gain_real=float(dec["th_now"] - om[k_model]), switch=switch, n=int(ok.sum()))
                rows["all"].append(r); rows[tr["goal_class"]].append(r); rows["switch" if switch else "no_switch"].append(r); rows["eff:" + eff].append(r)
    out = {}
    for k, rs in rows.items():
        if not rs:
            continue
        out[k] = dict(n_decisions=len(rs), top1=float(np.mean([r["top1"] for r in rs])), spearman=float(np.mean([r["rho"] for r in rs])), regret_deg=float(np.mean([r["regret"] for r in rs])),
                      regret_median=float(np.median([r["regret"] for r in rs])), pred_abs_err_deg=float(np.mean([r["pred_err"] for r in rs])),
                      frac_pred_gain_realised=float(np.mean([(r["gain_real"] >= 0.5 * r["gain_pred"]) for r in rs if r["gain_pred"] > 3])) if any(r["gain_pred"] > 3 for r in rs) else None)
    return out


if __name__ == "__main__":
    res = analyse(sys.argv[1:] or glob.glob("results/oplay24/eval_rank/*/*"))
    for k, v in sorted(res.items()):
        print(k, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in v.items()})
