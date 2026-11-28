"""Phase 5.4 MPC panel tables (PLAN_54 §6–7): per task and aggregate over the three tasks — success with exact denominators, rotation-only /
position-only success, stable face-change success, goal-face reached, PHYSICAL object losses, tool-contact ends and safety aborts (logged, not
losses), final errors, decisions / ticks, latency, routes / families selected; online regret where the pool was simulated; paired contrasts
(bootstrap 95 % interval of the paired difference over common (task, root) pairs, exact two-sided sign test on discordant pairs) against the
named references.
  python scripts/v54/tab54.py --panel results/phase_5_4/mpc/dev24 --refs sim Base54 random [--tags ...] [--out table.md]"""
import argparse, json
from pathlib import Path

import numpy as np
from scipy.stats import binomtest

TASKS = ("reorient", "reposition", "repose")


def load(panel, tag):
    out = {}
    for t in TASKS:
        for f in sorted((Path(panel) / t / tag).glob("root_*.json")):
            r = json.loads(f.read_text())
            if r.get("status") == "DONE":
                out[(t, r["root"])] = r
    return out


def row(T):
    if not T:
        return None
    n = len(T); g = lambda k: sum(bool(t.get(k)) for t in T); rot = [t["final"]["rot"] for t in T if t["final"].get("rot") is not None]; pos = [t["final"]["pos_cm"] for t in T if t["final"].get("pos_cm") is not None and t["goal"]["scored_pos"]]
    reg = [d["regret"].get(t["arm"]) for t in T for d in t["decisions"] if d.get("regret") and d["regret"].get(t["arm"]) is not None]
    fams = {}
    for t in T:
        for x in t.get("families_selected", []):
            fams[x] = fams.get(x, 0) + 1
    lat = [t["latency_s"]["mean"] for t in T if t.get("latency_s")]
    return dict(n=n, success=g("success"), rot_ok=g("rot_ok"), pos_ok=g("pos_ok"), face=g("face_change"), goal_face=g("goal_face_reached"), lost=g("lost"), tool_lost=sum(1 for t in T for d in t["decisions"] if (d.get("exec") or {}).get("endpoint") == "lost"), safety=sum(1 for t in T for d in t["decisions"] if (d.get("exec") or {}).get("endpoint") == "safety"), rot=float(np.mean(rot)) if rot else None, pos=float(np.mean(pos)) if pos else None, dec=float(np.mean([t["n_decisions"] for t in T])), ticks=float(np.mean([t["ticks"] for t in T])), regret=float(np.mean(reg)) if reg else None, regret_med=float(np.median(reg)) if reg else None, n_reg=len(reg), lat=float(np.mean(lat)) if lat else None, fams=fams)


def paired(A, B, key):
    common = sorted(set(A) & set(B))
    if len(common) < 4:
        return None
    a = np.array([int(bool(A[k].get(key))) for k in common]); b = np.array([int(bool(B[k].get(key))) for k in common]); d = a - b; rng = np.random.default_rng(0); bs = [rng.choice(d, len(d)).mean() for _ in range(4000)]; w = int((d > 0).sum()); l = int((d < 0).sum())
    return dict(n=len(common), diff_pp=100 * float(d.mean()), lo=100 * float(np.percentile(bs, 2.5)), hi=100 * float(np.percentile(bs, 97.5)), wins=w, losses=l, ties=len(common) - w - l, p=float(binomtest(w, w + l, 0.5).pvalue) if w + l else 1.0)


def fmt(x, d=1):
    return "–" if x is None else f"{x:.{d}f}"


def table(panel, tags, refs, tasks=TASKS):
    data = {tag: load(panel, tag) for tag in tags}; L = []
    for scope in list(tasks) + ["all"]:
        L.append(f"\n**{scope}**\n"); L.append("| controller | n | success | rot ≤ 15° | pos ok | face change | goal face | lost (physical) | tool-contact ends | safety aborts | final rot (°) | final pos (cm) | decisions | ticks | online regret mean / median (n) | latency (s) |"); L.append("|---|---:|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|")
        for tag in tags:
            T = [v for (t, r), v in data[tag].items() if scope == "all" or t == scope]; r = row(T)
            if r:
                L.append(f"| {tag} | {r['n']} | {r['success']} / {r['n']} ({100 * r['success'] / r['n']:.0f} %) | {r['rot_ok']} | {r['pos_ok']} | {r['face']} / {r['n']} | {r['goal_face']} | {r['lost']} | {r['tool_lost']} | {r['safety']} | {fmt(r['rot'])} | {fmt(r['pos'])} | {r['dec']:.1f} | {r['ticks']:.0f} | {fmt(r['regret'])} / {fmt(r['regret_med'])} ({r['n_reg']}) | {fmt(r['lat'], 2)} |")
    L.append("\n**Paired contrasts (all three tasks; bootstrap 95 % interval; exact sign test)**\n")
    for ref in refs:
        if ref not in data:
            continue
        for tag in tags:
            if tag == ref:
                continue
            for key in ("success", "face_change", "lost"):
                p = paired(data[tag], data[ref], key)
                if p:
                    L.append(f"- {key} {tag} − {ref} over {p['n']} paired trials: {p['diff_pp']:+.1f} pp [{p['lo']:+.1f}, {p['hi']:+.1f}] ({p['wins']} / {p['losses']} / {p['ties']}; p = {p['p']:.3f})")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--panel", default="results/phase_5_4/mpc/dev24"); ap.add_argument("--tags", nargs="*", default=None); ap.add_argument("--refs", nargs="*", default=["sim", "Base54", "random"]); ap.add_argument("--out", default=None); a = ap.parse_args()
    tags = a.tags or sorted({p.name for t in TASKS for p in (Path(a.panel) / t).glob("*") if p.is_dir()})
    t = table(a.panel, tags, a.refs); out = Path(a.out) if a.out else Path(a.panel) / "table54.md"; out.write_text(t); print(t)


if __name__ == "__main__":
    main()
