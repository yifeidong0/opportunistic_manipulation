"""Phase 3.11 controller comparison on a manifest panel: per arm success (settled, measured gate), success within the common 60 s truncation,
object loss (cube_lost), invalid starts, failure reasons, wall time, route use; paired contrasts against a baseline arm on the common valid
trials (exact McNemar, discordant counts, difference with a paired 95 % interval) overall and by task class, region and stratum. Records:
results/phase_3_11/eval/<panel>/<arm>/<id>.json (eval311.py). Output results/phase_3_11/analysis/eval311_<panel>.json + Markdown.
  python3 scripts/v311/evanal311.py --panel dev --manifest docs/cross_effector_wm_3_11/MANIFEST_311_dev.json --base anchor311 --arms ours311_G2 ..."""
import argparse, json, os
from collections import Counter
from math import comb, sqrt
from pathlib import Path


def mcnemar(b, c):
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def paired_ci(b, c, n, z=1.96):
    """Difference in proportions for paired binary outcomes (new-only b, base-only c) with the Wald-type paired interval (Agresti-Min style +0.5)."""
    if n == 0:
        return 0.0, (0.0, 0.0)
    d = (b - c) / n; bb, cc, nn = b + 0.5, c + 0.5, n + 1.0; se = sqrt(max(((bb + cc) / nn - ((bb - cc) / nn) ** 2) / nn, 0.0)); return round(100 * d, 1), (round(100 * (d - z * se), 1), round(100 * (d + z * se), 1))


def load(panel, arm, ids):
    out = {}
    for i in ids:
        f = Path("results/phase_3_11/eval") / panel / arm / f"{i}.json"
        if f.exists():
            out[i] = json.loads(f.read_text())
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--panel", required=True); ap.add_argument("--manifest", required=True); ap.add_argument("--base", default="anchor311"); ap.add_argument("--arms", nargs="*", default=[]); a = ap.parse_args()
    man = json.loads(Path(a.manifest).read_text()); T = {t["id"]: t for t in man["trials"]}; ids = sorted(T); arms = [a.base] + [x for x in a.arms if x != a.base]; R = {arm: load(a.panel, arm, ids) for arm in arms}; out = dict(panel=a.panel, n_trials=len(ids), arms={}, paired={})
    valid = lambda r: not r.get("invalid_start") and r.get("init_status", "ok") == "ok"
    for arm in arms:
        rs = R[arm]; v = [r for r in rs.values() if valid(r)]
        out["arms"][arm] = dict(records=len(rs), valid=len(v), success=sum(bool(r["success"]) for r in v), t60=sum(bool(r.get("t60_success")) for r in v), lost=sum(r.get("reason") == "cube_lost" for r in v), reasons=dict(Counter(str(r.get("reason")) for r in v if not r["success"])),
                                wall_h=round(sum(r.get("wall_s", 0) for r in rs.values()) / 3600, 2), ticks=int(sum(r.get("n_actions", 0) for r in rs.values())), routes=sum(r["planner"]["counts"].get("route_executions", 0) for r in v if r.get("planner")))
        if arm == a.base:
            continue
        com = [i for i in ids if i in R[arm] and i in R[a.base] and valid(R[arm][i]) and valid(R[a.base][i])]; res = {}
        for key, sel in [("all", lambda t: True)] + [(f"class:{c}", (lambda c: lambda t: t.get("task_class") == c)(c)) for c in sorted({T[i].get("task_class") for i in com})] + [(f"region:{g}", (lambda g: lambda t: t.get("region") == g)(g)) for g in sorted({T[i].get("region") for i in com})] + [(f"stratum:{s}", (lambda s: lambda t: t.get("stratum311") == s)(s)) for s in sorted({T[i].get("stratum311") for i in com})]:
            ii = [i for i in com if sel(T[i])]; b = sum(R[arm][i]["success"] and not R[a.base][i]["success"] for i in ii); c = sum(R[a.base][i]["success"] and not R[arm][i]["success"] for i in ii)
            d, ci = paired_ci(b, c, len(ii)); lb = sum(R[arm][i].get("reason") == "cube_lost" for i in ii); lc = sum(R[a.base][i].get("reason") == "cube_lost" for i in ii)
            res[key] = dict(n=len(ii), arm=sum(bool(R[arm][i]["success"]) for i in ii), base=sum(bool(R[a.base][i]["success"]) for i in ii), arm_only=b, base_only=c, diff_pp=d, ci95=ci, p=round(mcnemar(b, c), 4), lost_arm=lb, lost_base=lc)
        out["paired"][arm] = res
    o = Path("results/phase_3_11/analysis") / f"eval311_{a.panel}.json"; o.parent.mkdir(parents=True, exist_ok=True); tmp = o.with_suffix(".tmp"); tmp.write_text(json.dumps(out, indent=1)); os.replace(tmp, o)
    print("| arm | records / valid | success | success <= 60 s | lost | wall h |"); print("|---|---:|---:|---:|---:|---:|")
    for arm, r in out["arms"].items():
        print(f"| {arm} | {r['records']} / {r['valid']} | {r['success']} | {r['t60']} | {r['lost']} | {r['wall_h']} |")
    for arm, res in out["paired"].items():
        x = res.get("all", {}); print(f"{arm} vs {a.base}: {x.get('arm')} vs {x.get('base')} of {x.get('n')} paired ({x.get('arm_only')}/{x.get('base_only')}), diff {x.get('diff_pp')} pp {x.get('ci95')}, p = {x.get('p')}; lost {x.get('lost_arm')} vs {x.get('lost_base')}")


if __name__ == "__main__":
    main()
