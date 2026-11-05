"""E1 / E3 analysis -> results/phase_2_12/e1_summary.json. Units: a state (cluster) and its candidates. Only states whose B (and, for paired
statistics, S) branch files are complete are counted; the number of states is always reported.
  funnel        proposed -> instantiated -> IK-feasible (= executed) -> contacted -> realised target mode -> settled effect, per tool role
  ranking       for target modes tip / fixture / pivot / slide: P@1, P@2 of each ranker applied to the executed B candidates of the state (same feasible
                set for every ranker) and end-to-end (ranker applied to all 150 proposals; an infeasible pick counts as a miss); AP and AUC per state
                where both classes occur; oracle coverage = the state has at least one executed B candidate realising the mode
  transfer      candidates executed with both S and B: realised-mode confusion S x B, agreement, P(B mode = m | S mode = m)
  flipping      tip onset vs settled support-face change, by ranker top-2 and in the whole executed pool; peak force and ticks above 45 N
Cluster bootstrap over states (2,000 resamples) for the main contrasts.
  python scripts/v212/e1_analyze212.py"""
import json
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.stats import rankdata

E1 = Path("results/phase_2_12/e1"); D = json.load(open("results/phase_2_12/DESIGN_212.json")); MODES = ["no contact", "none", "slide", "pivot", "fixture", "tip"]; TARGETS = ["tip", "fixture", "pivot", "slide"]
RANKERS = ["atlas", "shuffled", "library", "random"]


def load(sid, role):
    f = E1 / sid / f"branches_{role}.json"
    if not f.exists():
        return None
    b = json.loads(f.read_text()); return b if b.get("complete") else None


def ap_auc(y, s):
    y = np.asarray(y, bool); s = np.asarray(s, float)
    if y.all() or not y.any():
        return None, None
    r = rankdata(s); n1 = y.sum(); n0 = len(y) - n1; auc = (r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)
    o = np.argsort(-s); yy = y[o]; prec = np.cumsum(yy) / np.arange(1, len(yy) + 1); ap = float((prec * yy).sum() / n1)
    return ap, float(auc)


def scores(P, ranker, m):
    j = P["modes"].index(m) if m in P["modes"] else None
    if ranker == "atlas":
        return np.asarray(P["p_atlas"])[:, j]
    if ranker == "shuffled":
        return np.asarray(P["p_shuffled"])[:, j]
    if ranker == "library":
        return np.asarray(P["library"], float)
    return -np.argsort(np.asarray(P["random_order"])).astype(float)          # earlier in the random order = higher score


def boot(vals, n=2000, seed=0):
    v = np.asarray([x for x in vals if x is not None], float)
    if len(v) < 2:
        return None
    rng = np.random.default_rng(seed); b = [rng.choice(v, len(v)).mean() for _ in range(n)]; return [round(float(v.mean()), 3), round(float(np.percentile(b, 2.5)), 3), round(float(np.percentile(b, 97.5)), 3), len(v)]


