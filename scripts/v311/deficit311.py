"""Phase 3.11 POST-HOC attribution of the FINAL311 deficit against the historical anchor port (RESULTS_311 §7, 'Where the deficit arises').
Paired by trial id over valid trials of both arms. Splits each Phase 3.11 arm's trials by what its route level executed (logged route
primitives, record['prims']): no route primitive / only anchor-pool primitives (no tag) / at least one new-pool primitive (tagged dirpiv,
yaw, yawarc, to_edge, eflip5), and by the first new-pool primitive's tag. Observational: the split conditions on the arm's own behaviour.
  python3 scripts/v311/deficit311.py [--panel final|dev] -> results/phase_3_11/analysis/deficit311[_dev].json"""
import argparse, glob, json, os
from collections import defaultdict

ap = argparse.ArgumentParser(); ap.add_argument("--panel", default="final"); ap.add_argument("--arms", nargs="*", default=["ours311", "h311_P", "h311_U", "flat311"])
a = ap.parse_args()
D = f"results/phase_3_11/eval/{a.panel}"


def load(arm):
    out = {}
    for f in glob.glob(f"{D}/{arm}/*.json"):
        r = json.load(open(f))
        if r.get("success") is None or r.get("invalid_start"):
            continue
        out[r["id"]] = r
    return out


def cell(R, A, ids):
    x = sum(bool(R[i]["success"]) for i in ids); y = sum(bool(A[i]["success"]) for i in ids)
    return dict(n=len(ids), arm=x, anchor=y, arm_only=sum(bool(R[i]["success"]) and not A[i]["success"] for i in ids),
                anchor_only=sum(bool(A[i]["success"]) and not R[i]["success"] for i in ids),
                lost_arm=sum(R[i].get("reason") == "cube_lost" for i in ids), lost_anchor=sum(A[i].get("reason") == "cube_lost" for i in ids))


A = load("anchor311"); res = {}; first_all = defaultdict(lambda: dict(n=0, arm_only=0, anchor_only=0))
for arm in a.arms:
    R = load(arm); ids = [i for i in R if i in A]; split = defaultdict(list); first = defaultdict(list); both = defaultdict(list)
    for i in ids:
        ps = R[i].get("prims") or []
        k = "no_route" if not ps else ("new_pool" if any(p["u"].get("tag") for p in ps) else "anchor_pool_only")
        split[k].append(i); both[f"arm_route={bool(ps)}|anchor_route={bool(A[i].get('prims'))}"].append(i)
        t = next((p["u"]["tag"] for p in ps if p["u"].get("tag")), None)
        if t:
            first[t].append(i)
    res[arm] = dict(all=cell(R, A, ids), by_route_use={k: cell(R, A, v) for k, v in split.items()}, by_both_route_use={k: cell(R, A, v) for k, v in both.items()},
                    by_first_new_tag={k: cell(R, A, v) for k, v in first.items()},
                    long_route_trials=cell(R, A, [i for i in ids if any(p.get("ticks", 0) > 80 for p in R[i].get("prims") or [])]))
    for k, v in res[arm]["by_first_new_tag"].items():
        for kk in ("n", "arm_only", "anchor_only"):
            first_all[k][kk] += v[kk]
res["pooled_first_new_tag_NOT_INDEPENDENT"] = dict(first_all)
out = f"results/phase_3_11/analysis/deficit311{'' if a.panel == 'final' else '_' + a.panel}.json"
json.dump(res, open(out + ".tmp", "w"), indent=1); os.replace(out + ".tmp", out)
for arm in a.arms:
    print(arm, "all", res[arm]["all"])
    for k, v in res[arm]["by_route_use"].items():
        print("  ", k, v)
    print("   long (>80 ticks)", res[arm]["long_route_trials"])
print("pooled first new tag", dict(first_all))
