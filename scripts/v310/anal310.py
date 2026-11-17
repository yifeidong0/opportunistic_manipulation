"""Phase 3.10 analysis -> results/phase_3_10/analysis/summary310.json (atomic). Reads only records on disk; every number carries its denominator
and status (FINAL when every expected record exists, else PARTIAL n / N).
  * per arm and panel: settled successes, object loss (reason cube_lost), failure reasons, mean wall time, route use;
  * paired contrasts vs anchor310 on the common valid trials: wins / losses, exact two-sided McNemar; oracle gap closure on face trials;
  * CF310: roots, groups, rows, charged ticks, test-retest label noise; Gate B table if present.
  python3 scripts/v310/anal310.py"""
import json, os, sys
from math import comb
from pathlib import Path

import numpy as np

D = Path("docs/cross_effector_wm_3_10"); EV = Path("results/phase_3_10/eval"); OUT = Path("results/phase_3_10/analysis/summary310.json")
rd = lambda f: [l.strip() for l in open(D / f) if l.strip()] if (D / f).exists() else []
T = {}
for f in ("MANIFEST_310_full.json", "MANIFEST_310_devface.json", "MANIFEST_310_freshface.json", "MANIFEST_310_edgedev.json", "MANIFEST_310_edgefresh.json"):
    if (D / f).exists():
        for t in json.loads((D / f).read_text())["trials"]:
            T[t["id"]] = t
FACE = sorted(i for i in rd("DEV310_ids.txt") if T[i].get("stratum") == "face") + rd("DEVFACE310_ids.txt"); NONFACE = sorted(i for i in rd("DEV310_ids.txt") if T[i].get("stratum") != "face"); HOLD = rd("HOLD310_ids.txt")
HOLD_FACE = [i for i in HOLD if T[i].get("stratum") == "face"]; FRESH = rd("FRESHFACE310_ids.txt"); EDGEDEV = rd("EDGEDEV310_ids.txt"); EDGEFRESH = rd("EDGEFRESH310_ids.txt")
PANELS = {"dev_face": ("dev", FACE), "dev_nonface": ("dev", NONFACE), "dev_all": ("dev", FACE + NONFACE), "hold_s0": ("hold", HOLD), "hold_s1": ("hold_s1", HOLD), "hold_face_s0": ("hold", HOLD_FACE), "hold_face_s1": ("hold_s1", HOLD_FACE), "fresh_s0": ("fresh", FRESH), "fresh_s1": ("fresh_s1", FRESH), "edge_dev": ("edge_dev", EDGEDEV), "edge_fresh": ("edge_fresh", EDGEFRESH)}


def mcnemar(w, l):
    n = w + l; return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(w, l) + 1)) / 2 ** n)


def load(sd, c, ids):
    out = {}
    for i in ids:
        f = EV / sd / c / f"{i}.json"
        if f.exists():
            try:
                out[i] = json.loads(f.read_text())
            except Exception:
                pass
    return out


def valid(r):
    return r is not None and not r.get("invalid_start") and r.get("init_status", "ok") == "ok"


def taxonomy(R, ids):
    """Phase 3.6 failure classes (scripts/v36/failures36.classify) over the valid records: lost, workspace stop, unsafe force, timeout with no
    contact, no progress (best combined error >= 0.9 x initial), partial progress, near miss (final < 15 deg and < 3 cm, hold never met)."""
    sys.path.insert(0, "scripts/v36"); from failures36 import classify
    c = {}
    for i in ids:
        if i in R and valid(R[i]):
            k = classify(R[i]); c[k] = c.get(k, 0) + 1
    return c


