"""Numbers for the final PHASE_2_10_RESULTS.md from the records (official matrix, legacy Panel A, no-fixture pairs, second seed, post-hoc runs).
Prints a JSON block of every quantity the report quotes, so the text and the records cannot disagree. python scripts/v210/report210.py > results/oplay210/report_numbers.json"""
import glob, json, sys
from pathlib import Path

sys.path.insert(0, "scripts/v210")
from summary import boot, load, wilson  # noqa: E402

M = json.loads(Path("docs/cross_effector_wm_2_10/MANIFEST_official.json").read_text()); CELL = {t["id"]: c for c in M["cells"].values() for t in c["trials"]}
R = {c: load("results/oplay210/eval", c, "official") for c in ("ours", "base29")}
nood = lambda i: int(CELL[i]["target"] == "test") + int(CELL[i]["tool"] == "test") + int(CELL[i]["fixtures"] == "ood")
G = {"ID": lambda i: nood(i) == 0, "OOD": lambda i: nood(i) > 0, "single OOD": lambda i: nood(i) == 1, "double OOD": lambda i: nood(i) == 2, "triple OOD": lambda i: nood(i) == 3,
     "no fixture": lambda i: CELL[i]["fixtures"] == "none", "ID fixtures": lambda i: CELL[i]["fixtures"] == "id", "OOD fixtures": lambda i: CELL[i]["fixtures"] == "ood",
     "test objects": lambda i: CELL[i]["target"] == "test", "test tools": lambda i: CELL[i]["tool"] == "test", "all": lambda i: True}


def rate(c, pred, fam=None):
    v = [r for i, r in R[c].items() if pred(i) and (fam is None or r["family"] == fam) and not r["invalid_start"]]; k = sum(r["success"] for r in v); n = len(v); lo, hi = wilson(k, n)
    inv = sum(1 for i, r in R[c].items() if pred(i) and (fam is None or r["family"] == fam) and r["invalid_start"])
    return dict(k=k, n=n, sr=round(k / n, 4) if n else None, wilson=[round(lo, 3), round(hi, 3)], invalid=inv, strict=sum(r["success_strict"] for r in v), free=sum(r["success_free"] for r in v))


def pair(pred, fam=None, a="ours", b="base29"):
    ids = [i for i in R[a] if i in R[b] and pred(i) and (fam is None or R[a][i]["family"] == fam) and not R[a][i]["invalid_start"] and not R[b][i]["invalid_start"]]
    P = [(R[a][i]["asset"], int(R[a][i]["success"]), int(R[b][i]["success"])) for i in ids]; est, ci = boot(P)
    return dict(n=len(ids), k_a=sum(p[1] for p in P), k_b=sum(p[2] for p in P), only_a=sum(p[1] > p[2] for p in P), only_b=sum(p[2] > p[1] for p in P), diff=round(est, 4), ci=[round(ci[0], 4), round(ci[1], 4)])


out = dict(files={c: len(v) for c, v in R.items()}, groups={}, rot_kind={}, nfix={})
for g, p in G.items():
    out["groups"][g] = {f or "all": dict(ours=rate("ours", p, f), base29=rate("base29", p, f), paired=pair(p, f)) for f in (None, "reorientation", "reposition", "repose")}
for f in ("reorientation", "repose"):
    for k in ("yaw90", "yaw180", "flip"):
        p = (lambda i, k=k: R["ours"].get(i, {}).get("rot_kind") == k); out["rot_kind"][f"{f}|{k}"] = dict(ours=rate("ours", p, f), base29=rate("base29", p, f), paired=pair(p, f))
for nf in (0, 1, 2):
    p = (lambda i, nf=nf: R["ours"].get(i, {}).get("n_fix") == nf); out["nfix"][nf] = dict(ours=rate("ours", p), base29=rate("base29", p), paired=pair(p))
# legacy Panel A: ours vs the Phase 2.9 frozen records on the same cells
L = {}
for sp in ("test", "train"):
    a = {}; b = {}
    for f in glob.glob(f"results/oplay210/legacyA/ours/{sp}/*/*/eval.json"):
        o, t = f.split("/")[-3:-1]
        for x in json.load(open(f))["trials"]:
            a[(o, t, x["k"], x["goal"])] = x
        g = Path(f"results/oplay29/final/A/ours29/{sp}/{o}/{t}/eval.json")
        if g.exists():
            for x in json.load(open(g))["trials"]:
                b[(o, t, x["k"], x["goal"])] = x
    va = [x for x in a.values() if not x["invalid_start"]]; ids = [k for k in a if k in b and not a[k]["invalid_start"] and not b[k]["invalid_start"]]
    P = [(k[0], int(a[k]["success30"]), int(b[k]["success30"])) for k in ids]; est, ci = boot(P)
    L[sp] = dict(ours=[sum(x["success30"] for x in va), len(va)], by_goal={gl: [sum(x["success30"] for x in va if x["goal"] == gl), sum(1 for x in va if x["goal"] == gl)] for gl in ("yaw90", "yaw180", "reorient")}, paired_vs_29=dict(n=len(ids), k_ours=sum(p[1] for p in P), k_29=sum(p[2] for p in P), only_ours=sum(p[1] > p[2] for p in P), only_29=sum(p[2] > p[1] for p in P), diff=round(est, 4), ci=[round(ci[0], 4), round(ci[1], 4)]))
out["legacy"] = L
# no-fixture pairs (official) and second seed (dev)
NF = load("results/oplay210/eval", "ours", "official_nofix")
if NF:
    P = [(R["ours"][i]["asset"], int(R["ours"][i]["success"]), int(NF[i + "_nf"]["success"])) for i in R["ours"] if i + "_nf" in NF and not R["ours"][i]["invalid_start"] and not NF[i + "_nf"]["invalid_start"]]; est, ci = boot(P)
    out["nofix"] = dict(n=len(P), with_fix=sum(p[1] for p in P), without=sum(p[2] for p in P), helped=sum(p[1] > p[2] for p in P), obstructed=sum(p[2] > p[1] for p in P), diff=round(est, 4), ci=[round(ci[0], 4), round(ci[1], 4)])
for c in ("ours", "base29"):
    S1 = load("results/oplay210/eval", c, "dev_s1"); S0 = load("results/oplay210/eval", "c5wtw" if c == "ours" else "base29", "dev")
    if S1:
        ids = [i for i in S1 if i in S0 and not S1[i]["invalid_start"] and not S0[i]["invalid_start"]]; out.setdefault("seed", {})[c] = dict(n=len(ids), seed0=sum(S0[i]["success"] for i in ids), seed1=sum(S1[i]["success"] for i in ids), changed=sum(S0[i]["success"] != S1[i]["success"] for i in ids))
for name, man, c in (("t400", "dev_t400", "ours"), ("k48", "dev", "ours_k48"), ("ours_dev_rerun", "dev", "ours")):
    X = load("results/oplay210/eval", c, man); B = load("results/oplay210/eval", "c5wtw", "dev")
    if X:
        ids = [i for i in X if i in B and not X[i]["invalid_start"] and not B[i]["invalid_start"]]; out.setdefault("posthoc", {})[name] = dict(n=len(ids), variant=sum(X[i]["success"] for i in ids), frozen_300=sum(B[i]["success"] for i in ids), identical=sum(X[i]["success"] == B[i]["success"] and X[i]["n_actions"] == B[i]["n_actions"] for i in ids))
print(json.dumps(out, indent=1))
