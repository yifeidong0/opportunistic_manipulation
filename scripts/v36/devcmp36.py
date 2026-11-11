"""Paired development comparison of two controllers on one Phase 3.6 evaluation set.
  OMP_NUM_THREADS=1 python scripts/v36/devcmp36.py --set smoke --a ours36 --b ours36_w32 [--ids-file f]
Per-stratum paired successes (ALL, family/stratum, constraint, height_mm), exact McNemar, end reasons, pending counts."""
import argparse, collections, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent)); from analyze36 import E, load, mcnemar, p_s


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--set", default="smoke"); ap.add_argument("--a", required=True); ap.add_argument("--b", required=True); ap.add_argument("--ids-file", default=None); a = ap.parse_args()
    dA, dB = E / a.set / a.a, E / a.set / a.b
    for d in (dA, dB):
        if not d.is_dir():
            print(f"pending: {d} absent")
    A = load(dA); B = load(dB); ids = set(A) & set(B)
    if a.ids_file:
        want = set(Path(a.ids_file).read_text().split()); ids = {i for i in ids if A[i].get("id") in want or i in want}
    ids = sorted(ids); strata = collections.defaultdict(list)
    for i in ids:
        r = A[i]; strata[f"stratum {r['family']}/{r.get('stratum')}"].append(i); strata[f"constraint {r.get('constraint')}"].append(i); strata[f"height_mm {int(round(1000 * (r.get('height_m') or 0.0)))}"].append(i)
    strata["ALL"] = ids
    for s, L in sorted(strata.items(), key=lambda kv: (kv[0] != "ALL", kv[0])):
        ka = sum(int(A[i]["success"]) for i in L); kb = sum(int(B[i]["success"]) for i in L); w = sum(int(A[i]["success"] and not B[i]["success"]) for i in L); l = sum(int(B[i]["success"] and not A[i]["success"]) for i in L)
        ra = collections.Counter(str(A[i].get("reason")) for i in L if not A[i]["success"]); rb = collections.Counter(str(B[i].get("reason")) for i in L if not B[i]["success"])
        print(f"{s:34s} n={len(L):4d}  {a.a} {ka:4d}  {a.b} {kb:4d}  Δ {100 * (ka - kb) / max(len(L), 1):+5.1f} pp  A-only/B-only {w}/{l}  p={p_s(mcnemar(w, l))}   reasons {a.a} {dict(ra.most_common(4))} | {a.b} {dict(rb.most_common(4))}")
    print(f"records: {a.a} {len(A)}, {a.b} {len(B)}, common {len(ids)}; pending in {a.b} (in {a.a} only): {len(set(A) - set(B))}; pending in {a.a} (in {a.b} only): {len(set(B) - set(A))}")


if __name__ == "__main__":
    main()
