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
from scipy.spatial.transform import Rotation as Rot
from scipy.stats import rankdata

E1 = Path("results/phase_2_12/e1"); D = json.load(open("results/phase_2_12/DESIGN_212.json")); MODES = ["no contact", "none", "slide", "pivot", "fixture", "tip"]; TARGETS = ["tip", "fixture", "pivot", "slide"]
RANKERS = ["atlas", "shuffled", "library", "random"]


def load(sid, role):
    f = E1 / sid / f"branches_{role}.json"
    if not f.exists():
        return None
    b = json.loads(f.read_text()); return b if b.get("complete") else None


def face(th):
    v = np.asarray(th.get("s", [0, 0, 0]), float); i = int(np.argmax(np.abs(v))); return f"{'+-'[int(v[i] < 0)]}{'xyz'[i]}"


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
    calib = {r: [] for r in ("atlas", "shuffled")}; fail = {r: Counter() for r in RANKERS}; e2e_stage = {r: Counter() for r in RANKERS}
    faces = {}; dist = dict(S=[], B=[], SB=[]); inst = {r: Counter() for r in ("S", "B")}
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
                if m == "tip":                                                   # E3 failure typing: what the top-2 tip picks did, among executed and end to end
                    fail[r].update(exB[int(i)]["mode"] for i in o[:2]); byj = {b["j"]: b for b in Bb["branches"]}
                    e2e_stage[r].update((byj[int(j)]["stage"] if byj[int(j)]["stage"] != "executed" else byj[int(j)]["mode"]) for j in top2)
                    if r in calib:
                        calib[r] += [(float(s[i]), bool(y[i])) for i in range(len(y))]
        pt = np.asarray(P["p_atlas"])[:, P["modes"].index("tip")]; th = P["thetas"]; first = {}
        for b in exB:                                                            # contact-location table: object face of the intended contact, atlas p(tip), outcome
            f = face(th[b["j"]]); c = faces.setdefault(f, dict(n=0, p_tip=0.0, tip=0, fixture=0, slide=0, none=0, no_contact=0)); c["n"] += 1; c["p_tip"] += float(pt[b["j"]]); c[b["mode"].replace(" ", "_") if b["mode"] in ("tip", "fixture", "slide", "none", "no contact") else "none"] += 1
        for role, bb in (("B", Bb), ("S", Sb)):                                 # intended (sampled) contact point vs where the tool first touched, both in the object frame
            if bb is None or not (E1 / sid / f"traj_{role}.npz").exists():
                continue
            z = np.load(E1 / sid / f"traj_{role}.npz"); first[role] = {}
            for b in bb["branches"]:
                if b["stage"] != "executed" or not b["contact"] or f"{b['j']}/F_robot" not in z.files:
                    continue
                F = z[f"{b['j']}/F_robot"]; k = np.flatnonzero(np.nan_to_num(F[:, 0]) > 0.5)
                if not len(k):
                    continue
                k = int(k[0]); q = z[f"{b['j']}/q"][k]; x = Rot.from_quat([q[1], q[2], q[3], q[0]]).inv().apply(F[k, 4:7] - z[f"{b['j']}/p"][k]); first[role][b["j"]] = x
                dist[role].append(float(np.linalg.norm(x - np.asarray(th[b["j"]]["s"], float))))
            inst[role].update(proposed=len(bb["branches"]), instantiated=sum(b["stage"] != "instantiate" for b in bb["branches"]), feasible=sum(b["stage"] == "executed" for b in bb["branches"]))
        if "S" in first and "B" in first:
            dist["SB"] += [float(np.linalg.norm(first["S"][j] - first["B"][j])) for j in first["S"] if j in first["B"]]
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
    out["ranking_supported"] = {m: {r: {k: boot([x for x, c in zip(d[k], cover[m]) if c]) for k in ("p1", "p2", "e2e2")} for r, d in rr.items()} for m, rr in rank.items()}   # only states where the pool can realise the mode at all
    out["oracle_coverage"] = {m: boot(v) for m, v in cover.items()}; out["base_rate"] = {m: boot(v) for m, v in base.items()}
    out["confusion_S_by_B"] = {f"{a}|{b}": n for (a, b), n in sorted(conf.items())}; out["transfer_given_S"] = {m: dict(k=v[0], n=v[1]) for m, v in cond.items()}
    out["agreement"] = dict(k=sum(n for (a, b), n in conf.items() if a == b), n=sum(conf.values()))
    def cal(v):
        if not v:
            return None
        v = sorted(v); q = np.array_split(np.arange(len(v)), 5); return [dict(p_lo=round(v[i[0]][0], 3), p_hi=round(v[i[-1]][0], 3), n=len(i), tip=int(sum(v[k][1] for k in i))) for i in q if len(i)]
    out["tip_calibration"] = {r: cal(v) for r, v in calib.items()}; out["tip_top2_realised"] = {r: dict(c) for r, c in fail.items()}; out["tip_top2_end_to_end"] = {r: dict(c) for r, c in e2e_stage.items()}
    out["flipping"] = {r: dict(c) for r, c in flip.items()}
    out["faces"] = {f: dict(c, p_tip=round(c["p_tip"] / max(c["n"], 1), 3)) for f, c in sorted(faces.items())}
    out["contact_offset_m"] = {r: (dict(n=len(v), median=round(float(np.median(v)), 4), p75=round(float(np.percentile(v, 75)), 4)) if v else None) for r, v in dist.items()}; out["peak_force_median"] = {r: (float(np.median(v)) if v else None) for r, v in force.items()}
    f = Path("results/phase_2_12/e1_summary.json"); f.write_text(json.dumps(out, indent=1)); print(json.dumps({k: out[k] for k in ("n_states_B", "n_states_pair", "funnel", "oracle_coverage", "agreement", "transfer_given_S", "flipping")}))
    for m in TARGETS:
        print(m, {r: (out["ranking"][m][r]["p2"], out["ranking"][m][r]["auc"]) for r in RANKERS})


if __name__ == "__main__":
    main()
