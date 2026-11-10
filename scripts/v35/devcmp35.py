"""Paired development comparison of two controllers on one evaluation set (Phase 3.5 extension).
python scripts/v35/devcmp35.py --set smoke --a a1f --b a2r [--ids-file f] : per-stratum paired successes, exact McNemar, end reasons."""
import argparse, collections, glob, json, os
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent)); from analyze35 import mcnemar


def load(d):
    R = {}
    for f in glob.glob(f"{d}/*.json"):
        try:
            r = json.load(open(f))
        except Exception:
            continue
        r.pop("log", None); R[Path(f).stem] = r
    return R


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--set", default="smoke"); ap.add_argument("--a", required=True); ap.add_argument("--b", required=True); ap.add_argument("--ids-file", default=None); a = ap.parse_args()
    A = load(f"results/phase_3_5/eval/{a.set}/{a.a}"); B = load(f"results/phase_3_5/eval/{a.set}/{a.b}")
    ids = set(A) & set(B)
    if a.ids_file:
        want = set(Path(a.ids_file).read_text().split()); ids = {i for i in ids if A[i]["id"] in want or i in want}
    ids = sorted(ids); strata = collections.defaultdict(list)
    for i in ids:
        strata[f"{A[i]['family']}/{A[i].get('stratum')}"].append(i)
    strata["ALL"] = ids
    for s, L in sorted(strata.items()):
        ka = sum(int(A[i]["success"]) for i in L); kb = sum(int(B[i]["success"]) for i in L); w = sum(int(B[i]["success"] and not A[i]["success"]) for i in L); l = sum(int(A[i]["success"] and not B[i]["success"]) for i in L)
        ra = collections.Counter(str(A[i].get("reason")) for i in L if not A[i]["success"]); rb = collections.Counter(str(B[i].get("reason")) for i in L if not B[i]["success"])
        print(f"{s:22s} n={len(L):4d}  {a.a} {ka:4d}  {a.b} {kb:4d}  wins/losses {w}/{l}  p={mcnemar(w, l):.3f}   reasons {a.a} {dict(ra.most_common(4))} | {a.b} {dict(rb.most_common(4))}")
    pend = len(set(A) - set(B)); print(f"pending in {a.b}: {pend}")


if __name__ == "__main__":
    main()
