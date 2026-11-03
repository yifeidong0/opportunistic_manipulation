"""Final tables of Phase 2.9 from eval.json files only: success, Wilson interval, cluster bootstrap by object and scene group, pairing with Phase 2.8, per goal, object, tool, fixture count. Partial panels print their denominators and are flagged.
  python scripts/v2/tables29.py [--out docs/cross_effector_wm_2_9/TABLES.json]"""
import argparse, glob, json, os
from collections import defaultdict
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("--out"); ap.add_argument("--boot", type=int, default=2000); a = ap.parse_args(); rng = np.random.default_rng(29); GOALS = ("yaw90", "yaw180", "reorient")
def wilson(k, n, z=1.96):
    if n == 0:
        return (None, None)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return (round(100 * (c - h), 1), round(100 * (c + h), 1))
def trials(pattern, cell=None):
    out = {}
    for f in glob.glob(pattern):
        P = f.split("/"); D = json.load(open(f))
        for t in D["trials"]:
            c = P[-2] if cell is None else None; key = (P[-3], P[-2], t["k"], t["goal"]) if cell is None else (P[-2], t["k"], t["goal"]); out[key] = t
    return out
def cost(T):
    return dict(wall_steps=round(float(np.mean([t["n_actions"] for t in T.values()])), 1) if T else None, plan_ms=round(1000 * float(np.mean([t["plan_time_s"] for t in T.values()])), 0) if T else None, decisions=round(float(np.mean([t["n_decisions"] or 0 for t in T.values()])), 1) if T else None)
def boot(rows, key_obj, val):
    """rows: list of records; resample objects, then scene groups inside each object."""
    by = defaultdict(lambda: defaultdict(list))
    for r in rows:
        by[key_obj(r)[0]][key_obj(r)[1]].append(val(r))
    O = list(by); S = []
    for _ in range(a.boot):
        x = []
        for o in rng.choice(len(O), len(O)):
            g = list(by[O[o]].values())
            for j in rng.choice(len(g), len(g)):
                x += g[j]
        S.append(np.mean(x))
    return [round(100 * float(np.percentile(S, q)), 1) for q in (2.5, 97.5)]
def summ(T, name, cl):
    V = {k: t for k, t in T.items() if not t["invalid_start"]}; n = len(V); k = sum(t["success30"] for t in V.values()); r = dict(method=name, n=n, k=k, rate=round(100 * k / max(n, 1), 1), wilson=wilson(k, n), held15=sum(t["success15"] for t in V.values()), invalid=len(T) - n, lost=sum(1 for t in V.values() if t["reason"] in ("cube_lost", "cube_flew")), unsafe=sum(1 for t in V.values() if t["reason"] == "unsafe_force"), peak_force_p95=round(float(np.percentile([t["peak_force"] for t in V.values()], 95)), 0) if V else None, **cost(V))
    for g in GOALS:
        S = [t for kk, t in V.items() if kk[-1] == g]; r[g] = [sum(t["success30"] for t in S), len(S)]
    if n:
        r["cluster95"] = boot(list(V.items()), lambda x: cl(x[0]), lambda x: float(x[1]["success30"]))
    return r
def pair(A, B, name, cl):
    K = sorted(k for k in set(A) & set(B) if not A[k]["invalid_start"] and not B[k]["invalid_start"]); rows = [(k, float(A[k]["success30"]) - float(B[k]["success30"])) for k in K]; d = float(np.mean([x[1] for x in rows])) if rows else 0.0; r = dict(compare=name, n=len(K), a=sum(A[k]["success30"] for k in K), b=sum(B[k]["success30"] for k in K), only_a=sum(A[k]["success30"] and not B[k]["success30"] for k in K), only_b=sum(B[k]["success30"] and not A[k]["success30"] for k in K), diff_points=round(100 * d, 1))
    if rows:
        r["cluster95"] = boot(rows, lambda x: cl(x[0]), lambda x: x[1])
    for g in GOALS:
        S = [k for k in K if k[-1] == g]; r[g] = [sum(A[k]["success30"] for k in S), sum(B[k]["success30"] for k in S), len(S)]
    return r
