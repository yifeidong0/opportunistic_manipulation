"""Phase 3.2 results report: docs/cross_effector_wm_3_2/RESULTS_32.md (+ attachment_ablation_sr_32.csv), built only from records on disk.
  python3 scripts/v32/page32.py "<status>" """
import glob, json, subprocess, sys, time
from collections import Counter, defaultdict
from math import comb
from pathlib import Path

import numpy as np

D = Path("docs/cross_effector_wm_3_2"); RES = Path("results/phase_3_2"); STATUS = sys.argv[1] if len(sys.argv) > 1 else "PARTIAL"; NOW = time.strftime("%Y-%m-%d %H:%M CET")
COMMIT = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip(); BANK = json.load(open(D / "GRASP_SPLIT_32.json")); MAN = json.load(open(D / "MANIFEST_32.json"))
CONV = {"T-handle", "A-handle"}


def load(p):
    return json.loads(Path(p).read_text()) if Path(p).exists() else None


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return (max(0.0, c - h), min(1.0, c + h))


def mcnemar(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c); return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def boot(dp, n=4000, seed=0):
    """Paired bootstrap 95 % interval of mean(dp) (dp = physical - frozen per pair, in {-1, 0, 1})."""
    if len(dp) == 0:
        return (0.0, 0.0)
    rng = np.random.default_rng(seed); x = np.asarray(dp, float); m = x[rng.integers(0, len(x), (n, len(x)))].mean(1); return (float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5)))


def recs(ctrl, att):
    return {Path(f).stem: json.loads(Path(f).read_text()) for f in glob.glob(str(RES / f"eval/{ctrl}/{att}/*.json"))}


def valid(r):
    return not r.get("acquisition_failed") and not r.get("invalid_start")


def pct(k, n):
    return f"{k}/{n} = {100 * k / max(n, 1):.1f} %"


def tools_table():
    rows = ["| tool | category | mass (kg, est.) | screened → acquired → stable → clusters | stable by family | included | bank (seen / held-out) | held-out family | matrix grasps (seen + held-out) |", "|---|---|---|---|---|---|---|---|---|"]
    for t, v in BANK["tools"].items():
        f = v["funnel"]; inc = v["included"]
        rows.append(f"| {t[4:]} | {v['category']} | {v.get('mass_kg') or 0:.3f} | {f['n_screened']} → {f['n_acquired']} → {f['n_stable']} → {f['n_clusters']} | {', '.join(f'{k} {n}' for k, n in sorted(f['clusters_by_family'].items())) or '—'} | {'yes' if inc else 'no: ' + v['reason']} | " + (f"{v['n_train']} / {v['n_test']} | {v.get('held_out_family') or '—'} | {len(v['matrix_seen'])} + {len(v['matrix_held_out'])} |" if inc else "— | — | — |"))
    return "\n".join(rows) + "\n"


def play_table():
    rows = ["| tool | runs | ticks | scenes | acquisitions ok / attempted | drops in play |", "|---|---|---|---|---|---|"]; tot = 0
    for t in MAN["tools"]:
        I = [load(f) for f in glob.glob(str(RES / f"play/{t[4:]}/*/train/index.json"))]; I = [x for x in I if x]
        if not I:
            continue
        S = [s for x in I for s in x["scenes"]]; tk = sum(x["ticks"] for x in I); tot += tk
        rows.append(f"| {t[4:]} | {len(I)} | {tk:,} | {len(S)} | {sum(s.get('stat', {}).get('acq_ok', 0) for s in S)} / {len(S)} | {sum(s.get('stat', {}).get('drops', 0) for s in S)} |")
    return f"Total {tot:,} ticks.\n\n" + "\n".join(rows) + "\n"


def wm_table():
    m = load(RES / "wm/w32/metrics.json"); ms = load(RES / "wm/w32/metrics_slip.json")
    if not m:
        return "_Not available yet._\n"
    rows = ["| regime | horizon | object rotation (°) | object position (cm) | tool-in-hand (mm / °) | constant-relative baseline (mm / °) | n |", "|---|---|---|---|---|---|---|"]
    for name, src in (("all", m.get("all")), ("contact", m.get("contact")), ("slip windows", (ms or {}).get("slip")), ("no-slip windows", (ms or {}).get("noslip"))):
        for h, x in (src or {}).items():
            rows.append(f"| {name} | {h} | {x['rot_deg']:.2f} | {x['pos_cm']:.2f} | {x['rel_pos_mm']:.2f} / {x['rel_rot_deg']:.2f} | {x['rel_pos_const_mm']:.2f} / {x['rel_rot_const_deg']:.2f} | {x['n']} |")
    return f"W32 = Phase 3.1 architecture trained from scratch on the 3.2 play data ({m.get('ticks', 0):,} ticks, {m.get('episodes')} episodes, {len(m.get('tools', []))} tools, {len(m.get('objects', []))} objects; {m.get('wall_s', 0) / 60:.0f} min GPU).\n\n" + "\n".join(rows) + "\n"


