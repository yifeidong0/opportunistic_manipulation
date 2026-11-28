"""Phase 3.11 registered analysis of the frozen final panel (GATES_311 G3 and A8): per-arm settled full-task success with Wilson 95 % intervals,
object loss, failure taxonomy and wall time; the three principal paired contrasts H-G2 (ours311) vs H-P (h311_P), H-U (h311_U) and Flat-G2
(flat311) as one Holm family (exact McNemar per scene, one seed); secondary contrasts against the anchor port (not in the family); every
contrast also by stratum (ID / instance-OOD / category-OOD and their sub-strata), region (edge-proximal / interior), task class and fixture,
with a target-identity cluster bootstrap interval of the difference (shared objects across scenes). Reported on the completed paired
intersection; completeness is printed with every contrast. Records: results/phase_3_11/eval/final/<arm>/<id>.json (eval311.py).
  python3 scripts/v311/final311.py [--panel final] [--manifest docs/cross_effector_wm_3_11/MANIFEST_311_final.json]
Output results/phase_3_11/analysis/final311.json and final311.md (atomic)."""
import argparse, json, os, random
from collections import Counter, defaultdict
from math import comb, sqrt
from pathlib import Path

PRINCIPAL = [("ours311", "h311_P"), ("ours311", "h311_U"), ("ours311", "flat311")]
SECONDARY = [("ours311", "anchor311"), ("flat311", "anchor311"), ("h311_P", "anchor311"), ("h311_U", "anchor311")]
NAME = dict(anchor311="Historical anchor port", ours311="Ours: H-G2 (hierarchical MPC, dual-graph play)", flat311="Flat-G2 (no route level)",
            h311_P="H-P (primitive-guided play)", h311_U="H-U (uniform play)")


def mcnemar(b, c):
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(100 * (c - h), 1), round(100 * (c + h), 1))


def paired_ci(b, c, n, z=1.96):
    if n == 0:
        return 0.0, (0.0, 0.0)
    d = (b - c) / n; bb, cc, nn = b + 0.5, c + 0.5, n + 1.0; se = sqrt(max(((bb + cc) / nn - ((bb - cc) / nn) ** 2) / nn, 0.0))
    return round(100 * d, 1), (round(100 * (d - z * se), 1), round(100 * (d + z * se), 1))