def arm_stats(R, ids):
    rs = [R[i] for i in ids if i in R]; v = [r for r in rs if valid(r)]; reasons = {}
    for r in v:
        if not r["success"]:
            k = r.get("reason") or "timeout"; reasons[k] = reasons.get(k, 0) + 1
    st = "FINAL" if len(rs) == len(ids) else f"PARTIAL {len(rs)} / {len(ids)}"
    return dict(status=st, n_expected=len(ids), n_records=len(rs), n_valid=len(v), success=sum(bool(r["success"]) for r in v), success_all_records=sum(bool(r["success"]) for r in rs), lost=sum((r.get("reason") == "cube_lost") for r in v), reasons=reasons,
                wall_s=round(float(np.mean([r.get("wall_s", 0) for r in v])), 1) if v else None, routes_used=int(sum(r.get("planner", {}).get("counts", {}).get("route_executions", 0) for r in v)), route_plans=int(sum(r.get("planner", {}).get("counts", {}).get("route_plans", 0) for r in v)))


def paired(A, B, ids, use_valid=True):
    """use_valid=False: every trial with both records, ignoring the validity flags (robustness row next to the valid-under-both contrast)."""
    c = [i for i in ids if i in A and i in B and (not use_valid or (valid(A[i]) and valid(B[i])))]; a = sum(bool(A[i]["success"]) for i in c); b = sum(bool(B[i]["success"]) for i in c)
    w = sum(bool(B[i]["success"]) and not A[i]["success"] for i in c); l = sum(bool(A[i]["success"]) and not B[i]["success"] for i in c)
    return dict(n=len(c), a=a, b=b, b_only=w, a_only=l, p=mcnemar(w, l))


def gateb_paired(M, base="38b_all_s0", n_boot=10000, seed=0):
    """Paired top-1 regret difference (model - base) over the same validation groups: mean, 95 % percentile bootstrap interval over groups and a
    two-sided sign-flip test (n_boot random flips, fixed seed)."""
    rng = np.random.default_rng(seed); b = np.asarray(M[base]["regret_list"]); res = {}
    for k, v in M.items():
        if k == base:
            continue
        d = np.asarray(v["regret_list"]) - b
        if len(d) != len(b) or len(d) == 0:
            continue
        boot = d[rng.integers(0, len(d), (n_boot, len(d)))].mean(1); flips = (rng.choice([-1.0, 1.0], (n_boot, len(d))) * d).mean(1)
        p = (1 + np.sum(np.abs(flips) >= abs(d.mean()))) / (n_boot + 1)
        res[k] = dict(n_groups=len(d), mean_diff=float(d.mean()), ci95=[float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))], p_signflip=float(p),
                      better=int(np.sum(d < 0)), worse=int(np.sum(d > 0)), tied=int(np.sum(d == 0)))
    return res


def signflip_exact(d):
    """Exact two-sided sign-flip test of sum(d) = 0 for integer per-trial differences d (trial-clustered: each trial's summed difference
    over seeds flips sign as one unit under the null); p = P(|T| >= |sum(d)|) by enumeration of the integer convolution."""
    d = [int(x) for x in d if int(x) != 0]; dist = {0: 1.0}
    for x in d:
        nd = {}
        for s, q in dist.items():
            for v in (s + abs(x), s - abs(x)):
                nd[v] = nd.get(v, 0.0) + 0.5 * q
        dist = nd
    s = sum(d)
    return 1.0 if not d else min(1.0, float(sum(q for v, q in dist.items() if abs(v) >= abs(s) - 1e-9)))


def gate_d(ids, arm="ours310", sets=("hold", "hold_s1"), use_valid=True):
    """Gate D (RESULTS §0): arm vs anchor310 over both holdout seeds; per trial the summed (arm - anchor) settled-success difference over the
    seeds where both records exist (and are valid under both when use_valid), exact trial-clustered sign-flip test."""
    per = {}
    for sd in sets:
        Ra, Rb = load(sd, "anchor310", ids), load(sd, arm, ids)
        for i in ids:
            if i in Ra and i in Rb and (not use_valid or (valid(Ra[i]) and valid(Rb[i]))):
                x = per.setdefault(i, [0, 0, 0]); x[0] += 1; x[1] += bool(Ra[i]["success"]); x[2] += bool(Rb[i]["success"])
    d = [b - a for _, a, b in per.values()]
    comp = all((EV / sd / c / f"{i}.json").exists() for sd in sets for c in ("anchor310", arm) for i in ids)
    return dict(status="FINAL" if comp else "PARTIAL", trials=len(per), pairs=sum(n for n, _, _ in per.values()), anchor=sum(a for _, a, _ in per.values()),
                arm=sum(b for _, _, b in per.values()), arm_better_trials=sum(x > 0 for x in d), anchor_better_trials=sum(x < 0 for x in d), p=signflip_exact(d))


