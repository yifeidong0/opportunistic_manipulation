"""Phase 3.3 results tables (auto-built from the trial records) -> docs/cross_effector_wm_3_3/RESULTS_33.md.
  python scripts/v33/page33.py --final <ctrl>  (benchmark run of <ctrl> paired with the Phase 3.2 physical records)"""
import argparse, glob, json, subprocess, time
from pathlib import Path

import numpy as np
from scipy.stats import binomtest

D3 = Path("docs/cross_effector_wm_3_3"); C = json.load(open(D3 / "CONTROLLERS_33.json")); BANK = json.load(open("docs/cross_effector_wm_3_2/GRASP_SPLIT_32.json"))


def recs(path):
    return {Path(f).stem: json.load(open(f)) for f in glob.glob(f"{path}/*.json")}


def valid(r):
    return r is not None and not r.get("acquisition_failed") and not r.get("invalid_start")


def wilson(s, n):
    if n == 0:
        return (0.0, 0.0)
    p = s / n; z = 1.96; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return 100 * (c - h), 100 * (c + h)


def sr(rs):
    v = [r for r in rs if valid(r)]; s = sum(bool(r["success"]) for r in v); lo, hi = wilson(s, len(v)); return f"{s}/{len(v)} = {100 * s / max(len(v), 1):.1f} % [{lo:.1f}, {hi:.1f}]" if v else "—"


def paired(A, B, ids):
    if not ids:
        return None
    a = np.array([bool(A[i]["success"]) for i in ids], float); b = np.array([bool(B[i]["success"]) for i in ids], float); n10 = int(((a == 1) & (b == 0)).sum()); n01 = int(((a == 0) & (b == 1)).sum())
    rng = np.random.default_rng(0); bs = [float((a[k] - b[k]).mean()) for k in (rng.integers(0, len(ids), len(ids)) for _ in range(4000))]
    return dict(n=len(ids), a=100 * a.mean(), b=100 * b.mean(), d=100 * (a - b).mean(), lo=100 * np.percentile(bs, 2.5), hi=100 * np.percentile(bs, 97.5), n10=n10, n01=n01, p=(binomtest(n10, n10 + n01).pvalue if n10 + n01 else 1.0))


def pline(pr):
    return f"{pr['n']} | {pr['a']:.1f} / {pr['b']:.1f} | {pr['d']:+.1f} [{pr['lo']:+.1f}, {pr['hi']:+.1f}] | {pr['n10']} / {pr['n01']} | {pr['p']:.3f}" if pr else "— | — | — | — | —"


