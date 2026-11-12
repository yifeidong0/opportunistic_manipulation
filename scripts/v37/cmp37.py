"""Phase 3.7 paired comparison of controllers on common trial ids (exact McNemar on discordant pairs), overall / per stratum / fixture.
Records: results/phase_3_7/eval/<set>/<ctrl>/*.json, or results/phase_3_6/eval/<set>/<ctrl>/ for frozen Phase 3.6 controllers (ours36 etc.).
  python scripts/v37/cmp37.py --set smoke --a ours36 --b ours36_cf [--ids jobs/p37_prefix48_ids.txt] [--json out.json]"""
import argparse, glob, json
from collections import Counter, defaultdict
from pathlib import Path
from scipy.stats import binomtest


def load(set_, ctrl, ids=None):
    roots = [f"results/phase_3_7/eval/{set_}/{ctrl}", f"results/phase_3_6/eval/{set_}/{ctrl}"]; out = {}
    for r in roots:
        for f in glob.glob(f"{r}/*.json"):
            d = json.load(open(f)); out.setdefault(d["id"], d)
    return {k: v for k, v in out.items() if ids is None or k in ids}


def mcnemar(a, b):
    return binomtest(a, a + b, 0.5).pvalue if a + b else 1.0


def table(A, B, name_a, name_b, key="success"):
    common = sorted(set(A) & set(B)); rows = []
    def row(label, ids):
        if not ids: return
        sa = sum(bool(A[i][key]) for i in ids); sb = sum(bool(B[i][key]) for i in ids); ab = sum(bool(A[i][key]) and not B[i][key] for i in ids); ba = sum((not A[i][key]) and bool(B[i][key]) for i in ids)
        la = Counter(str(A[i]["reason"]) for i in ids if not A[i][key]); lb = Counter(str(B[i]["reason"]) for i in ids if not B[i][key])
        rows.append(dict(label=label, n=len(ids), a=sa, b=sb, delta_pp=round(100 * (sb - sa) / len(ids), 1), a_only=ab, b_only=ba, p=round(mcnemar(ab, ba), 3), lost_a=la.get("cube_lost", 0), lost_b=lb.get("cube_lost", 0)))
    row("ALL", common)
    for s in sorted({(A[i]["family"], str(A[i].get("stratum"))) for i in common}): row(f"{s[0]}/{s[1]}", [i for i in common if (A[i]["family"], str(A[i].get("stratum"))) == s])
    row("face strata", [i for i in common if A[i].get("stratum") == "face"])
    for fx in sorted({str(A[i].get("constraint")) for i in common}): row(f"fixture {fx}", [i for i in common if str(A[i].get("constraint")) == fx])
    return dict(a=name_a, b=name_b, key=key, n_a=len(A), n_b=len(B), common=len(common), rows=rows)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--set", default="smoke"); ap.add_argument("--a", required=True); ap.add_argument("--b", required=True); ap.add_argument("--ids", default=None); ap.add_argument("--json", default=None); ap.add_argument("--key", default="success"); a = ap.parse_args()
    ids = set(l.strip() for l in open(a.ids) if l.strip()) if a.ids else None; A = load(a.set, a.a, ids); B = load(a.set, a.b, ids); T = table(A, B, a.a, a.b, a.key)
    print(f"{a.a} ({len(A)}) vs {a.b} ({len(B)}), common {T['common']}, key {a.key}")
    for r in T["rows"]: print(f"  {r['label']:28s} n={r['n']:4d}  {a.a} {r['a']:3d}  {a.b} {r['b']:3d}  Δ {r['delta_pp']:+6.1f} pp  A-only/B-only {r['a_only']}/{r['b_only']}  p={r['p']:.3f}  lost {r['lost_a']}/{r['lost_b']}")
    if a.json: Path(a.json).write_text(json.dumps(T, indent=1))


if __name__ == "__main__":
    main()