def main_table(P, F):
    if not P:
        return "_Not available yet._\n", []
    rows = ["| condition × grasp split | requested | acquisition failed | invalid start | manipulation SR over valid [95 % Wilson] | task-only SR | end-to-end over requested |", "|---|---|---|---|---|---|---|"]; csv = ["condition,split,requested,acquisition_failed,invalid_start,valid,success,sr_valid,lo,hi,sr_end_to_end"]
    for att, R in (("physical", P), ("frozen", F)):
        for sp in ("seen", "held_out", "all"):
            S = [r for r in R.values() if sp == "all" or r["grasp_split"] == sp]
            if not S:
                continue
            V = [r for r in S if valid(r)]; k = sum(r["success"] for r in V); lo, hi = wilson(k, len(V)); ke = sum(r["success"] for r in S)
            rows.append(f"| {att} · {dict(seen='seen grasps (ID)', held_out='held-out grasp families (OOD)', all='all')[sp]} | {len(S)} | {sum(1 for r in S if r.get('acquisition_failed'))} | {sum(1 for r in S if r.get('invalid_start'))} | {pct(k, len(V))} [{100 * lo:.1f}, {100 * hi:.1f}] | {pct(sum(bool(r.get('success_task')) for r in V), len(V))} | {pct(ke, len(S))} |")
            csv.append(f"{att},{sp},{len(S)},{sum(1 for r in S if r.get('acquisition_failed'))},{sum(1 for r in S if r.get('invalid_start'))},{len(V)},{k},{k / max(len(V), 1):.4f},{lo:.4f},{hi:.4f},{ke / max(len(S), 1):.4f}")
    pr = ["| paired physical − frozen | pairs (both valid) | physical / frozen SR | Δ (pp) [paired bootstrap 95 %] | discordant (physical only / frozen only) | McNemar p |", "|---|---|---|---|---|---|"]
    for sp in ("seen", "held_out", None):
        ids = [i for i in P if i in F and (sp is None or P[i]["grasp_split"] == sp) and valid(P[i]) and not F[i].get("invalid_start")]
        if not ids:
            continue
        dp = [int(P[i]["success"]) - int(F[i]["success"]) for i in ids]; b = dp.count(1); c = dp.count(-1); lo, hi = boot(dp); kp = sum(P[i]["success"] for i in ids); kf = sum(F[i]["success"] for i in ids)
        pr.append(f"| {dict(seen='seen grasps', held_out='held-out families')[sp] if sp else 'all'} | {len(ids)} | {100 * kp / len(ids):.1f} / {100 * kf / len(ids):.1f} | {100 * np.mean(dp):+.1f} [{100 * lo:+.1f}, {100 * hi:+.1f}] | {b} / {c} | {mcnemar(b, c):.3f} |")
        csv.append(f"paired,{sp or 'all'},{len(ids)},,,{len(ids)},,{np.mean(dp):+.4f},{lo:+.4f},{hi:+.4f},b={b};c={c};p={mcnemar(b, c):.4f}")
    for dst in (RES / "attachment_ablation_sr_32.csv", D / "attachment_ablation_sr_32.csv"):
        tmp = dst.with_suffix(".tmp"); tmp.write_text("\n".join(csv) + "\n"); tmp.replace(dst)
    return "\n".join(rows) + "\n\n" + "\n".join(pr) + "\n", csv


def strata(P, F, key, label):
    rows = [f"| {label} | valid (physical / frozen) | physical SR | frozen SR | paired Δ (pp, n pairs) | physical drops | slip events |", "|---|---|---|---|---|---|---|"]; g = defaultdict(list)
    for i, r in P.items():
        g[key(r)].append(i)
    for k_ in sorted(g):
        ids = g[k_]; VP = [P[i] for i in ids if valid(P[i])]; VF = [F[i] for i in ids if i in F and valid(F[i])]; pairs = [i for i in ids if i in F and valid(P[i]) and not F[i].get("invalid_start")]
        dp = np.mean([int(P[i]["success"]) - int(F[i]["success"]) for i in pairs]) if pairs else 0.0
        rows.append(f"| {k_} | {len(VP)} / {len(VF)} | {pct(sum(r['success'] for r in VP), len(VP))} | {pct(sum(r['success'] for r in VF), len(VF))} | {100 * dp:+.1f} ({len(pairs)}) | {sum(1 for r in VP if r.get('drop_tick') is not None)} | {sum(1 for r in VP if (r.get('slip_max_mm') or 0) > 5 or (r.get('slip_max_deg') or 0) > 10)} |")
    return "\n".join(rows) + "\n"


