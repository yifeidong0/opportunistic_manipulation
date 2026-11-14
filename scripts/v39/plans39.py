"""Phase 3.9 video plans (curated qualitative evidence, never a rate), consumed by scripts/v36/mosaic36.py --plan <plan.json> and rendered by
scripts/v39/video39.py (job files from mosaic36 are rewritten to video39). Records: results/phase_3_9/eval/<set>/<ctrl>/<id>.json.
  compare <name> <set> <ctrl...>   same trial per row; rows where the LAST controller succeeds and the first fails first, then the reverse, then the rest (hash order)
  mosaic <name> <ctrl> <set...>    3 x 3: panels 1-6 training-split object and tool, 7-9 test-split object or tool; per panel 2/3 successes then 1/3 failures
  overview <name> <ctrl> <set...>  2 x 3: reorientation / reposition / repose; top clean, bottom contact-annotated, same episode
  probe <name> <ctrl>              physics probe: one row per base trial, columns light / nominal / heavy physics (set drprobe)
  geom <name> <ctrl>               same DEV39 trial per row with one convex hull per object vs the convex decomposition (RESULTS §7)"""
import hashlib, json, sys
from pathlib import Path

sys.path.insert(0, "scripts/v36"); sys.path.insert(0, "scripts/v38")
import plans36 as P
import plans38

METHOD = dict(plans38.METHOD)
METHOD.update({"ours38b_s": "Ours38b — Phase 3.8 hybrid (MPC36 anchor + gated macro-model routes, fixture-leaning models)",
               "hyb39_top99": "Variant — ours38b with the tick model scoring every route candidate (no macro shortlist)",
               "hyb39_sig10": "Variant — ours38b with a looser route gate (spread threshold 1.0)",
               "hyb39_gopt": "Variant — ours38b with each tool's capability-optimized grasp",
               "hyb39_m39": "Variant — ours38b with models retrained on randomized multi-grasp play (l1_39 / l2_39)",
               "hyb38b_orc": "PRIVILEGED — ours38b with routes ranked by simulated outcome (diagnostic, not deployable)",
               "hyb39_gopt_orc": "PRIVILEGED — ours39 configuration with routes ranked by simulated outcome (diagnostic, not deployable)"})
D = Path("docs/cross_effector_wm_3_9"); MAN = {t["id"]: t for t in json.load(open(D / "MANIFEST_39_full.json"))["trials"]}; VO = Path("results/phase_3_9/videos")
if (D / "MANIFEST_39_drprobe.json").exists():
    MAN.update({t["id"]: t for t in json.load(open(D / "MANIFEST_39_drprobe.json"))["trials"]})
try:
    C39 = json.load(open(D / "CONTROLLERS_39.json"))
    for k, v in C39.items():
        if k.startswith("ours39") and k not in METHOD:
            METHOD[k] = "Ours (Phase 3.9) — " + v.get("short", k)
except FileNotFoundError:
    pass


def rec_path(st, ctrl, tid):
    return f"results/phase_3_9/eval/{st}/{ctrl}/{tid}.json"


def ids_of(st):
    f = {"dev39": "DEV39_ids.txt", "locked39": "LOCKED39_ids.txt", "drprobe": "DRPROBE39_ids.txt"}[st]; return [l.strip() for l in open(D / f) if l.strip()]


def write(name, plan):
    out = VO / name; out.mkdir(parents=True, exist_ok=True); plan = dict(plan, name=name, out=str(out)); (out / "plan.json").write_text(json.dumps(plan, indent=1)); print(name, "->", out / "plan.json")


def compare(name, st, ctrls, max_slots=36):
    rows = []
    for tid in ids_of(st):
        R_ = [json.load(open(rec_path(st, c, tid))) if Path(rec_path(st, c, tid)).exists() else None for c in ctrls]
        if all(P.valid(r) for r in R_):
            rows.append((tid, R_))
    h = lambda t: hashlib.sha256((t + ":39vid").encode()).hexdigest()
    rows.sort(key=lambda x: (0 if (x[1][-1]["success"] and not x[1][0]["success"]) else 1 if (x[1][0]["success"] and not x[1][-1]["success"]) else 2, h(x[0]))); N = min(len(rows), max_slots); assert N >= 1
    n1 = sum(1 for _, R_ in rows if R_[-1]["success"] and not R_[0]["success"]); n2 = sum(1 for _, R_ in rows if R_[0]["success"] and not R_[-1]["success"])
    write(name, dict(title="compare", style="slimforce", cols=len(ctrls), columns=[dict(title=METHOD.get(c, c), set=st, ctrl=c) for c in ctrls],
                     rows=[[dict(set=st, ctrl=c, id=tid, rec=rec_path(st, c, tid), label=P.lab(r, f"{c}: ")) for c, r in zip(ctrls, R_)] for tid, R_ in rows[:N]],
                     rule=f"same {st} trial (same start, goal, randomized physics; grasp as each controller uses it) per row under {' / '.join(ctrls)}; first the {n1} trials where {ctrls[-1]} succeeds and {ctrls[0]} fails, then the {n2} reverse, then the rest (hash order); {len(rows)} common valid trials, {N} shown"))


