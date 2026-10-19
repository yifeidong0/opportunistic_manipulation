"""Collect every evaluation into results/comparison.csv, results/summary.md and results/page_data.json.

Rows: one per (condition, method, seed, backend). Methods: ppo (from scratch), ppo_wcontact0 (ablation), scripted
(fallback A), bc (fallback B, DART demos), bc_ppo (fallback B, BC-initialized PPO). Success intervals: Wilson 95%.
"""
import csv
import glob
import json
import math
from pathlib import Path

EXP = Path(__file__).resolve().parent
R = EXP / "results"
H = 0.24
CONDS = ["skillet", "spatula", "plate", "bare_gripper"]


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def final_eval(run_dir: Path):
    m = run_dir / "metrics"
    if (m / "eval_heldout.json").exists():
        return json.loads((m / "eval_heldout.json").read_text()), "eval_heldout.json"
    evs = sorted(m.glob("eval_[0-9]*.json"), key=lambda p: int(p.stem.split("_")[1]))
    if not evs:
        return None, None
    return json.loads(evs[-1].read_text()), evs[-1].name


def curve(run_dir: Path):
    out = []
    for p in sorted((run_dir / "metrics").glob("eval_[0-9]*.json"), key=lambda p: int(p.stem.split("_")[1])):
        s = json.loads(p.read_text())["summary"]
        out.append(dict(step=int(p.stem.split("_")[1]), success=s["success_rate"], peak_h_mean=s["peak_h_mean"],
                        peak_h_max=s["peak_h_max"], crossing=s["crossing_rate"], drop=s["tool_drop_rate"], outcomes=s["outcomes"]))
    return out


def train_stats(run_dir: Path):
    f = run_dir / "metrics" / "metrics.jsonl"
    if not f.exists():
        return {}
    rows = [json.loads(l) for l in open(f)]
    tr = [r for r in rows if r["kind"] == "train"]
    done = [r for r in rows if r["kind"] == "done"]
    if not tr:
        return {}
    pts = [dict(step=r["step"], ret=r.get("ep_return"), drop=r.get("ep_tool_dropped"), peak=r.get("ep_peak_h"),
                entropy=r["entropy"], kl=r["approx_kl"]) for r in tr]
    return dict(steps=tr[-1]["step"], wall_min=(done[0]["wall_s"] / 60 if done else None), sps=tr[-1]["sps"],
                gpu_gb=max(r["gpu_mem_gb"] for r in tr), entropy_final=tr[-1]["entropy"], kl_final=tr[-1]["approx_kl"],
                train_curve=pts[::2] + [pts[-1]])


def row_from_summary(cond, method, seed, backend, per_env, extra=None):
    n = len(per_env)
    k = sum(r["outcome"] == "success" for r in per_env)
    lo, hi = wilson(k, n)
    oc = {}
    for r in per_env:
        oc[r["outcome"]] = oc.get(r["outcome"], 0) + 1
    row = dict(condition=cond, method=method, seed=seed, backend=backend, n=n, success=k / n if n else 0.0, ci_lo=lo, ci_hi=hi,
               crossing=(None if any(r["crossed"] is None for r in per_env) else sum(r["crossed"] for r in per_env) / n) if n else 0.0,
               peak_h_max=max(r["peak_h"] for r in per_env), peak_h_mean=sum(r["peak_h"] for r in per_env) / n,
               peak_rel_step_top=max(r["peak_h"] for r in per_env) - H, ep_len_mean=sum(r["ep_len"] for r in per_env) / n,
               outcomes=oc)
    row.update(extra or {})
    return row