def scene_pairs(P):
    """Seen vs held-out grasp of the same tool on the SAME scene (physical)."""
    T = {t["id"]: t for c in MAN["cells"].values() for t in c["trials"]}; by = defaultdict(dict)
    for i, r in P.items():
        by[T[i]["scene_id"]][r["grasp_split"]] = r
    pairs = [(v["seen"], v["held_out"]) for v in by.values() if "seen" in v and "held_out" in v and valid(v["seen"]) and valid(v["held_out"])]
    if not pairs:
        return "_Not available yet._\n"
    dp = [int(a["success"]) - int(b["success"]) for a, b in pairs]; b_ = dp.count(1); c_ = dp.count(-1); lo, hi = boot(dp)
    return f"{len(pairs)} scenes with both grasps valid: seen {100 * np.mean([a['success'] for a, _ in pairs]):.1f} % vs held-out {100 * np.mean([b['success'] for _, b in pairs]):.1f} %; Δ = {100 * np.mean(dp):+.1f} pp [{100 * lo:+.1f}, {100 * hi:+.1f}], discordant {b_} / {c_}, McNemar p = {mcnemar(b_, c_):.3f}.\n"


def controls(P):
    rows = ["| controller (physical, pre-registered quarter) | valid | SR | paired Δ W32 − control (pp, n) |", "|---|---|---|---|"]; any_ = False
    for ctrl in ("w32_random", "w32_frozenrel"):
        C = recs(ctrl, "physical")
        if not C:
            continue
        any_ = True; V = [r for r in C.values() if valid(r)]; ids = [i for i in C if i in P and valid(C[i]) and valid(P[i])]
        rows.append(f"| {ctrl} | {len(V)} | {pct(sum(r['success'] for r in V), len(V))} | {100 * np.mean([int(P[i]['success']) - int(C[i]['success']) for i in ids]) if ids else 0:+.1f} ({len(ids)}) |")
    return "\n".join(rows) + "\n" if any_ else "_Not run yet._\n"


def main():
    P = recs("w32", "physical"); F = recs("w32", "frozen"); mt, _ = main_table(P, F); G = BANK["grasps"]
    md = f"""# Phase 3.2 results — physically grasped tools at scale (17 tool categories, affordance-diverse grasps, 15 objects, 8 constraint types)

Updated {NOW}. **Status: {STATUS}.** Built by `scripts/v32/page32.py` from the records on disk (commit {COMMIT}; grasp bank sha {BANK['sha256'][:12]}; manifest sha {MAN['sha256'][:12]}, {MAN['n']} trials per condition). Plan: `PLAN_32.md`; log: `RUN_LOG_32.md`.

## 1. Tool categories and grasp banks
{tools_table()}
## 2. Physical play
{play_table()}
## 3. World model W32
{wm_table()}
## 4. Physical grasp vs frozen tool × seen / held-out grasp families (same W32 checkpoint, same MPC, same saved post-transport state)
Manipulation SR = task criterion (30° / 3 cm, 3 settled ticks) AND the tool retained (no drop) over valid trials; end-to-end counts acquisition failures and invalid starts as failures.

{mt}
### Seen vs held-out grasp of the same tool on the same scene (physical)
{scene_pairs(P) if P else '_Not available yet._'}
### By tool
{strata(P, F, lambda r: r['tool'][4:], 'tool') if P else ''}
### By grasp family / affordance (which end of the tool faces the object)
{strata(P, F, lambda r: G[r['grasp_id']]['family'] + ' · ' + G[r['grasp_id']]['affordance'], 'grasp family') if P else ''}
### By constraint type
{strata(P, F, lambda r: next(t['constraint'] for c in [MAN['cells'][f"g32_{r['grasp_id'].replace(':', '-')}"]] for t in c['trials'] if t['id'] == r['id']), 'constraint') if P else ''}
### By task family
{strata(P, F, lambda r: r['family'], 'task family') if P else ''}
### By object
{strata(P, F, lambda r: r['asset'][:24], 'object') if P else ''}
## 5. Controls
{controls(P)}
"""
    (D / "RESULTS_32.md").write_text(md); print("wrote", D / "RESULTS_32.md", len(P), "physical,", len(F), "frozen records")


if __name__ == "__main__":
    main()
