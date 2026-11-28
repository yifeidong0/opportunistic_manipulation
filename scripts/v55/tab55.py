"""Phase 5.5 result tables (PLAN_55 §10): per panel, task and arm: k/n sustained successes, physical losses, realized stable face changes,
goal-face attainment, final rotation / position error (median, p90; successful and all trials), ticks, decisions / chunks, tool-contact-loss and
safety endpoints (MPC) or reflex / safety interventions (policy). Paired comparisons on COMMON (root, task) pairs: success difference, discordant
counts, exact two-sided sign test on discordant pairs, root-clustered bootstrap 95 % interval (resampling roots across the three tasks).
  python scripts/v55/tab55.py --panel results/phase_5_5/eval/dev55 --tags T0 T0ext T1a --pairs T1a:T0ext T0ext:T0 --out results/phase_5_5/analysis/dev55"""
import argparse, glob, json, os
from pathlib import Path

import numpy as np
from scipy.stats import binomtest

TASKS = ("reorient", "reposition", "repose")


def load(panel, tag, roots=None):
    out = {}
    for t in TASKS:
        for f in glob.glob(f"{panel}/{t}/{tag}/root_*.json"):
            if not Path(f).stem.split("_")[-1].isdigit():
                continue
            r = json.loads(Path(f).read_text())
            if r.get("status") != "DONE" or (roots is not None and int(r["root"]) not in roots):
                continue
            out[(t, int(r["root"]))] = r
    return out


def q(x, p):
    x = [v for v in x if v is not None]; return float(np.percentile(x, p)) if x else None


def summary(R):
    rows = {}
    for t in TASKS + ("all",):
        rs = [r for (tt, _), r in R.items() if t in ("all", tt)]
        if not rs:
            continue
        s = [bool(r["success"]) for r in rs]; fin = [r.get("final") or {} for r in rs]; ok = [f for f, x in zip(fin, s) if x]
        rows[t] = dict(n=len(rs), success=int(sum(s)), lost=int(sum(bool(r.get("lost")) for r in rs)), face_change=int(sum(bool(r.get("face_change")) for r in rs)), goal_face=int(sum(bool(r.get("goal_face_reached")) for r in rs)),
                       rot_med_all=q([f.get("rot") for f in fin], 50), rot_p90_all=q([f.get("rot") for f in fin], 90), pos_med_all=q([f.get("pos_cm") for f in fin if f.get("pos_cm")], 50), rot_med_succ=q([f.get("rot") for f in ok], 50), pos_med_succ=q([f.get("pos_cm") for f in ok if f.get("pos_cm")], 50),
                       ticks_mean=float(np.mean([r.get("ticks", 0) for r in rs])), decisions_mean=float(np.mean([r.get("n_decisions", 0) or 0 for r in rs])),
                       tool_contact_lost=int(sum(sum(1 for x in r.get("decisions", []) if isinstance(x, dict) and (x.get("exec") or {}).get("endpoint") == "lost") for r in rs)),
                       safety=int(sum(sum(1 for x in r.get("decisions", []) if isinstance(x, dict) and (x.get("exec") or {}).get("endpoint") == "safety") for r in rs) + sum((r.get("interventions") or {}).get("safety_events", (r.get("interventions") or {}).get("safety_pauses", 0)) for r in rs)),
                       reflex_ticks=int(sum((r.get("interventions") or {}).get("reflex_ticks", 0) for r in rs)), wall_mean=float(np.mean([r.get("wall", 0) or 0 for r in rs])))
    return rows