R = dict(A={}, B={}, C={}); clA = lambda k: (k[0], k[1]); P = json.load(open("docs/cross_effector_wm_2_9/PANELS.json"))["cells"]; clB = lambda k: (P[k[0]]["asset"], k[0].rsplit("_", 2)[0])
R28 = {s: trials(f"results/oplay28c/final/ours/{s}/*/*/eval.json") for s in ("test", "train")}; S28 = {s: trials(f"results/oplay28c/final/sim/{s}/*/*/eval.json") for s in ("test",)}
for s in ("test", "train"):
    R["A"].setdefault(s, {})["ours28"] = summ(R28[s], "ours28", clA)
    if s == "test":
        R["A"][s]["sim28"] = summ(S28[s], "sim28", clA)
    for m in ("ours29", "rm29", "w29", "o29", "rand29", "sim29"):
        T = trials(f"results/oplay29/final/A/{m}/{s}/*/*/eval.json")
        if T:
            R["A"][s][m] = summ(T, m, clA); R["A"][s][m]["cells"] = len(glob.glob(f"results/oplay29/final/A/{m}/{s}/*/*/eval.json")); R["A"][s][f"{m}_vs_28"] = pair(T, R28[s], f"{m} - ours28", clA)
    Tm = trials(f"results/oplay29/final/A/ours29/{s}/*/*/eval.json")
    if Tm:                                                                 # per object and per tool
        o = defaultdict(lambda: [0, 0, 0]); t_ = defaultdict(lambda: [0, 0, 0])
        for k, t in Tm.items():
            if not t["invalid_start"]:
                o[k[0]][0] += t["success30"]; o[k[0]][1] += 1; t_[k[1]][0] += t["success30"]; t_[k[1]][1] += 1
        for k, t in R28[s].items():
            if not t["invalid_start"]:
                o[k[0]][2] += t["success30"]; t_[k[1]][2] += t["success30"]
        R["A"][s]["per_object"] = {k: v for k, v in sorted(o.items())}; R["A"][s]["per_tool"] = {k: v for k, v in sorted(t_.items())}
for pn in ("B", "C"):
    M = {m: trials(f"results/oplay29/final/{pn}/{m}/*/eval.json", cell=True) for m in ("ours29", "ours28", "sim29")}; M = {m: {(k[0], k[1], k[2]): v for k, v in T.items()} for m, T in M.items()}
    for s in ("test", "train"):
        for m, T in M.items():
            for n in (None, 0, 1, 2, 3):
                X = {k: t for k, t in T.items() if P[k[0]]["split"] == s and (n is None or P[k[0]]["n"] == n)}
                if X:
                    R[pn].setdefault(s, {})[f"{m}_n{'all' if n is None else n}"] = summ(X, m, clB)
        for n in (None, 0, 1, 2, 3):
            f = lambda T: {k: t for k, t in T.items() if P[k[0]]["split"] == s and (n is None or P[k[0]]["n"] == n)}
            A_, B_ = f(M["ours29"]), f(M["ours28"])
            if A_ and B_:
                R[pn].setdefault(s, {})[f"pair_n{'all' if n is None else n}"] = pair(A_, B_, "ours29 - ours28", clB)
        Xs = {n: [t for k, t in M["ours29"].items() if P[k[0]]["split"] == s and P[k[0]]["n"] == n and not t["invalid_start"]] for n in range(4)}
        if all(Xs.values()):
            R[pn].setdefault(s, {})["ours29_equal_weight"] = round(100 * float(np.mean([np.mean([t["success30"] for t in Xs[n]]) for n in range(4)])), 1)
def show(d, ind=""):
    for k, v in d.items():
        if isinstance(v, dict) and "method" not in v and "compare" not in v:
            if k not in ("per_object", "per_tool"):
                print(ind + k); show(v, ind + "  ")
        else:
            print(ind + k, json.dumps(v))
show(R)
if a.out:
    t = a.out + ".tmp"; json.dump(R, open(t, "w"), indent=1, default=float); os.replace(t, a.out)