def main():
    ctrls = json.loads((D / "CONTROLLERS_310.json").read_text()); arms = [c for c in ctrls if not c.endswith("_shadow")]; out = dict(panels={}, contrasts={}, gap={})
    for pn, (sd, ids) in PANELS.items():
        out["panels"][pn] = {}
        for c in arms:
            R = load(sd, c, ids)
            if R:
                out["panels"][pn][c] = arm_stats(R, ids); out["panels"][pn][c]["taxonomy"] = taxonomy(R, ids)
        for c in arms:
            # each arm is paired with the baseline of its own setting: anchor310 on the standard panels; on the edge panels edge_anchor310
            # (old scene-edge costs) or edge_anchor310a (edge-aware costs), matching the arm's edge_aware flag
            base = ("edge_anchor310a" if ctrls.get(c, {}).get("edge_aware") else "edge_anchor310") if pn.startswith("edge") else "anchor310"
            if c == base:
                continue
            Ra = load(sd, base, ids); Rc = load(sd, c, ids)
            if Ra and Rc:
                out["contrasts"][f"{pn}:{c}"] = paired(Ra, Rc, ids)
                out.setdefault("contrasts_all_records", {})[f"{pn}:{c}"] = paired(Ra, Rc, ids, use_valid=False)
        Ra = load(sd, "anchor310", ids); Ro = load(sd, "oracle310", ids)
        if Ra and Ro:
            for c in arms:
                if c in ("anchor310", "oracle310"):
                    continue
                Rc = load(sd, c, ids); com = [i for i in ids if all(i in X and valid(X[i]) for X in (Ra, Ro, Rc))] if Rc else []
                if com:
                    a = sum(bool(Ra[i]["success"]) for i in com); o = sum(bool(Ro[i]["success"]) for i in com); x = sum(bool(Rc[i]["success"]) for i in com)
                    out["gap"][f"{pn}:{c}"] = dict(n=len(com), anchor=a, oracle=o, arm=x, closure=(round((x - a) / (o - a), 3) if o > a else None))
    # CF310
    # Gate C (pre-registered, RESULTS §0): ours310 vs anchor310 on the 102 face-change trials (paired, valid under both, exact McNemar) and
    # object loss on all 179 development trials (paired valid-under-both; non-inferiority margin 3 percentage points); FINAL only when complete
    Ra, Ro = load("dev", "anchor310", FACE + NONFACE), load("dev", "ours310", FACE + NONFACE)
    if Ra and Ro:
        pc = paired(Ra, Ro, FACE); com = [i for i in FACE + NONFACE if i in Ra and i in Ro and valid(Ra[i]) and valid(Ro[i])]
        la = sum(Ra[i].get("reason") == "cube_lost" for i in com); lo = sum(Ro[i].get("reason") == "cube_lost" for i in com)
        comp = all(i in Ra and i in Ro for i in FACE + NONFACE); d_pp = 100.0 * (lo - la) / len(com) if com else None
        out["gateC"] = dict(status="FINAL" if comp else f"PARTIAL {sum(1 for i in FACE + NONFACE if i in Ro)} / {len(FACE + NONFACE)} ours310 records", face=pc, loss_trials=len(com), lost_anchor=la, lost_ours=lo,
                            loss_diff_pp=d_pp, more_face_successes=pc["b"] > pc["a"], loss_noninferior=(d_pp is not None and d_pp <= 3.0), promoted=bool(comp and pc["b"] > pc["a"] and d_pp is not None and d_pp <= 3.0))
    # Gate D (pre-registered, RESULTS §0 + 16:20 addendum): ours310 vs anchor310 on HOLD310, seeds 0 and 1 (primary: all 177 trials; secondary:
    # face-change subset), valid under both and over all records; read only after Gate C was recorded (RESULTS §7, commit 840bc10b)
    out["gateD"] = {k: dict(valid=gate_d(ids), all_records=gate_d(ids, use_valid=False)) for k, ids in (("hold_all", HOLD), ("hold_face", HOLD_FACE))}
    # FRESHFACE310 exploratory confirmation (RESULTS §12): anchor310_k4 vs anchor310 over seeds 0 and 1, the same trial-clustered sign-flip test
    if FRESH and (EV / "fresh_s1" / "anchor310_k4").exists():
        out["confirm_fresh"] = dict(valid=gate_d(FRESH, arm="anchor310_k4", sets=("fresh", "fresh_s1")), all_records=gate_d(FRESH, arm="anchor310_k4", sets=("fresh", "fresh_s1"), use_valid=False))
    cf = Path("results/phase_3_10/data/cf310"); M = [json.loads(f.read_text()) for f in sorted(cf.glob("*.json"))] if cf.exists() else []
    ok = [m for m in M if m.get("status") == "ok"]; rt = [r for m in ok for r in m.get("retest", [])]
    out["cf310"] = dict(roots=len(M), roots_ok=len(ok), expected=len(rd("TRAIN310_ids.txt")), groups=sum(m["n_groups"] for m in ok), rows=sum(m["n_rows"] for m in ok), archive_nodes=sum(m["n_arch"] for m in ok), charged_ticks=sum(m["charged_ticks"] for m in ok),
                        face_rows=None, retest_pairs=len(rt), retest_gt10=sum(abs(r["e38_a"] - r["e38_b"]) > 10 for r in rt), retest_ep_diff=sum(r["ep_a"] != r["ep_b"] for r in rt), retest_fc_diff=sum(bool(r["fc_a"]) != bool(r["fc_b"]) for r in rt),
                        next=dict((k, sum(1 for m in ok for g in m["groups"] if g.get("next") == k)) for k in ("best_child", "global_uniform", "least_visited")))
    fc = 0
    for m in ok:
        for g in m["groups"]:
            fc += sum(1 for o in g["outs"] if o and o.get("fc"))
    out["cf310"]["face_change_outcomes"] = fc
    gb = Path("results/phase_3_10/analysis/gateB310.json")
    if gb.exists():
        out["gateB"] = json.loads(gb.read_text())
        out["gateB_paired"] = gateb_paired(out["gateB"]["models"])
    for k, f in (("gateB_diag_val", "gateB310_diag_val.json"), ("gateB_diag_train", "gateB310_diag_train.json"), ("cover310", "cover310.json")):
        if (OUT.parent / f).exists():
            out[k] = json.loads((OUT.parent / f).read_text())
            for v in out[k].get("models", {}).values():
                v.pop("regret_list", None)
    import time
    out["updated"] = time.strftime("%Y-%m-%d %H:%M"); OUT.parent.mkdir(parents=True, exist_ok=True); tmp = OUT.with_suffix(".tmp"); tmp.write_text(json.dumps(out, indent=1)); os.replace(tmp, OUT)
    for pn, d in out["panels"].items():
        for c, s in d.items():
            print(f"{pn:12s} {c:12s} {s['status']:18s} success {s['success']:3d}/{s['n_valid']:3d}  lost {s['lost']:2d}  wall {s['wall_s']}s  routes {s['routes_used']}/{s['route_plans']}")
    for k, v in out["contrasts"].items():
        print("contrast", k, v)
    for k, v in out["gap"].items():
        print("gap", k, v)
    print("cf310", out["cf310"])
    if out.get("gateC"):
        print("gateC", out["gateC"])
    for k, v in out.get("gateD", {}).items():
        print("gateD", k, v)
    for k, v in out.get("gateB_paired", {}).items():
        print("gateB paired vs 38b_all_s0", k, v)


if __name__ == "__main__":
    main()
