"""Phase 3.11 G1 coverage analysis (GATES_311): reads results/phase_3_11/coverage/<SET>/{old,new}/<cell>.json and writes
results/phase_3_11/analysis/cover311_<SET>.json plus a Markdown table to stdout. Per cell: status (done / invalid_start / trivial / missing),
claimed (search), covered (verified in a fresh scene), O2 claimed (depth 1), face reached, any loss. Rates use valid non-trivial cells.
Gate items: (2) new-pool verified safe face transition on single-tip cells >= 80 %; (3) new minus old verified goal coverage on multi-tip +
edge-proximal cells >= 10 pp, paired (exact McNemar), with loss on the covering routes; per pair / kind / region breakdowns; families used."""
import argparse, json, os, sys
from collections import Counter, defaultdict
from math import comb
from pathlib import Path


def mcnemar(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c); p = 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n; return min(1.0, p)


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5 / d; return (round(100 * (c - h), 1), round(100 * (c + h), 1))


def face_verified(r):
    """Verified safe face transition: a verification replay ended on the goal face, flat, at rest, not lost (rotation error not required)."""
    return any(v["j"]["face_ok"] and v["j"]["rest"] and not v["j"]["lost"] for v in r.get("verify", []))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--set", default="SMOKE311"); ap.add_argument("--root", default="results/phase_3_11/coverage"); ap.add_argument("--manifest", default="docs/cross_effector_wm_3_11/SMOKE311_manifest.json"); ap.add_argument("--pools", nargs=2, default=["old", "new"], help="result directories for the baseline and the new pool (labelled old / new below)"); a = ap.parse_args()
    man = json.loads(Path(a.manifest).read_text()); cells = {c["id"]: c for p in man["pairs"] for c in p["cells"]}; R = {}
    for pool, d in zip(("old", "new"), a.pools):
        for cid in cells:
            f = Path(a.root) / a.set / d / f"{cid}.json"
            R[(pool, cid)] = json.loads(f.read_text()) if f.exists() else None
    out = dict(set=a.set, n_cells=len(cells), status={}, rates={}, paired={}, by_pair={}, by_region={}, families={})
    for pool in ("old", "new"):
        out["status"][pool] = Counter((R[(pool, c)] or {}).get("status", "missing") for c in cells)
    both = [c for c in cells if all(R[(p, c)] and R[(p, c)]["status"] == "done" for p in ("old", "new"))]
    def rate(pool, ids, key):
        k = sum(bool(key(R[(pool, c)])) for c in ids); return dict(k=k, n=len(ids), pct=round(100 * k / max(1, len(ids)), 1), ci95=wilson(k, len(ids)))
    groups = dict(all=both, yaw_only=[c for c in both if cells[c]["kind"] == "yaw_only"], single_tip=[c for c in both if cells[c]["kind"] == "single_tip"], multi_tip=[c for c in both if cells[c]["kind"] == "multi_tip"],
                  edge=[c for c in both if cells[c]["region"] == "edge"], multi_or_edge=[c for c in both if cells[c]["kind"] == "multi_tip" or cells[c]["region"] == "edge"])
    for gname, ids in groups.items():
        out["rates"][gname] = {pool: dict(covered=rate(pool, ids, lambda r: r["covered"]), claimed=rate(pool, ids, lambda r: r["claimed"]), o2_claimed=rate(pool, ids, lambda r: r["claimed_d1"]), face_verified=rate(pool, ids, face_verified), face_reached_search=rate(pool, ids, lambda r: r["face_reached"])) for pool in ("old", "new")}
        b = sum(R[("new", c)]["covered"] and not R[("old", c)]["covered"] for c in ids); cc = sum(R[("old", c)]["covered"] and not R[("new", c)]["covered"] for c in ids)
        out["paired"][gname] = dict(n=len(ids), new_only=b, old_only=cc, diff_pp=round(100 * (b - cc) / max(1, len(ids)), 1), p_mcnemar=round(mcnemar(b, cc), 4))
    for key, fld in (("by_pair", "pair"), ("by_region", "region")):
        vals = sorted({cells[c][fld] for c in both})
        for v in vals:
            ids = [c for c in both if cells[c][fld] == v]; out[key][str(v)] = {pool: rate(pool, ids, lambda r: r["covered"])["k"] for pool in ("old", "new")} | dict(n=len(ids), asset=cells[ids[0]]["asset"] if fld == "pair" else None)
    for pool in ("old", "new"):
        out["families"][pool] = Counter("+".join(x.split(":")[1] if x.split(":")[1] != "old" else x.split(":")[0] for x in R[(pool, c)]["covered_route"]["families"]) for c in both if R[(pool, c)]["covered"] and R[(pool, c)].get("covered_route"))
        out["families"][pool + "_verify_fail"] = sum(R[(pool, c)]["claimed"] and not R[(pool, c)]["covered"] for c in both)
        out.setdefault("cost", {})[pool] = dict(exec_median=sorted(R[(pool, c)]["n_exec"] for c in both)[len(both) // 2] if both else None, search_ticks_total=sum(R[(pool, c)]["charged_search"] for c in both), wall_s_total=round(sum(R[(pool, c)]["wall_s"] for c in both)))
        out.setdefault("route_loss", {})[pool] = sum(any(v["j"]["lost"] for v in R[(pool, c)].get("verify", [])) for c in both)
    st = groups["single_tip"]; g2 = rate("new", st, face_verified); p3 = out["paired"]["multi_or_edge"]
    me = groups["multi_or_edge"]; lost = {pool: sum(any(v["j"]["lost"] for v in R[(pool, c)].get("verify", [])) or any((x.get("j") or {}).get("lost") for x in R[(pool, c)]["rows"] if x.get("nid") in {cl["nid"] for cl in R[(pool, c)].get("claims", [])}) for c in me) for pool in ("old", "new")}
    out["gate_loss_multi_or_edge"] = dict(old=lost["old"], new=lost["new"], n=len(me), diff_pp=round(100 * (lost["new"] - lost["old"]) / max(1, len(me)), 1))
    out["pools_dirs"] = list(a.pools)
    out["gate"] = dict(item2_single_tip_face_new=g2, item2_pass=bool(g2["n"] and g2["pct"] >= 80.0), item3_multi_or_edge=p3, item3_pass=bool(p3["n"] and p3["diff_pp"] >= 10.0), complete=all(R[(p, c)] is not None for p in ("old", "new") for c in cells),
                       n_both_done=len(both), n_total=len(cells))
    o = Path("results/phase_3_11/analysis") / f"cover311_{a.set}_{a.pools[1]}.json"; o.parent.mkdir(parents=True, exist_ok=True); tmp = o.with_name(o.name + ".tmp"); tmp.write_text(json.dumps(out, indent=1, default=dict)); os.replace(tmp, o)
    print("status", {k: dict(v) for k, v in out["status"].items()})
    print("| group | n | old covered | new covered | new-only / old-only | p |"); print("|---|---:|---:|---:|---:|---:|")
    for gname in groups:
        r = out["rates"][gname]; pp = out["paired"][gname]; print(f"| {gname} | {pp['n']} | {r['old']['covered']['k']} ({r['old']['covered']['pct']} %) | {r['new']['covered']['k']} ({r['new']['covered']['pct']} %) | {pp['new_only']} / {pp['old_only']} | {pp['p_mcnemar']} |")
    print("single-tip face transition (verified):", {p: out["rates"]["single_tip"][p]["face_verified"] for p in ("old", "new")}); print("gate", out["gate"]); print("families", {k: dict(v) if isinstance(v, Counter) else v for k, v in out["families"].items()}); print("cost", out["cost"], "route loss", out["route_loss"])


if __name__ == "__main__":
    main()