def geom(name, ctrl, max_slots=12, max_fill=0.75):
    """Same DEV39 trial per row with one convex hull per object (set dev39, records of §5) and with the convex decomposition (set
    dev39_decomp, RESULTS §7), strongly concave objects only (hull fill < max_fill); rows whose outcome differs first (decomposition succeeds
    first, then the reverse), then the rest, hash order."""
    fill = {r["asset"]: r["hull_fill"] for r in json.load(open("results/object_decomp/audit.json"))["rows"]}; rows = []
    for tid in ids_of("dev39"):
        if fill.get(MAN[tid]["asset"], 1.0) >= max_fill:
            continue
        R_ = [json.load(open(p)) if Path(p).exists() else None for p in (rec_path("dev39", ctrl, tid), rec_path("dev39_decomp", ctrl, tid))]
        if all(P.valid(r) for r in R_):
            rows.append((tid, R_))
    h = lambda t: hashlib.sha256((t + ":39geom").encode()).hexdigest()
    rows.sort(key=lambda x: (0 if (x[1][1]["success"] and not x[1][0]["success"]) else 1 if (x[1][0]["success"] and not x[1][1]["success"]) else 2, h(x[0]))); N = min(len(rows), max_slots); assert N >= 1
    n1 = sum(1 for _, R_ in rows if R_[1]["success"] and not R_[0]["success"]); n2 = sum(1 for _, R_ in rows if R_[0]["success"] and not R_[1]["success"])
    tags = ("one convex hull (pre-fix): ", "convex pieces: ")
    write(name, dict(title="compare", style="slimforce", cols=2, columns=[dict(title=f"{METHOD.get(ctrl, ctrl)} — object collision: one convex hull (all runs before 2026-11-14)", set="dev39", ctrl=ctrl),
                                                                           dict(title=f"{METHOD.get(ctrl, ctrl)} — object collision: convex decomposition (fixed)", set="dev39_decomp", ctrl=ctrl)],
                     rows=[[dict(set=s_, ctrl=ctrl, id=tid, rec=rec_path(s_, ctrl, tid), label=P.lab(r, tg)) for s_, r, tg in zip(("dev39", "dev39_decomp"), R_, tags)] for tid, R_ in rows[:N]],
                     rule=f"{ctrl}; same DEV39 trial per row (same start, goal, randomized physics, grasp, seed 0) with the object colliding as one convex hull (left) and as its convex decomposition (right); strongly concave objects only (decomposition fills < {max_fill} of the hull); first the {n1} trials that succeed only with the decomposition, then the {n2} that succeed only with the hull, then the rest (hash order); {len(rows)} qualifying trials, {N} shown"))


def mosaic(name, ctrl, sets, target_s=420.0):
    items = []
    for st in sets:
        for tid in ids_of(st):
            f = Path(rec_path(st, ctrl, tid))
            if f.exists():
                r = json.load(open(f)); c = MAN[tid]["cell"]
                if P.valid(r):
                    items.append((tid, r, c.get("target") == "train" and c.get("tool") == "train", st))
    key = lambda it: (round(1000 * float(it[1].get("height_m") or 0)), it[1]["asset"], it[1]["tool"]); seen = [it for it in items if it[2]]; held = [it for it in items if not it[2]]
    po = P.deal([it for it in seen if it[1]["success"]], 6, key) + P.deal([it for it in held if it[1]["success"]], 3, key); pf = P.deal([it for it in seen if not it[1]["success"]], 6, key) + P.deal([it for it in held if not it[1]["success"]], 3, key)
    best = P.fit_slots(po, pf, target_s, lambda it: it[1]); assert best is not None, "not enough episodes for a full 3x3 mosaic"; N, n_ok, cols, enc = best
    titles = ["training-split object and tool"] * 6 + ["test-split object or tool (assets played in earlier phases; starts, goals, physics and most grasps new)"] * 3
    write(name, dict(title="main", style="slimforce", panels=[dict(title=titles[j], episodes=[dict(set=it[3], ctrl=ctrl, id=it[0], rec=rec_path(it[3], ctrl, it[0]), label=P.lab(it[1])) for it in cols[j][:N]]) for j in range(9)],
                     rule=f"{METHOD.get(ctrl, ctrl)} ({ctrl}) on {' + '.join(sets)}; per panel {n_ok} successes then {N - n_ok} failures, distinct counted episodes dealt round robin over (fixture height, object, tool); curated, never a rate"))