def cluster_ci(rows, B=2000, seed=311):
    """rows: list of (cluster, diff in {-1, 0, 1}); percentile bootstrap over clusters of the mean difference (pp)."""
    if not rows:
        return None
    g = defaultdict(list)
    for k, d in rows:
        g[k].append(d)
    keys = sorted(g); rng = random.Random(seed); est = []
    for _ in range(B):
        s = n = 0
        for _k in range(len(keys)):
            v = g[keys[rng.randrange(len(keys))]]; s += sum(v); n += len(v)
        est.append(100 * s / max(n, 1))
    est.sort(); return (round(est[int(0.025 * B)], 1), round(est[int(0.975 * B) - 1], 1))


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i]); adj = [None] * len(ps); run = 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - r) * ps[i])); adj[i] = round(run, 4)
    return adj


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--panel", default="final"); ap.add_argument("--manifest", default="docs/cross_effector_wm_3_11/MANIFEST_311_final.json"); a = ap.parse_args()
    man = json.loads(Path(a.manifest).read_text()); T = {t["id"]: t for t in man["trials"]}; ids = sorted(T)
    arms = sorted({x for c in PRINCIPAL + SECONDARY for x in c})
    R = {arm: {i: json.loads(f.read_text()) for i in ids for f in [Path("results/phase_3_11/eval") / a.panel / arm / f"{i}.json"] if f.exists()} for arm in arms}
    valid = lambda r: not r.get("invalid_start") and r.get("init_status", "ok") == "ok"
    out = dict(panel=a.panel, n_trials=len(ids), arms={}, principal={}, secondary={}, names=NAME)
    for arm in arms:
        rs = R[arm]; v = [r for r in rs.values() if valid(r)]; k = sum(bool(r["success"]) for r in v)
        succ_t = sorted(r["t_success"] for r in v if r["success"] and r.get("t_success") is not None)
        out["arms"][arm] = dict(records=len(rs), valid=len(v), success=k, pct=round(100 * k / max(len(v), 1), 1), wilson=wilson(k, len(v)),
                                lost=sum(r.get("reason") == "cube_lost" for r in v), reasons=dict(Counter(str(r.get("reason")) for r in v if not r["success"])),
                                invalid=dict(Counter(str(r.get("reason") or r.get("init_status")) for r in rs.values() if not valid(r))),
                                wall_h=round(sum(r.get("wall_s", 0) for r in rs.values()) / 3600, 2), median_ticks_success=(succ_t[len(succ_t) // 2] if succ_t else None),
                                routes=sum((r.get("planner") or {}).get("counts", {}).get("route_executions", 0) for r in v),
                                episodes_with_route=sum(bool(r.get("prims")) for r in v), route_families=dict(Counter(pp["family"] for r in v for pp in (r.get("prims") or []))),
                                eflip_episodes=sum(any(pp["family"] == "eflip5" for pp in (r.get("prims") or [])) for r in v),
                                eflip_episode_success=sum(bool(r["success"]) and any(pp["family"] == "eflip5" for pp in (r.get("prims") or [])) for r in v),
                                eflip_over60=sum(1 for r in v for pp in (r.get("prims") or []) if pp["family"] == "eflip5" and (pp.get("theta_max_deg") or 0) > 60))

    def contrast(x, y):
        com = [i for i in ids if i in R[x] and i in R[y] and valid(R[x][i]) and valid(R[y][i])]; res = {}
        groups = [("all", lambda t: True)]
        for key in ("stratum311", "substratum311", "region", "task_class"):
            groups += [(f"{key}:{s}", (lambda key, s: lambda t: t.get(key) == s)(key, s)) for s in sorted({str(T[i].get(key)) for i in com})]
        groups += [("fixture:none", lambda t: not t.get("n_fix")), ("fixture:one", lambda t: bool(t.get("n_fix")))]
        for key, sel in groups:
            ii = [i for i in com if sel(T[i])]
            if not ii:
                continue
            b = sum(bool(R[x][i]["success"]) and not R[y][i]["success"] for i in ii); c = sum(bool(R[y][i]["success"]) and not R[x][i]["success"] for i in ii)
            d, ci = paired_ci(b, c, len(ii))
            rows = [(T[i]["asset"], int(bool(R[x][i]["success"])) - int(bool(R[y][i]["success"]))) for i in ii]
            res[key] = dict(n=len(ii), x=sum(bool(R[x][i]["success"]) for i in ii), y=sum(bool(R[y][i]["success"]) for i in ii), x_only=b, y_only=c, diff_pp=d, ci95=ci,
                            ci95_cluster_target=cluster_ci(rows) if key == "all" or key.startswith("stratum311") else None, p=round(mcnemar(b, c), 4),
                            lost_x=sum(R[x][i].get("reason") == "cube_lost" for i in ii), lost_y=sum(R[y][i].get("reason") == "cube_lost" for i in ii))
        res["complete_pairs"] = len(com); res["records_x"] = len(R[x]); res["records_y"] = len(R[y]); return res

    for x, y in PRINCIPAL:
        out["principal"][f"{x}_vs_{y}"] = contrast(x, y)
    adj = holm([out["principal"][f"{x}_vs_{y}"]["all"]["p"] if "all" in out["principal"][f"{x}_vs_{y}"] else 1.0 for x, y in PRINCIPAL])
    for (x, y), pa in zip(PRINCIPAL, adj):
        out["principal"][f"{x}_vs_{y}"]["p_holm"] = pa
    for x, y in SECONDARY:
        out["secondary"][f"{x}_vs_{y}"] = contrast(x, y)
    complete = all(out["arms"][arm]["records"] == len(ids) for arm in arms); out["complete"] = complete
    L = [f"# FINAL311 analysis ({'complete' if complete else 'PARTIAL'})", "", "| arm | records / valid | success | % (Wilson 95 %) | lost | wall h | median ticks to success |", "|---|---:|---:|---:|---:|---:|---:|"]
    for arm in arms:
        r = out["arms"][arm]; L.append(f"| {NAME[arm]} ({arm}) | {r['records']} / {r['valid']} | {r['success']} | {r['pct']} ({r['wilson'][0]}–{r['wilson'][1]}) | {r['lost']} | {r['wall_h']} | {r['median_ticks_success']} |")
    for title, block in (("Principal contrasts (one Holm family)", "principal"), ("Secondary contrasts vs the anchor port (not in the family)", "secondary")):
        L += ["", f"## {title}", "", "| contrast | subset | n pairs | x | y | x-only / y-only | diff pp (paired 95 %) | target-cluster 95 % | McNemar p | Holm p | lost x / y |", "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for name, res in out[block].items():
            for key, s in res.items():
                if not isinstance(s, dict):
                    continue
                L.append(f"| {name} | {key} | {s['n']} | {s['x']} | {s['y']} | {s['x_only']} / {s['y_only']} | {s['diff_pp']} ({s['ci95'][0]}, {s['ci95'][1]}) | {s['ci95_cluster_target'] or ''} | {s['p']} | {res.get('p_holm', '') if key == 'all' else ''} | {s['lost_x']} / {s['lost_y']} |")
    L += ["", "## Route level (executed route primitives, valid trials)", ""] + [f"- {arm}: episodes with >= 1 route primitive {out['arms'][arm]['episodes_with_route']} / {out['arms'][arm]['valid']}; families {json.dumps(out['arms'][arm]['route_families'])}; edge-flip episodes {out['arms'][arm]['eflip_episodes']} (successful {out['arms'][arm]['eflip_episode_success']}); edge flips rotating > 60 deg {out['arms'][arm]['eflip_over60']}" for arm in arms]
    L += ["", "## Failure reasons (valid trials, failures only)", ""] + [f"- {arm}: {json.dumps(out['arms'][arm]['reasons'])}; invalid: {json.dumps(out['arms'][arm]['invalid'])}" for arm in arms]
    A = Path("results/phase_3_11/analysis"); A.mkdir(parents=True, exist_ok=True)
    for name, txt in ((f"{a.panel}311.json", json.dumps(out, indent=1)), (f"{a.panel}311.md", "\n".join(L) + "\n")):
        tmp = A / (name + ".tmp"); tmp.write_text(txt); os.replace(tmp, A / name)
    print("\n".join(L[:12])); [print(f"{k}: {v['all'] if 'all' in v else None} holm {v.get('p_holm')}") for k, v in out["principal"].items()]


if __name__ == "__main__":
    main()
