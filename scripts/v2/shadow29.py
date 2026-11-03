"""Oracle gap of a run with shadow labelling: at every decision all proposals were also simulated. For reorient trials: how often a proposal reached the goal, how often one tilted the object past 25 deg, by outcome of the trial and by tipping ratio.  python scripts/v2/shadow29.py results/oplay29/dev/sh"""
import glob, json, sys
import numpy as np
S = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json"))
def ratio(t):
    p = S["objects"][t["asset"]]["poses"][t["pose"]]; return 0.6 * p["height"] / max(p["margin_m"], 1e-3)
T = [t for f in glob.glob(sys.argv[1] + "/*/*/*/eval.json") for t in json.load(open(f))["trials"] if not t["invalid_start"]]; R = {}
for t in T:
    sh = t["stats"].get("shadow") or []; v = [min(d["best"]) < 30 for d in sh]; e = [min(d["end"]) < 30 for d in sh]; tip = [min(d["end"]) < d["th"] - 25 for d in sh]; b = "<1.2" if ratio(t) < 1.2 else "1.2-2" if ratio(t) < 2 else ">2"; k = (b, "ok" if t["success30"] else "fail"); r = R.setdefault(k, dict(trials=0, decisions=0, any_passes_goal=0, any_ends_at_goal=0, any_gains_25=0, trials_with_end=0, trials_with_gain=0)); r["trials"] += 1; r["decisions"] += len(sh); r["any_passes_goal"] += sum(v); r["any_ends_at_goal"] += sum(e); r["any_gains_25"] += sum(tip); r["trials_with_end"] += int(any(e)); r["trials_with_gain"] += int(any(tip)); r["viable"] = r.get("viable", 0) + sum(e); r["pick_hits"] = r.get("pick_hits", 0) + sum(1 for d, x in zip(sh, e) if x and d["end"][int(np.argmin(d["J"]))] < 30); r["mean_rand_hit"] = r.get("mean_rand_hit", 0.0) + sum(float(np.mean(np.array(d["end"]) < 30)) for d, x in zip(sh, e) if x)
for k in sorted(R):
    print(k, R[k])
