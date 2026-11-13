"""Phase 3.8 same-trial comparison plans (curated qualitative evidence, never a rate): the same SMOKE38_DEV trial under two or three controllers
(records in results/phase_3_8/eval/dev/<ctrl>/<id>.json; explicit rec paths, consumed by scripts/v36/mosaic36.py --mode compare and
scripts/v38/video38.py grid). Rows ordered by a frozen rule: trials where the LAST controller succeeds and the first fails, then the reverse, then
the rest, each group in hash order of the id. --ids restricts to the development prefix.
  python scripts/v38/plans38.py --ctrls ours36 flat38_r2 ours38_r2 --name cmp38 --max-slots 36 --ids docs/cross_effector_wm_3_8/PREFIX72_dev_ids.txt"""
import argparse, hashlib, json, sys
from pathlib import Path

sys.path.insert(0, "scripts/v36")
import plans36 as P

METHOD = {"ours36": "Reference — frozen Phase 3.6 controller (W36-G + MPC36)", "flat38": "Flat v38 (r1) — closed-loop primitives + tick-model imagination", "flat38_r2": "Flat v38 — closed-loop primitives + tick-model (L1-38) imagination", "flat38_r3": "Flat v38 (optimistic spread) — primitives + L1-38 imagination",
          "ours38": "Hierarchy v38 (r1) — macro model depth-2 search + L1-38 refinement", "ours38_r2": "Hierarchy v38 — macro model (L2-38) depth-2 search + L1-38 refinement", "l1seq38_r2": "Sequence search v38 — two-primitive L1-38 imagination", "orc38": "PRIVILEGED — same proposals ranked by simulator execution"}
METHOD.update({"flat38_r5": "Flat v38 — closed-loop primitives + tick-model (L1-38) imagination, round-5 models",
               "ours38_r5": "Hierarchy v38 — macro model (L2-38) depth-2 search + L1-38 refinement, round-5 models",
               "hyb38": "Ours (Phase 3.8) — Phase 3.6 local MPC anchor + uncertainty-gated macro-model contact routes (hyb38)",
               "hyb38_w36": "Hybrid, exact Phase 3.6 anchor model + the same gated routes (hyb38_w36)",
               "ours38b_s": "Ours38b — the Phase 3.8 hybrid with wm38b (fixture-leaning play only)",
               "ours38b_all_s": "Ours38b-all — the Phase 3.8 hybrid with wm38b-all (all play + fixture-leaning play)"})
MAN = {t["id"]: t for t in json.load(open("docs/cross_effector_wm_3_8/MANIFEST_38_full.json"))["trials"]}


def rec_path(ctrl, tid):
    return f"results/phase_3_8/eval/dev/{ctrl}/{tid}.json"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ctrls", nargs="+", required=True); ap.add_argument("--name", required=True); ap.add_argument("--max-slots", type=int, default=36); ap.add_argument("--ids", default=None); ap.add_argument("--style", default="slimforce"); a = ap.parse_args()
    ids = [l.strip() for l in open(a.ids) if l.strip()] if a.ids else list(MAN); out = Path("results/phase_3_8/videos") / a.name; out.mkdir(parents=True, exist_ok=True); rows = []
    for tid in ids:
        R_ = []
        for c in a.ctrls:
            f = Path(rec_path(c, tid)); R_.append(json.load(open(f)) if f.exists() else None)
        if all(r is not None and P.valid(r) for r in R_):
            rows.append((tid, R_))
    h = lambda t: hashlib.sha256((t + ":38vid").encode()).hexdigest()
    rows.sort(key=lambda x: (0 if (x[1][-1]["success"] and not x[1][0]["success"]) else 1 if (x[1][0]["success"] and not x[1][-1]["success"]) else 2, h(x[0]))); N = min(len(rows), a.max_slots); assert N >= 1, "no common valid trials"
    plan = dict(name=a.name, out=str(out), title="compare", style=a.style, cols=len(a.ctrls), columns=[dict(title=METHOD.get(c, c), set="dev38", ctrl=c) for c in a.ctrls],
                rows=[[dict(set="dev38", ctrl=c, id=tid, rec=rec_path(c, tid), label=P.lab(r, f"{METHOD.get(c, c).split(' ')[0]}: ")) for c, r in zip(a.ctrls, R_)] for tid, R_ in rows[:N]],
                rule=f"same SMOKE38_DEV trial per row under {' / '.join(a.ctrls)}; rows where {a.ctrls[-1]} succeeds and {a.ctrls[0]} fails first, then the reverse, then the rest (hash order inside groups); {len(rows)} common valid trials, {N} shown")
    (out / "plan.json").write_text(json.dumps(plan, indent=1)); print(a.name, "rows", N, "of", len(rows), "->", out / "plan.json")


