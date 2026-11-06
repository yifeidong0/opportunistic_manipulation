"""Post-hoc pooled estimate for the iteration arms over every seed set in which they ran under identical conditions (snapshot s3, 300-s scene cap):
round 1 (seeds 11-12, development) + confirmation (seeds 31-33, untouched). Paired by (context, seed), cluster bootstrap. The confirmation alone is
the clean evidence; this pooled line is reported for precision and labelled post hoc. -> results/phase_2_13/summary_pooled_iter.json
  python scripts/v213/pooled_iter213.py"""
import json
from pathlib import Path

import numpy as np


def boot(v, n=4000, seed=0):
    v = np.asarray(v, float); rng = np.random.default_rng(seed); b = [rng.choice(v, len(v)).mean() for _ in range(n)]
    return [round(float(v.mean()), 3), round(float(np.percentile(b, 2.5)), 3), round(float(np.percentile(b, 97.5)), 3), len(v)]


def main():
    S = {}
    for name, f in (("iter", "results/phase_2_13/summary_iter.json"), ("conf2", "results/phase_2_13/summary_conf2.json")):
        X = json.loads(Path(f).read_text())
        for k, v in X["sessions"].items():
            if v["status"] == "COMPLETE":
                S[(name,) + tuple(k.split("|"))] = v
    out = {}
    for a, b in (("G0c", "U"), ("G0", "U"), ("G0c", "G0"), ("GS", "U"), ("GS", "G0")):
        ks = [k for k in S if k[1] == b and (k[0], a) + k[2:] in S]; row = dict(n=len(ks), seeds=sorted({k[2] for k in ks}), sets=sorted({k[0] for k in ks}))
        for m in ("nodes", "transitions", "tool_tips", "fixture_tips", "onsets", "auc_nodes"):
            d = [S[(k[0], a) + k[2:]][m] - S[k][m] for k in ks]; row[m] = boot(d); row[m + "_wins"] = [sum(x > 0 for x in d), sum(x == 0 for x in d), sum(x < 0 for x in d)]
        row["totals"] = {m: [sum(S[(k[0], a) + k[2:]][m] for k in ks), sum(S[k][m] for k in ks)] for m in ("nodes", "tool_tips", "fixture_tips")}
        out[f"{a}-{b}"] = row
    Path("results/phase_2_13/summary_pooled_iter.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        print(k, "n", v["n"], "nodes", v["nodes"], "tips", v["tool_tips"], v["tool_tips_wins"], "fix", v["fixture_tips"], "totals", v["totals"])


if __name__ == "__main__":
    main()