def stratum(r):
    return "reposition" if r["family"] == "reposition" else f"{r['family']} · {r.get('stratum')}"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--final", default=None); ap.add_argument("--status", default="PARTIAL"); a = ap.parse_args(); L = []
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    L += ["# Phase 3.3 results — free exploration toward 80 % with physically grasped tools", "", f"Updated {time.strftime('%Y-%m-%d %H:%M CET')}. **Status: {a.status}.** Built by `scripts/v33/page33.py` from the records on disk (commit {commit}). Plan: `PLAN_33.md`; log: `RUN_LOG_33.md`; report: `REPORT_33.md`.", ""]
    if a.final:
        N = recs(f"results/phase_3_3/eval/bench/{a.final}/physical"); B = recs("results/phase_3_2/eval/w32/physical")
        L += [f"## 1. Benchmark: Phase 3.3 method ({a.final}) vs Phase 3.2 method (w32) on the Phase 3.2 benchmark, physical grasp", "", f"Phase 3.3 method: {C[a.final]['desc']}", "",
              f"Records: {len(N)}/{len(B)} benchmark trials (1,176 requested). Same trial list, same acquisition / transport / settle procedure, same success rule (30° / 3 cm, 3 settled ticks, tool retained). The benchmark was evaluated before (Phase 3.2): *previously evaluated*, not pristine; no tuning on it in Phase 3.3 (development on DEVSET_33).", "",
              "| split | Phase 3.2 method SR over valid [95 % Wilson] | Phase 3.3 method SR over valid | paired: trials valid for both | 3.3 / 3.2 SR (%) | Δ pp [paired bootstrap 95 %] | discordant (3.3 only / 3.2 only) | McNemar p |", "|---|---|---|---|---|---|---|---|"]
        for name, f in (("seen grasps (ID)", lambda r: r.get("grasp_split") == "seen"), ("held-out grasp families (OOD)", lambda r: r.get("grasp_split") == "held_out"), ("all", lambda r: True)):
            ids = [i for i in N if i in B and valid(N[i]) and valid(B[i]) and f(N[i])]; pr = paired(N, B, ids)
            L.append(f"| {name} | {sr([r for i, r in B.items() if i in N and f(r)])} | {sr([r for r in N.values() if f(r)])} | " + pline(pr) + " |")
        L += ["", "SR columns are over each run's own valid trials (validity = the pre-registered invalid-start rule, evaluated per run); the paired columns use trials valid in both runs.", ""]
        for title, key in (("By goal stratum", stratum), ("By tool", lambda r: r["tool"][4:]), ("By grasp family", lambda r: r.get("grasp_family") or BANK["grasps"][r["grasp_id"]]["family"]), ("By constraint type", lambda r: r.get("constraint") or ("none" if not r.get("n_fix") else "?"))):
            L += [f"### {title}", "", "| group | 3.2 SR | 3.3 SR | paired n | 3.3 / 3.2 (%) | Δ pp [95 %] | discordant | McNemar p | 3.3 drops / 3.2 drops |", "|---|---|---|---|---|---|---|---|---|"]
            groups = sorted({key(r) for r in N.values() if valid(r)})
            for gname in groups:
                ids = [i for i in N if i in B and valid(N[i]) and valid(B[i]) and key(N[i]) == gname]; pr = paired(N, B, ids)
                dn = sum(N[i].get("drop_tick") is not None for i in ids); db = sum(B[i].get("drop_tick") is not None for i in ids)
                L.append(f"| {gname} | {sr([r for i, r in B.items() if i in N and valid(N[i]) and key(N[i]) == gname])} | {sr([r for r in N.values() if valid(r) and key(r) == gname])} | " + pline(pr) + f" | {dn} / {db} |")
            L.append("")
        ids = [i for i in N if i in B and valid(N[i]) and valid(B[i])]
        fr = lambda R_, w: sum(1 for i in ids if not R_[i]["success"] and (R_[i].get("reason") or ("timeout" if R_[i].get("n_actions", 0) >= 600 else "other")) == w)
        L += ["### Failure taxonomy (trials valid for both)", "", "| failure | Phase 3.2 method | Phase 3.3 method |", "|---|---|---|"]
        for w in ("drop", "timeout", "cube_lost", "tcp_out_of_workspace", "unsafe_force", "other"):
            L.append(f"| {w} | {fr(B, w)} | {fr(N, w)} |")
        L.append("")
    L += ["## 2. Development screening (DEVSET_33: 198 trials, scenes disjoint from the benchmark, seen non-matrix grasps), all against b32 = the Phase 3.2 method", "",
          "Exploratory: many variants were stopped early (records kept, not used for claims); only variants with ≥ 60 paired trials support a statement. Paired = trials valid for both.", "",
          "| controller | what it changes | records | SR over valid | paired n | ctrl / b32 (%) | Δ pp [95 %] | discordant | McNemar p | face-goal trials: ctrl / b32 |", "|---|---|---|---|---|---|---|---|---|---|"]
    ref = recs("results/phase_3_3/eval/dev/b32/physical")
    for c in [k for k in C if not k.startswith("_") and k != "b32tr" and Path(f"results/phase_3_3/eval/dev/{k}/physical").exists()]:
        X = recs(f"results/phase_3_3/eval/dev/{c}/physical"); ids = [i for i in X if i in ref and valid(X[i]) and valid(ref[i])]; pr = paired(X, ref, ids) if c != "b32" else None
        fi = [i for i in ids if X[i].get("stratum") == "face"]; fs = f"{sum(X[i]['success'] for i in fi)} / {sum(ref[i]['success'] for i in fi)} of {len(fi)}" if c != "b32" else "—"
        L.append(f"| {c} | {C[c]['desc'][:150]} | {len(X)} | {sr(list(X.values()))} | " + (pline(pr) if c != "b32" else "— | — | — | — | —") + f" | {fs} |")
    L.append("")
    wm = [("W32 (Phase 3.2, width 512)", "results/phase_3_2/wm/w32"), ("W33L (width 1024, same data)", "results/phase_3_3/wm/w33L"), ("W33e (tip windows sampled 20x)", "results/phase_3_3/wm/w33e")]
    L += ["## 3. World-model checks (play validation windows, free-running)", "", "| model | all h1 | all h10 | contact h1 | contact h10 (object rotation ° / position cm) |", "|---|---|---|---|---|"]
    for name, p in wm:
        f = Path(p) / "metrics.json"
        if f.exists():
            m = json.load(open(f)); g = lambda r, h: f"{m[r][h]['rot_deg']:.2f} / {m[r][h]['pos_cm']:.2f}"; L.append(f"| {name} | {g('all', 'h1')} | {g('all', 'h10')} | {g('contact', 'h1')} | {g('contact', 'h10')} |")
    L.append("")
    tmp = D3 / "RESULTS_33.md.tmp"; tmp.write_text("\n".join(L) + "\n"); tmp.replace(D3 / "RESULTS_33.md"); print("wrote", D3 / "RESULTS_33.md", len(L), "lines")


if __name__ == "__main__":
    main()