def mosaic(ctrl, name, target_s=420.0, style="slimforce"):
    """3x3 main mosaic of one controller on all SMOKE38_DEV records (plans36 'main' rule with Phase 3.8 record paths): panels 1-6 trials whose target
    AND tool are training-split (manifest cell), panels 7-9 trials with a test-split target or tool; per panel the first two thirds successes, then
    failures; inside a panel episodes dealt round robin over (fixture height, object, tool). Curated qualitative evidence, never a rate."""
    ids = [l.strip() for l in open("docs/cross_effector_wm_3_8/SMOKE38_DEV_ids.txt") if l.strip()]; items = []
    for tid in ids:
        f = Path(rec_path(ctrl, tid))
        if f.exists():
            r = json.load(open(f)); c = MAN[tid]["cell"]
            if P.valid(r):
                items.append((tid, r, c.get("target") == "train" and c.get("tool") == "train"))
    key = lambda it: (round(1000 * float(it[1].get("height_m") or 0)), it[1]["asset"], it[1]["tool"]); seen = [it for it in items if it[2]]; held = [it for it in items if not it[2]]
    po = P.deal([it for it in seen if it[1]["success"]], 6, key) + P.deal([it for it in held if it[1]["success"]], 3, key); pf = P.deal([it for it in seen if not it[1]["success"]], 6, key) + P.deal([it for it in held if not it[1]["success"]], 3, key)
    best = P.fit_slots(po, pf, target_s, lambda it: it[1]); assert best is not None, "not enough episodes for a full 3x3 mosaic"; N, n_ok, cols, enc = best
    titles = ["training-split object and tool"] * 6 + ["test-split object or tool (played goal-free in the development rounds; not unseen)"] * 3
    out = Path("results/phase_3_8/videos") / name; out.mkdir(parents=True, exist_ok=True)
    plan = dict(name=name, out=str(out), title="main", style=style, panels=[dict(title=titles[j], episodes=[dict(set="dev38", ctrl=ctrl, id=it[0], rec=rec_path(ctrl, it[0]), label=P.lab(it[1])) for it in cols[j][:N]]) for j in range(9)],
                rule=f"{METHOD.get(ctrl, ctrl)} ({ctrl}) on SMOKE38_DEV; panels 1-6 training-split object and tool, 7-9 test-split object or tool (manifest cells; these objects and tools were played goal-free during the development rounds, so they are not unseen); per panel {n_ok} successes then {N - n_ok} failures, distinct real episodes, dealt round robin over fixture height / object / tool; curated, never a rate; {len(items)} valid records ({len(seen)} training-split, {len(held)} test-split)")
    (out / "plan.json").write_text(json.dumps(plan, indent=1)); print(name, "slots", N, f"{enc:.0f} s", "->", out / "plan.json")


def overview(ctrl, name, n_ok=4, n_fail=2):
    """2 x 3 task / style overview (repository standard): columns reorientation / reposition / repose, top row clean (no force readouts), bottom
    row contact-annotated (simulated effector and fixture forces) of the SAME episode. Frozen rule: per family, valid SMOKE38_DEV records of ctrl in
    sha256(id + ':38ov') order, dealt round robin over fixture type (none, block, step, wall, rail); n_ok successes, then n_fail failures."""
    ids = [l.strip() for l in open("docs/cross_effector_wm_3_8/SMOKE38_DEV_ids.txt") if l.strip()]; fams = ("reorientation", "reposition", "repose"); cols = []
    h = lambda t: hashlib.sha256((t + ":38ov").encode()).hexdigest()
    for fam in fams:
        R = []
        for tid in sorted(ids, key=h):
            f = Path(rec_path(ctrl, tid))
            if MAN[tid]["family"] == fam and f.exists():
                r = json.load(open(f))
                if P.valid(r):
                    R.append((tid, r))
        pick = []
        for want, n in ((True, n_ok), (False, n_fail)):
            by = {}
            for tid, r in R:
                if bool(r["success"]) == want:
                    by.setdefault(r.get("constraint") or "none", []).append((tid, r))
            ks = sorted(by); got = []
            while len(got) < n and any(by[k] for k in ks):
                for k in ks:
                    if by[k] and len(got) < n:
                        got.append(by[k].pop(0))
            assert len(got) == n, f"{fam}: only {len(got)} of {n} {'successes' if want else 'failures'}"
            pick += got
        cols.append(pick)
    N = n_ok + n_fail; out = Path("results/phase_3_8/videos") / name; out.mkdir(parents=True, exist_ok=True)
    rows = [[dict(set="dev38", ctrl=ctrl, id=c[k][0], rec=rec_path(ctrl, c[k][0]), style=st, label=P.lab(c[k][1], ("clean: " if st == "clean" else "contact forces: "))) for st in ("clean", "slimforce") for c in cols] for k in range(N)]
    plan = dict(name=name, out=str(out), title="overview 2x3", style="slimforce", cols=3, columns=[dict(title=f"{f} — {s}", set="dev38", ctrl=ctrl) for s in ("clean", "contact-annotated") for f in fams], rows=rows,
                rule=f"{METHOD.get(ctrl, ctrl)} ({ctrl}); 2 x 3 overview: columns reorientation / reposition / repose; top row clean, bottom row the same episode with simulated effector and fixture force readouts; per column {n_ok} successes then {n_fail} failures in sha256(id:38ov) order dealt round robin over fixture type; curated, never a rate")
    (out / "plan.json").write_text(json.dumps(plan, indent=1)); print(name, "slots", N, "->", out / "plan.json")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "mosaic":
        mosaic(sys.argv[2], sys.argv[3])
    elif len(sys.argv) > 1 and sys.argv[1] == "overview":
        overview(sys.argv[2], sys.argv[3])
    else:
        main()
