"""How much did the one-convex-hull collision (all runs 2026-10-29 → 2026-11-14) change each benchmark object's geometry? Reads the cached
decompositions (src/opportunistic_play/objdecomp.py, results/object_decomp/<asset>/meta.json) for the 36 objects of the Phase 3.5–3.9
benchmarks and counts FULL39 trials per object. Near-convex = pieces fill >= 90 % of the hull and the hull surface lies within 5 mm of the scan
for 95 % of its area.
  python scripts/geom_audit.py [--json results/object_decomp/audit.json]"""
import argparse
import collections
import json
import os
from pathlib import Path

D = Path("results/object_decomp")
M = json.load(open("docs/cross_effector_wm_3_9/MANIFEST_39_full.json"))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--json", default=None); x = ap.parse_args()
    n = collections.Counter(t["asset"] for t in M["trials"]); rows = []
    for a in sorted(n):
        p = D / a / "meta.json"
        if not p.exists():
            rows.append(dict(asset=a, trials=n[a], status="MISSING")); continue
        m = json.loads(p.read_text())
        near = m["hull_fill"] >= 0.90 and m["hull_gap_p95_m"] <= 0.005
        rows.append(dict(asset=a, trials=n[a], status="ok", method=m["method"], n_parts=m["n_parts"], hull_fill=round(m["hull_fill"], 3),
                         gap_p95_mm=round(1000 * m["hull_gap_p95_m"], 1), gap_max_mm=round(1000 * m["hull_gap_max_m"], 1), near_convex=near))
    rows.sort(key=lambda r: r.get("hull_fill", 9))
    for r in rows:
        print(f"{r['asset'][:44]:44s} trials {r['trials']:3d}  " + (f"{r['method']:17s} pieces {r['n_parts']:2d}  hull fill {r['hull_fill']:.2f}  gap p95 {r['gap_p95_mm']:5.1f} mm  max {r['gap_max_mm']:5.1f} mm  {'near-convex' if r['near_convex'] else 'CONCAVE'}" if r["status"] == "ok" else "MISSING"))
    ok = [r for r in rows if r["status"] == "ok"]; conc = [r for r in ok if not r["near_convex"]]
    summ = dict(objects=len(rows), decomposed=len(ok), concave_objects=len(conc), trials=sum(n.values()), trials_concave=sum(r["trials"] for r in conc))
    print(summ)
    if x.json:
        p = Path(x.json); tmp = p.with_name(p.name + ".tmp"); tmp.write_text(json.dumps(dict(summary=summ, rows=rows), indent=1)); os.replace(tmp, p)


if __name__ == "__main__":
    main()