def main():
    rows, curves = [], {}
    pre = json.loads((EXP / "grasp_preflight.json").read_text())
    for cond in CONDS:
        for method, sub in (("ppo", cond), ("ppo_wcontact0", f"{cond}_wcontact0"), ("bc_ppo", f"{cond}_bcppo")):
            for d in sorted((R / sub).glob("seed*")):
                ev, src = final_eval(d)
                if ev is None:
                    continue
                ts = train_stats(d)
                key = f"{cond}/{method}/{d.name}"
                curves[key] = dict(eval=curve(d), train=ts.get("train_curve", []))
                rows.append(row_from_summary(cond, method, int(d.name[4:]), "gpu", ev["per_env"],
                                             dict(source=f"{sub}/{d.name}/metrics/{src}", wall_min=ts.get("wall_min"),
                                                  sps=ts.get("sps"), gpu_gb=ts.get("gpu_gb"), steps=ts.get("steps"))))
        for bc in sorted(R.glob(f"{cond}_bc*")):
            if bc.name.endswith("bcppo"):
                continue
            for f in (bc / "metrics").glob("eval_heldout*.json"):
                ev = json.loads(f.read_text())
                rows.append(row_from_summary(cond, "bc" if "dart" in bc.name else "bc_nodart", 0,
                                             "cpu" if "cpu" in f.name else "gpu", ev["per_env"], dict(source=str(f.relative_to(R)))))
        held = sorted((R / "demos" / cond / "heldout").glob("summary_*.json"))
        if held:
            eps = [e for f in held for e in json.loads(f.read_text())["episodes"]]
            per = [dict(outcome="success" if e["success"] else ("tool_dropped" if e.get("tool_dropped") else "fail"),
                        crossed=e["crossed"], peak_h=e["peak_h"], ep_len=e["steps"]) for e in eps]
            rows.append(row_from_summary(cond, "scripted", 0, "cpu", per, dict(source=f"demos/{cond}/heldout")))
        for f in sorted((R / "scripted_gpu" / cond).glob("gpu_*.json")):
            ev = json.loads(f.read_text())
            per = [dict(outcome="success" if p["success"] else "fail", crossed=None, peak_h=p["peak_h"], ep_len=300) for p in ev["per_seed"]]
            rows.append(row_from_summary(cond, "scripted", 0, "gpu", per, dict(source=str(f.relative_to(R)))))
    for r in rows:
        sel = pre.get("selected", {}).get(r["condition"], {})
        r["grasp"] = "none (bare jaws)" if r["condition"] == "bare_gripper" else f"{sel.get('name')} ({'feasible' if sel.get('feasible') else 'INFEASIBLE'})"
    cols = ["condition", "method", "seed", "backend", "n", "success", "ci_lo", "ci_hi", "crossing", "peak_h_max", "peak_rel_step_top",
            "peak_h_mean", "ep_len_mean", "outcomes", "grasp", "wall_min", "sps", "gpu_gb", "steps", "source"]
    with open(R / "comparison.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(r[k]) if isinstance(r.get(k), dict) else (round(r[k], 4) if isinstance(r.get(k), float) else r.get(k))) for k in cols})
    lines = ["# Basketball-step mini test: summary (generated by aggregate.py)", "",
             "| condition | method | seed | physics | success (95% CI) | crossing | max ball-bottom height (rel. step top) | mean ep len | outcomes | grasp | compute |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        comp = f"{r['wall_min']:.0f} min, {r['sps']:.0f} sps, {r['gpu_gb']:.1f} GB" if r.get("wall_min") else ""
        lines.append(f"| {r['condition']} | {r['method']} | {r['seed']} | {r['backend']} | {r['success']:.2f} [{r['ci_lo']:.2f}, {r['ci_hi']:.2f}] | "
                     f"{'n/a' if r['crossing'] is None else format(r['crossing'], '.2f')} | {r['peak_h_max']:.3f} m ({r['peak_rel_step_top']:+.3f}) | {r['ep_len_mean']:.0f} | "
                     f"{', '.join(f'{k} {v}' for k, v in sorted(r['outcomes'].items()))} | {r['grasp']} | {comp} |")
    (R / "summary.md").write_text("\n".join(lines) + "\n")
    data = dict(rows=rows, curves=curves, grasp=pre.get("candidates", {}), selected=pre.get("selected", {}),
                gates=json.loads((EXP / "gates.json").read_text()), reach=json.loads((EXP / "reach_preflight.json").read_text()),
                base_sweep=json.loads((EXP / "base_sweep.json").read_text())["results"][:8])
    for c in ("plate", "spatula", "skillet", "bare_gripper"):
        rs = [json.loads(l) for f in glob.glob(str(R / "scripted" / c / "*.jsonl")) for l in open(f)]
        data.setdefault("scripted_search", {})[c] = dict(n=len(rs), best_peak=max((x["peak"] for x in rs), default=None),
                                                         any_success=any(x["succ"] > 0 for x in rs))
    (R / "page_data.json").write_text(json.dumps(data, indent=1, default=str))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