def overview(name, ctrl, sets, n_ok=4, n_fail=2):
    fams = ("reorientation", "reposition", "repose"); cols = []; h = lambda t: hashlib.sha256((t + ":39ov").encode()).hexdigest()
    for fam in fams:
        R = []
        for st in sets:
            for tid in ids_of(st):
                f = Path(rec_path(st, ctrl, tid))
                if MAN[tid]["family"] == fam and f.exists():
                    r = json.load(open(f))
                    if P.valid(r):
                        R.append((tid, r, st))
        R.sort(key=lambda x: h(x[0])); pick = []
        for want, n in ((True, n_ok), (False, n_fail)):
            by = {}
            for x in R:
                if bool(x[1]["success"]) == want:
                    by.setdefault(x[1].get("constraint") or "none", []).append(x)
            ks = sorted(by); got = []
            while len(got) < n and any(by[k] for k in ks):
                for k in ks:
                    if by[k] and len(got) < n:
                        got.append(by[k].pop(0))
            assert len(got) == n, f"{fam}: only {len(got)} of {n}"; pick += got
        cols.append(pick)
    N = n_ok + n_fail
    rows = [[dict(set=c[k][2], ctrl=ctrl, id=c[k][0], rec=rec_path(c[k][2], ctrl, c[k][0]), style=stl, label=P.lab(c[k][1], "clean: " if stl == "clean" else "contact forces: ")) for stl in ("clean", "slimforce") for c in cols] for k in range(N)]
    write(name, dict(title="overview 2x3", style="slimforce", cols=3, columns=[dict(title=f"{f} — {s}", set=sets[0], ctrl=ctrl) for s in ("clean", "contact-annotated") for f in fams], rows=rows,
                     rule=f"{METHOD.get(ctrl, ctrl)} ({ctrl}); columns reorientation / reposition / repose; top clean, bottom the same episode with simulated effector and fixture forces; per column {n_ok} successes then {n_fail} failures in sha256(id + ':39ov') order dealt over fixture type"))


def probe(name, ctrl):
    base = json.load(open(D / "MANIFEST_39_drprobe.json"))["base"]; rows = []
    for b in base:
        R_ = [(f"{b}@{s}", rec_path("drprobe", ctrl, f"{b}@{s}")) for s in ("light", "nominal", "heavy")]
        if all(Path(p).exists() and P.valid(json.load(open(p))) for _, p in R_):
            rows.append([dict(set="drprobe", ctrl=ctrl, id=i, rec=p, label=P.lab(json.load(open(p)), f"{i.split('@')[1]}: ")) for i, p in R_])
    write(name, dict(title="compare", style="slimforce", cols=3, columns=[dict(title=f"{s} physics", set="drprobe", ctrl=ctrl) for s in ("light / slippery", "nominal (Phase 3.8)", "heavy / grippy")], rows=rows,
                     rule=f"{METHOD.get(ctrl, ctrl)} ({ctrl}); each row one DEV39 trial (same start, goal, grasp, object scale) under three physics settings (MANIFEST_39_drprobe.json); all {len(rows)} probe trials shown"))


if __name__ == "__main__":
    cmd, name = sys.argv[1], sys.argv[2]
    if cmd == "compare":
        compare(name, sys.argv[3], sys.argv[4:])
    elif cmd == "mosaic":
        mosaic(name, sys.argv[3], sys.argv[4:])
    elif cmd == "geom":
        geom(name, sys.argv[3])
    elif cmd == "overview":
        overview(name, sys.argv[3], sys.argv[4:])
    else:
        probe(name, sys.argv[3])