def main():
    out = dict(states=[], n_states_B=0, n_states_pair=0); fun = {r: Counter() for r in ("B", "S")}; rank = {m: {r: dict(p1=[], p2=[], e2e2=[], ap=[], auc=[]) for r in RANKERS} for m in TARGETS}
    cover = {m: [] for m in TARGETS}; base = {m: [] for m in TARGETS}; conf = Counter(); cond = {m: [0, 0] for m in TARGETS}; flip = dict(B=Counter(), S=Counter()); force = dict(B=[], S=[])
    for st in D["states"]:
        sid = st["sid"]; pf = E1 / sid / "pool.json"; Bb = load(sid, "B")
        if not pf.exists() or Bb is None:
            continue
        P = json.loads(pf.read_text()); Sb = load(sid, "S"); out["n_states_B"] += 1; out["n_states_pair"] += Sb is not None; srec = dict(sid=sid, fixture=st["fixture"], asset=st["asset"], tool_b=st["tool_b"])
        for role, bb in (("B", Bb), ("S", Sb)):
            if bb is None:
                continue
            br = bb["branches"]; ex = [b for b in br if b["stage"] == "executed"]
            fun[role].update(proposed=len(br), instantiated=sum(b["stage"] != "instantiate" for b in br), feasible=len(ex), contacted=sum(b["contact"] for b in ex), tip_onset=sum(b["tip_onset"] for b in ex),
                             face_change=sum(b["face_change"] for b in ex), fixture_contact=sum(b["fixture_contact"] for b in ex), **{f"mode_{m}": sum(b["mode"] == m for b in ex) for m in MODES})
            flip[role].update(onset=sum(b["tip_onset"] for b in ex), settled=sum(b["face_change"] for b in ex), onset_not_settled=sum(b["tip_onset"] and not b["face_change"] for b in ex), executed=len(ex))
            force[role] += [b["peak_force"] for b in ex if b["contact"]]
            srec[f"{role}_executed"] = len(ex); srec[f"{role}_modes"] = dict(Counter(b["mode"] for b in ex))
        exB = [b for b in Bb["branches"] if b["stage"] == "executed"]; idx = np.array([b["j"] for b in exB], int)
        for m in TARGETS:
            if m == "fixture" and st["fixture"] == "none":
                continue
            y = np.array([b["mode"] == m for b in exB], bool); cover[m].append(float(y.any())); base[m].append(float(y.mean()) if len(y) else None)
            for r in RANKERS:
                s_all = scores(P, r, m); s = s_all[idx] if len(idx) else np.zeros(0); o = np.argsort(-s)
                rank[m][r]["p1"].append(float(y[o[:1]].mean()) if len(o) else None); rank[m][r]["p2"].append(float(y[o[:2]].mean()) if len(o) >= 2 else None)
                top2 = np.argsort(-s_all)[:2]; real = {b["j"]: (b["stage"] == "executed" and b["mode"] == m) for b in Bb["branches"]}; rank[m][r]["e2e2"].append(float(np.mean([real.get(int(j), False) for j in top2])))
                ap, auc = ap_auc(y, s) if len(y) else (None, None); rank[m][r]["ap"].append(ap); rank[m][r]["auc"].append(auc)
        if Sb is not None:
            S = {b["j"]: b for b in Sb["branches"] if b["stage"] == "executed"}
            for b in exB:
                if b["j"] in S:
                    ms, mb = S[b["j"]]["mode"], b["mode"]; conf[(ms, mb)] += 1
                    if ms in cond:
                        cond[ms][1] += 1; cond[ms][0] += mb == ms
            srec["pair_both_executed"] = sum(1 for b in exB if b["j"] in S); srec["S_only"] = sum(1 for j in S if j not in set(idx.tolist())); srec["B_only"] = sum(1 for b in exB if b["j"] not in S)
        out["states"].append(srec)
    out["funnel"] = {r: dict(c) for r, c in fun.items()}
    out["ranking"] = {m: {r: {k: boot(v) for k, v in d.items()} for r, d in rr.items()} for m, rr in rank.items()}
    out["oracle_coverage"] = {m: boot(v) for m, v in cover.items()}; out["base_rate"] = {m: boot(v) for m, v in base.items()}
    out["confusion_S_by_B"] = {f"{a}|{b}": n for (a, b), n in sorted(conf.items())}; out["transfer_given_S"] = {m: dict(k=v[0], n=v[1]) for m, v in cond.items()}
    out["agreement"] = dict(k=sum(n for (a, b), n in conf.items() if a == b), n=sum(conf.values()))
    out["flipping"] = {r: dict(c) for r, c in flip.items()}; out["peak_force_median"] = {r: (float(np.median(v)) if v else None) for r, v in force.items()}
    f = Path("results/phase_2_12/e1_summary.json"); f.write_text(json.dumps(out, indent=1)); print(json.dumps({k: out[k] for k in ("n_states_B", "n_states_pair", "funnel", "oracle_coverage", "agreement", "transfer_given_S", "flipping")}))
    for m in TARGETS:
        print(m, {r: (out["ranking"][m][r]["p2"], out["ranking"][m][r]["auc"]) for r in RANKERS})


if __name__ == "__main__":
    main()