def paired(A, B, n_boot=4000, seed=0):
    keys = sorted(set(A) & set(B))
    if not keys:
        return None
    a = np.array([bool(A[k]["success"]) for k in keys]); b = np.array([bool(B[k]["success"]) for k in keys]); n10 = int((a & ~b).sum()); n01 = int((~a & b).sum())
    p = binomtest(n10, n10 + n01, 0.5).pvalue if (n10 + n01) else 1.0; roots = sorted({k[1] for k in keys}); idx = {r: [i for i, k in enumerate(keys) if k[1] == r] for r in roots}; rng = np.random.default_rng(seed); d = []
    for _ in range(n_boot):
        rs = rng.choice(roots, len(roots)); ii = np.concatenate([idx[r] for r in rs]); d.append(a[ii].mean() - b[ii].mean())
    per = {t: dict(n=int(sum(1 for k in keys if k[0] == t)), a=int(sum(a[i] for i, k in enumerate(keys) if k[0] == t)), b=int(sum(b[i] for i, k in enumerate(keys) if k[0] == t))) for t in TASKS}
    return dict(n=len(keys), a=int(a.sum()), b=int(b.sum()), diff_pp=float(100 * (a.mean() - b.mean())), ci95_pp=[float(100 * np.percentile(d, 2.5)), float(100 * np.percentile(d, 97.5))], a_only=n10, b_only=n01, sign_p=float(p), per_task=per)


def fmt(x, d=1):
    return "–" if x is None else (f"{x:.{d}f}" if isinstance(x, float) else str(x))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--panel", required=True); ap.add_argument("--tags", nargs="+", required=True); ap.add_argument("--pairs", nargs="*", default=[]); ap.add_argument("--out", required=True); ap.add_argument("--roots", default=None); ap.add_argument("--extra", nargs="*", default=[], help="tag=panel_dir for arms stored elsewhere")
    a = ap.parse_args(); roots = None
    if a.roots:
        lo, hi = map(int, a.roots.split("-")); roots = set(range(lo, hi + 1))
    src = {t: a.panel for t in a.tags}; src.update(dict(x.split("=") for x in a.extra)); D = {t: load(src[t], t, roots) for t in src}; S = {t: summary(D[t]) for t in D}; P = {}
    for pr in a.pairs:
        x, y = pr.split(":"); P[pr] = paired(D[x], D[y])
    L = [f"Panel {a.panel}" + (f", roots {a.roots}" if a.roots else ""), "", "| Arm | Task | Success | Physical losses | Face changes | Goal face | Rot. median (all / succ.) | Pos. median cm (all / succ.) | Ticks | Decisions/chunks | Tool-contact loss | Safety | Reflex ticks |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for t in src:
        for task, r in S[t].items():
            L.append(f"| {t} | {task} | {r['success']}/{r['n']} | {r['lost']} | {r['face_change']} | {r['goal_face']} | {fmt(r['rot_med_all'])} / {fmt(r['rot_med_succ'])} | {fmt(r['pos_med_all'])} / {fmt(r['pos_med_succ'])} | {r['ticks_mean']:.0f} | {r['decisions_mean']:.1f} | {r['tool_contact_lost']} | {r['safety']} | {r['reflex_ticks']} |")
    if P:
        L += ["", "| Pair (A vs B) | Common trials | A | B | Diff. (pp) | 95 % root bootstrap | A only / B only | Sign test p |", "|---|---|---|---|---|---|---|---|"]
        for pr, x in P.items():
            if x:
                L.append(f"| {pr.replace(':', ' vs ')} | {x['n']} | {x['a']} | {x['b']} | {x['diff_pp']:+.1f} | [{x['ci95_pp'][0]:+.1f}, {x['ci95_pp'][1]:+.1f}] | {x['a_only']} / {x['b_only']} | {x['sign_p']:.3f} |")
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True); (out.parent / (out.name + ".md.tmp")).write_text("\n".join(L) + "\n"); os.replace(out.parent / (out.name + ".md.tmp"), str(out) + ".md")
    (out.parent / (out.name + ".json.tmp")).write_text(json.dumps(dict(summary=S, paired=P, sources=src), indent=1)); os.replace(out.parent / (out.name + ".json.tmp"), str(out) + ".json"); print("\n".join(L))


if __name__ == "__main__":
    main()
