"""Phase 2.14 MPC analysis -> results/phase_2_14/mpc_summary.json. Per controller: requested / recorded / valid / invalid trials with reasons and
success counts; success by stratum (yaw, face, reposition, repose), start class (flat / tippable), role (primary / OOD tool / OOD object), graph
funnel (graph candidates executed per decision). Paired contrasts between controllers over the trials both ran validly: mean difference with a
cluster bootstrap by (context, seed) over 4,000 resamples, paired discordant counts (b = A succeeded only, c = B succeeded only) and the exact
binomial (McNemar) two-sided p-value. Timings (plan ms, wall s) per controller.
  python scripts/v214/mpc_analyze214.py --pairs M_G0c-M_U M_Gg-M_U M_Gg-M_G0c M_G0c-M_none M_G0c-M_G0c_shuf M_cacheG0c_wmU-M_U M_cacheGg_wmG0c-M_G0c M_none-M_c5w"""
import argparse, glob, json
from math import comb
from pathlib import Path

import numpy as np

ap = argparse.ArgumentParser(); ap.add_argument("--pairs", nargs="+", default=["M_G0c-M_U", "M_Gg-M_U", "M_Gg-M_G0c", "M_G0c-M_none", "M_G0c-M_G0c_shuf", "M_cacheG0c_wmU-M_U", "M_cacheGg_wmG0c-M_G0c", "M_none-M_c5w", "M_cacheG0c_wmU-M_G0c", "M_Gg-M_r1m3h", "M_G0c-M_r1m3h", "M_U-M_r1m3h", "M_r1m3h-M_c5w"]); ap.add_argument("--out", default="results/phase_2_14/mpc_summary.json"); ap.add_argument("--pool", action="store_true", help="pool planner seeds: records of <ctrl> and <ctrl>_s1 are joined under <ctrl>, keyed by trial@seed, clustered by context"); a = ap.parse_args()
M = json.load(open("docs/cross_effector_wm_2_14/MANIFEST_214.json")); T = {t["id"]: t for c in M["cells"].values() for t in c["trials"]}; R = Path("results/phase_2_14/mpc")


def mcnemar(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c); p = sum(comb(n, i) for i in range(k + 1)) / 2 ** n; return min(1.0, 2 * p)


def boot(d, groups, n=4000, seed=0):
    d = np.asarray(d, float); g = np.asarray(groups); ug = sorted(set(g)); rng = np.random.default_rng(seed); idx = {x: np.where(g == x)[0] for x in ug}; b = []
    for _ in range(n):
        pick = rng.choice(len(ug), len(ug)); b.append(np.concatenate([d[idx[ug[i]]] for i in pick]).mean())
    return [round(float(d.mean()), 4), round(float(np.percentile(b, 2.5)), 4), round(float(np.percentile(b, 97.5)), 4), len(d)]


def strata(t):
    s = ["all", t["family"] if t["family"] != "reorientation" else t.get("stratum"), t.get("start_class"), "primary" if t["role"] == "primary" else "ood", t["role"]]
    if t.get("stratum") == "face" or t["family"] == "repose":
        s.append("face_repose")
    return [x for x in s if x]


def main():
    recs = {}; ctrls = sorted(p.name for p in R.glob("M_*") if p.is_dir() and (not a.pool or not p.name.endswith("_s1")))
    for c in ctrls:
        recs[c] = {Path(f).stem: json.loads(Path(f).read_text()) for f in glob.glob(str(R / c / "*.json"))}
        if a.pool and (R / (c + "_s1")).is_dir():
            recs[c].update({Path(f).stem + "@s1": json.loads(Path(f).read_text()) for f in glob.glob(str(R / (c + "_s1") / "*.json"))})
    T.update({k + "@s1": T[k] for k in list(T)})                            # pooled keys map to the same manifest trial
    out = dict(n_manifest=len(M["cells"]) and sum(len(c["trials"]) for c in M["cells"].values()), pooled_seeds=bool(a.pool), controllers={}, by_stratum={}, paired={}, timing={})
    for c in ctrls:
        rr = recs[c]; valid = {i: r for i, r in rr.items() if not r["invalid_start"]}; reasons = {}
        for r in rr.values():
            if r["invalid_start"]:
                k = "invalid_start"; reasons[k] = reasons.get(k, 0) + 1
            elif r.get("reason"):
                reasons[r["reason"]] = reasons.get(r["reason"], 0) + 1
        out["controllers"][c] = dict(requested=out["n_manifest"] * (2 if a.pool else 1), recorded=len(rr), valid=len(valid), invalid=len(rr) - len(valid), success=sum(r["success"] for r in valid.values()), rate=round(sum(r["success"] for r in valid.values()) / max(len(valid), 1), 4), reasons=reasons,
                                     graph_exec=sum(r["funnel"]["executed_graph"] for r in rr.values()), decisions=sum(r["funnel"]["decisions"] for r in rr.values()), graph_replaced=sum((r["funnel"].get("graph_replaced") or 0) for r in rr.values()))
        out["timing"][c] = dict(plan_ms_mean=round(float(np.mean([r["plan_ms"] for r in rr.values()])), 1) if rr else None, wall_s_mean=round(float(np.mean([r["wall_s"] for r in rr.values()])), 1) if rr else None)
        for i, r in valid.items():
            for s in strata(T[i]):
                d = out["by_stratum"].setdefault(s, {}).setdefault(c, dict(n=0, k=0)); d["n"] += 1; d["k"] += int(r["success"])
    for s in out["by_stratum"]:
        for c in out["by_stratum"][s]:
            d = out["by_stratum"][s][c]; d["rate"] = round(d["k"] / max(d["n"], 1), 4)
    for name in a.pairs:
        x, y = name.split("-")
        if x not in recs or y not in recs:
            continue
        ids = [i for i in recs[x] if i in recs[y] and not recs[x][i]["invalid_start"] and not recs[y][i]["invalid_start"]]; row = dict(n=len(ids))
        for s in ("all", "yaw", "face", "reposition", "repose", "face_repose", "flat", "tippable", "primary", "ood"):
            sel = [i for i in ids if s in strata(T[i])]
            if len(sel) < 2:
                continue
            d = [float(recs[x][i]["success"]) - float(recs[y][i]["success"]) for i in sel]; b = sum(recs[x][i]["success"] and not recs[y][i]["success"] for i in sel); c_ = sum(recs[y][i]["success"] and not recs[x][i]["success"] for i in sel)
            row[s] = dict(delta_pp=boot([100 * v for v in d], [T[i]["ctx"] for i in sel]), discordant=[b, c_], mcnemar_p=round(mcnemar(b, c_), 4), rates=[round(float(np.mean([recs[x][i]["success"] for i in sel])), 4), round(float(np.mean([recs[y][i]["success"] for i in sel])), 4)], n=len(sel))
        out["paired"][name] = row
    Path(a.out).write_text(json.dumps(out, indent=1)); print(json.dumps(dict(controllers={c: {k: v[k] for k in ("recorded", "valid", "success", "rate")} for c, v in out["controllers"].items()}, paired={k: {s: (v[s]["delta_pp"], v[s]["discordant"], v[s]["mcnemar_p"]) for s in ("all", "face_repose", "flat", "tippable", "ood") if s in v} for k, v in out["paired"].items()})))


if __name__ == "__main__":
    main()
