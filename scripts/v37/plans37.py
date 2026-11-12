"""Phase 3.7 same-trial comparison plans (curated qualitative evidence, never a rate): the same SMOKE36 trial under two or three controllers,
frozen ours36 records from results/phase_3_6/eval, Phase 3.7 controllers from results/phase_3_7/eval (explicit rec paths in the plan, consumed by
scripts/v36/mosaic36.py --mode compare and scripts/v36/video36.py grid). Rows: first-controller success & second failure first, then the reverse,
then the rest; optional --ids restricts to the 48 prefix.
  python scripts/v37/plans37.py --ctrls ours36 ours36_cf hmlp37 --name cmp37 --max-slots 10 [--ids jobs/p37_prefix48_ids.txt]"""
import argparse, json, sys
from pathlib import Path

sys.path.insert(0, "scripts/v36")
import plans36 as P

METHOD = dict(P.METHOD, ours36="Frozen Phase 3.6 — filtered candidates + tick-level model W36-G", ours36_cf="Flat + contact feedback — ours36 with the bounded event-guarded executor", hmlp37="Ours (hierarchy) — L2 ensemble depth-2 macro cost + L1 + contact feedback",
              hdiff37="Ours (hierarchy, diffusion L2) — depth-2 macro cost + L1 + contact feedback", flath2_cf="Flat depth-2 — tick-level two-step look-ahead + contact feedback")


def rec_path(set_, ctrl, tid):
    return f"results/phase_3_{'6' if ctrl == 'ours36' else '7'}/eval/{set_}/{ctrl}/{tid}.json"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ctrls", nargs="+", required=True); ap.add_argument("--set", default="smoke"); ap.add_argument("--name", required=True); ap.add_argument("--max-slots", type=int, default=10); ap.add_argument("--ids", default=None); ap.add_argument("--style", default="slimforce"); a = ap.parse_args()
    ids = set(l.strip() for l in open(a.ids) if l.strip()) if a.ids else None; M = {t["id"]: t for t in json.load(open(P.D / f"MANIFEST_36_{a.set}.json"))["trials"]}; out = Path("results/phase_3_7/videos") / a.name; out.mkdir(parents=True, exist_ok=True); rows = []
    for tid in M:
        if ids is not None and tid not in ids: continue
        R_ = []
        for c in a.ctrls:
            f = Path(rec_path(a.set, c, tid)); R_.append(json.load(open(f)) if f.exists() else None)
        if all(P.valid(r) for r in R_): rows.append((tid, R_))
    rows.sort(key=lambda x: (0 if (x[1][0]["success"] and not x[1][1]["success"]) else 1 if (x[1][1]["success"] and not x[1][0]["success"]) else 2, x[0])); N = min(len(rows), a.max_slots); assert N >= 1, "no common valid trials"
    plan = dict(name=a.name, out=str(out), title="compare", style=a.style, cols=len(a.ctrls), columns=[dict(title=METHOD.get(c, c), set=a.set, ctrl=c) for c in a.ctrls],
                rows=[[dict(set=a.set, ctrl=c, id=tid, rec=rec_path(a.set, c, tid), label=P.lab(r, f"{METHOD.get(c, c).split(' ')[0]}: ")) for c, r in zip(a.ctrls, R_)] for tid, R_ in rows[:N]],
                rule=f"same {a.set} trial per row under {' / '.join(a.ctrls)} (columns); rows where {a.ctrls[0]} succeeds and {a.ctrls[1]} fails first, then the reverse, then the rest; {len(rows)} common valid trials")
    (out / "plan.json").write_text(json.dumps(plan, indent=1)); print(a.name, "rows", N, "of", len(rows), "->", out / "plan.json")


if __name__ == "__main__":
    main()
