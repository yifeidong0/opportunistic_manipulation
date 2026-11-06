"""Post-hoc (2026-11-06) cold-start view of transfer: in a new context the own graph is empty, so mapped source edges (G1) can only matter early.
From summary.json: per (seed, context != anchor) paired G1 - G0 and G1 - G1s differences of the distinct-node count at 5 / 10 / 20 / 50 % of the
charged budget, the tick of the first tool-induced face change (censored at the budget) and whether a face change happened at all, with a
bootstrap over pairs. -> results/phase_2_13/coldstart.json
  python scripts/v213/coldstart213.py"""
import json
from pathlib import Path

import numpy as np

S = json.load(open("results/phase_2_13/summary.json")); D = json.load(open("results/phase_2_13/DESIGN_213.json"))


def boot(v, n=4000, seed=0):
    v = np.asarray([x for x in v if x is not None], float)
    if len(v) < 2:
        return None
    rng = np.random.default_rng(seed); b = [rng.choice(v, len(v)).mean() for _ in range(n)]; return [round(float(v.mean()), 3), round(float(np.percentile(b, 2.5)), 3), round(float(np.percentile(b, 97.5)), 3), len(v)]


def main():
    ses = S["sessions"]; cur = S["curves"]; out = {}
    for a, b in (("G1", "G0"), ("G1", "G1s"), ("G1s", "G0"), ("G0", "U"), ("S", "U")):
        keys = [k for k in ses if k.startswith(a + "|") and k.split("|")[2] != "A-1-i" and ses[k]["status"] == "COMPLETE" and ("|".join([b] + k.split("|")[1:]) in ses) and ses["|".join([b] + k.split("|")[1:])]["status"] == "COMPLETE"]
        row = dict(n=len(keys))
        for frac, idx in (("5%", 0), ("10%", 1), ("20%", 3), ("50%", 9)):
            row[f"nodes@{frac}"] = boot([cur[k]["nodes"][idx] - cur["|".join([b] + k.split("|")[1:])]["nodes"][idx] for k in keys])
            row[f"trans@{frac}"] = boot([cur[k]["trans"][idx] - cur["|".join([b] + k.split("|")[1:])]["trans"][idx] for k in keys])
        ft = lambda k: (ses[k]["first_tool_tip"] if ses[k]["first_tool_tip"] is not None else ses[k]["budget"])
        row["first_tip_ticks"] = boot([ft(k) - ft("|".join([b] + k.split("|")[1:])) for k in keys]); row["any_tip"] = boot([float(ses[k]["tool_tips"] > 0) - float(ses["|".join([b] + k.split("|")[1:])]["tool_tips"] > 0) for k in keys])
        row["any_tip_rate"] = [round(float(np.mean([ses[k]["tool_tips"] > 0 for k in keys])), 3), round(float(np.mean([ses["|".join([b] + k.split("|")[1:])]["tool_tips"] > 0 for k in keys])), 3)]
        out[f"{a}-{b}"] = row
    Path("results/phase_2_13/coldstart.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        print(k, json.dumps(v))


if __name__ == "__main__":
    main()
