"""Summary of v2 development runs: python scripts/v2/devsum.py name1 name2 ...  Training objects and exposed objects apart; paired on the trials all named runs finished."""
import collections, glob, json, sys
def load(r):
    D = {}
    for f in glob.glob(f"results/oplay28b/dev/{r}/*/*/*/eval.json"):
        p = f.split("/")
        for x in json.load(open(f))["trials"]:
            if not x["invalid_start"]:
                D[(p[-4], p[-3], p[-2], x["goal"], x["k"])] = x
    return D
R = {r: load(r) for r in sys.argv[1:]}; com = set.intersection(*[set(v) for v in R.values()]) if R else set(); print("paired trials", len(com))
for r, D in R.items():
    for lab, K in (("all finished", set(D)), ("paired", com)):
        G = collections.Counter(); N = collections.Counter(); H = 0; L = 0
        for k in K:
            x = D[k]; s = bool(x["success30"]); G[(k[0], k[3])] += s; N[(k[0], k[3])] += 1; H += s and x["th_final_deg"] <= 30; L += x["reason"] == "cube_lost"
        tr = sum(v for k, v in G.items() if k[0] == "train"); ntr = sum(v for k, v in N.items() if k[0] == "train"); ex = sum(v for k, v in G.items() if k[0] == "exposed"); nex = sum(v for k, v in N.items() if k[0] == "exposed")
        print(f"{r:14s} {lab:13s} train {tr}/{ntr} ({100 * tr / max(1, ntr):.0f} %) exposed {ex}/{nex} ({100 * ex / max(1, nex):.0f} %) held {H} lost {L}", {g: f"{G[('train', g)]}/{N[('train', g)]}" for g in ("yaw90", "yaw180", "reorient")})
