"""Failure taxonomy of a v2 dev run against simulator ranking on the same trials: proposal coverage (simulator also fails), ranking or prediction (simulator succeeds), with execution markers read from the primitive log.  python scripts/v2/taxonomy.py <run> [oracle run]"""
import collections, glob, json, sys
import numpy as np
def load(r):
    D = {}
    for f in glob.glob(f"results/oplay28b/dev/{r}/*/*/*/eval.json") + glob.glob(f"results/oplay28b/final/{r}/*/*/*/eval.json"):
        p = f.split("/")
        for x in json.load(open(f))["trials"]:
            if not x["invalid_start"]:
                D[(p[-4], p[-3], p[-2], x["goal"], x["k"])] = x
    return D
r = sys.argv[1]; o = sys.argv[2] if len(sys.argv) > 2 else "o1"; A = load(r); B = load(o); K = sorted(set(A) & set(B)); C = collections.Counter(); T = collections.Counter(); O = collections.Counter()
def tags(x):
    L = x["stats"].get("log", []); n = max(1, len(L)); pre = sum(e[1] == "stalled" and e[3] <= e[5] for e in L); t = []
    if x["reason"] == "cube_lost": t.append("lost")
    if x["reason"] == "tcp_out_of_workspace": t.append("workspace")
    if pre / n > 0.4: t.append("stall before contact")
    if x["contact_ticks"] < 10: t.append("little contact")
    if x["th_best_deg"] <= 30: t.append("touched goal, not held 3 ticks")
    elif x["th_best_deg"] <= 45: t.append("near, out of time")
    elif x["th_final_deg"] > x["th0_deg"] - 5: t.append("no progress")
    else: t.append("partial progress")
    return t
for k in K:
    a, b = bool(A[k]["success30"]), bool(B[k]["success30"]); c = "both ok" if a and b else "only ours" if a else "only simulator (ranking)" if b else "neither (proposals or physics)"; C[(k[3], c)] += 1
    if not a:
        O[k[1][:20]] += 1
        for t in tags(A[k]):
            T[(c.split(" ")[0], k[3], t)] += 1
print(r, "against", o, len(K), "trials"); [print("  ", k, v) for k, v in sorted(C.items())]; print(" failures by tag"); [print("  ", k, v) for k, v in sorted(T.items())]; print(" objects", O.most_common(14))
