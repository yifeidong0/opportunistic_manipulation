"""Version-matched training subsets for the v2-vs-v3 data comparison (user request 2026-11-29 15:00).
count : transitions per collection version (root json phase61.variant.collection_version, absent = v1), from the branch-store indices
        (scenes[].n_rec), cheap enough for a polling trigger.
build : from the outcome-model shards (scripts/v61/shard61.py, rebuilt first), per cell the samples of v3 roots and of v2 roots; per-cell quota
        q_c = min(n_v3_c, n_v2_c, cap) with the largest common cap such that sum_c q_c <= --total ("water filling": every cell as close to
        equal as the data allow); both subsets use the same q_c per cell, so they differ only in the collection version. Cells with little v2
        data (the pairs v2 could hardly collect) therefore contribute equally little v3 data. train61 --subset takes the first q_c samples of the listed roots per cell in (root, decision, candidate) order.
  python scripts/v61/subset61.py count
  python scripts/v61/subset61.py build --total 300000   -> results/phase_6_1/subsets/{v2,v3}_300k.json"""
import argparse, glob, json, os
from pathlib import Path

import torch

D = Path("results/phase_6_1/data"); SH = Path("results/phase_6_1/shards"); OUT = Path("results/phase_6_1/subsets")


def versions():
    V = {}
    for f in glob.glob(str(D / "rec" / "*" / "*" / "T61" / "root_*.json")):
        if f.endswith("_goal.json"):
            continue
        p = Path(f); R = json.loads(p.read_text()); V[(p.parts[-4], p.parts[-3], int(R["root"]))] = ((R.get("phase61") or {}).get("variant") or {}).get("collection_version", "v1")
    return V


def count(a):
    V = versions(); n = {}
    for ix in glob.glob(str(D / "br" / "*" / "*" / "j*" / "index.json")):
        p = Path(ix); c, t = p.parts[-4], p.parts[-3]; I = json.loads(p.read_text())
        for sc in I.get("scenes", []):
            v = V.get((c, t, int(sc["root"])))
            if v:
                n[v] = n.get(v, 0) + int(sc.get("n_rec", 0))
    print(json.dumps(n)); return n


def build(a):
    V = versions(); avail = {}
    for f in sorted(SH.glob("*.pt")):
        S = torch.load(f, weights_only=False); c = S["cell"]; per = {}
        for y in S["Y"]:
            v = V.get((c, y["task"], int(y["root"])))
            if v in ("v2", "v3"):
                d = per.setdefault(v, dict(n=0, roots=set())); d["n"] += 1; d["roots"].add((y["task"], int(y["root"])))
        avail[c] = per
    n3 = {c: min(p.get("v3", {}).get("n", 0), p.get("v2", {}).get("n", 0)) for c, p in avail.items()}; lo, hi = 0, max(n3.values())   # joint availability: identical per-cell quotas in both sets
    while lo < hi:                                                                                  # largest cap with sum(min(n3, cap)) <= total
        mid = (lo + hi + 1) // 2
        if sum(min(n, mid) for n in n3.values()) <= a.total:
            lo = mid
        else:
            hi = mid - 1
    cap = lo; q = {c: min(n, cap) for c, n in n3.items()}; OUT.mkdir(parents=True, exist_ok=True); tag = f"{a.total // 1000}k"
    for v in ("v3", "v2"):
        cells = {c: dict(n=min(q[c], avail[c].get(v, {}).get("n", 0)), roots=sorted(avail[c].get(v, {}).get("roots", set()))) for c in avail if q[c] > 0}
        tot = sum(x["n"] for x in cells.values()); info = dict(version=v, total=tot, target=a.total, cap=cap, cells_used=len(cells), cells_short=sum(1 for c in cells if cells[c]["n"] < q[c]),
                                                          quota_min=min(q[c] for c in cells), quota_max=max(q[c] for c in cells))
        out = OUT / f"{v}_{tag}.json"; t = Path(str(out) + ".tmp"); t.write_text(json.dumps(dict(info=info, cells=cells))); os.replace(t, out); print(out, json.dumps(info))


def build_full(a):
    """full: model v3 on ALL v3 samples (natural per-cell distribution); model v2 on the same total of v2 samples, per cell min(n_v3_c, n_v2_c)
    and the remaining deficit water-filled over the cells with spare v2 samples (closest per-cell match to the v3 set). If v3 has more
    samples than v2, both are capped at the v2 total (v3 water-filled)."""
    V = versions(); avail = {}
    for f in sorted(SH.glob("*.pt")):
        S = torch.load(f, weights_only=False); c = S["cell"]; per = {}
        for y in S["Y"]:
            v = V.get((c, y["task"], int(y["root"])))
            if v in ("v2", "v3"):
                d = per.setdefault(v, dict(n=0, roots=set())); d["n"] += 1; d["roots"].add((y["task"], int(y["root"])))
        avail[c] = per
    n = {v: {c: p.get(v, {}).get("n", 0) for c, p in avail.items()} for v in ("v2", "v3")}; total = min(sum(n["v3"].values()), sum(n["v2"].values()))

    def fill(base, room, need):                                                                    # largest common extra e with sum(min(room, e)) <= need
        lo, hi = 0, max(room.values()) if room else 0
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if sum(min(r, mid) for r in room.values()) <= need:
                lo = mid
            else:
                hi = mid - 1
        return {c: base[c] + min(room[c], lo) for c in base}
    q3 = fill({c: 0 for c in n["v3"]}, n["v3"], total)
    b2 = {c: min(q3[c], n["v2"][c]) for c in q3}; q2 = fill(b2, {c: n["v2"][c] - b2[c] for c in b2}, total - sum(b2.values()))
    OUT.mkdir(parents=True, exist_ok=True)
    for v, q in (("v3", q3), ("v2", q2)):
        cells = {c: dict(n=q[c], roots=sorted(avail[c].get(v, {}).get("roots", set()))) for c in q if q[c] > 0}
        info = dict(version=v, total=sum(x["n"] for x in cells.values()), target=total, cells_used=len(cells), per_cell_min=min(x["n"] for x in cells.values()), per_cell_max=max(x["n"] for x in cells.values()))
        out = OUT / f"{v}_full.json"; t = Path(str(out) + ".tmp"); t.write_text(json.dumps(dict(info=info, cells=cells))); os.replace(t, out); print(out, json.dumps(info))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["count", "build", "full"]); ap.add_argument("--total", type=int, default=300000); a = ap.parse_args()
    dict(count=count, build=build, full=build_full)[a.mode](a)
