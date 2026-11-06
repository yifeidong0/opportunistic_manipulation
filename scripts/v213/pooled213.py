"""Pooled paired estimate G0 - U (and G1 - U) over every seed in which both arms ran unchanged: the pre-registered seeds 1-3 (results/phase_2_13/play,
snapshot s1) and the confirmation seeds 21-22 (results/phase_2_13/conf, snapshot s2; G0 and U were re-run there only as matched controls for the
development variants and were never tuned). Seeds 11-12 (development) are excluded. -> results/phase_2_13/summary_pooled.json
  python scripts/v213/pooled213.py"""
import json
from pathlib import Path

import numpy as np

S1 = json.load(open("results/phase_2_13/summary.json")); S2 = json.load(open("results/phase_2_13/summary_conf.json"))


def boot(vals, n=4000, seed=0):
    v = np.asarray(vals, float); rng = np.random.default_rng(seed); b = [rng.choice(v, len(v)).mean() for _ in range(n)]; return [round(float(v.mean()), 3), round(float(np.percentile(b, 2.5)), 3), round(float(np.percentile(b, 97.5)), 3), len(v)]


def pairs(S, a, b):
    out = {}
    for k, v in S["sessions"].items():
        arm, seed, ctx = k.split("|")
        if arm == a and v["status"] == "COMPLETE":
            kb = f"{b}|{seed}|{ctx}"
            if kb in S["sessions"] and S["sessions"][kb]["status"] == "COMPLETE":
                out[(seed, ctx)] = (v, S["sessions"][kb])
    return out


res = {}
for a, b in (("G0", "U"), ("G2", "U"), ("G2n", "U"), ("G2", "G0"), ("G2n", "G0")):
    P = {}
    for S, tag in ((S1, "pre"), (S2, "conf")):
        if a in S["arms"] and b in S["arms"]:
            P.update({(tag,) + k: v for k, v in pairs(S, a, b).items()})
    if not P:
        continue
    row = dict(n=len(P), seeds=sorted({k[1] for k in P}), sources=sorted({k[0] for k in P}))
    for m in ("tool_tips", "fixture_tips", "nodes", "transitions", "onsets", "tippable_decisions"):
        d = [x[m] - y[m] for x, y in P.values()]; row[m] = boot(d); row[m + "_wins"] = [sum(z > 0 for z in d), sum(z == 0 for z in d), sum(z < 0 for z in d)]
    row["totals"] = {a: sum(x["tool_tips"] for x, y in P.values()), b: sum(y["tool_tips"] for x, y in P.values())}
    res[f"{a}-{b}"] = row
Path("results/phase_2_13/summary_pooled.json").write_text(json.dumps(res, indent=1)); print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk in ("n", "seeds", "tool_tips", "fixture_tips", "nodes", "transitions", "totals")} for k, v in res.items()}))
