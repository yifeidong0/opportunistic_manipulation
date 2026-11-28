"""Phase 3.11 video plans (curated qualitative evidence, never a rate) from counted FINAL311 / DEV311 records
(results/phase_3_11/eval/<set>/<ctrl>/<id>.json), consumed by scripts/v36/mosaic36.py --plan and rendered by scripts/v311/video311.py
(kinematic replay of logged states, 1.0x, right sidebar with current / goal orientation, simulated force channels, 0.4 s white separators).
Valid = the evaluator's rule (logged, no initial collision, not an invalid start). Selection uses only the records on disk at plan time; the
final panel runs in a fixed sha order, so any prefix is an unselected subset.
  mosaic  <name> <ctrl> [set] [n_ok n_fail]   3 x 3: row 1 in-domain (ID), row 2 instance-OOD, row 3 category-OOD (three panels each);
                                              per panel n_ok successes then n_fail failures, distinct episodes dealt round robin over
                                              (fixture, object, tool); no start twice in the mosaic
  compare <name> <set> <ctrlA> <ctrlB> [k]    same trial per row under both controllers: up to k trials each where only B succeeds, only A
                                              succeeds, both succeed, both fail (sha order), in that order; counts of every category printed
  overview <name> <ctrl> [set]               2 x 3: reorientation / reposition / repose; top clean, bottom contact-annotated (same episode)
  python3 scripts/v311/plans311.py mosaic mos311 ours311 final 8 4 && python3 scripts/v36/mosaic36.py --plan results/phase_3_11/videos/mos311/plan.json --cap 600"""
import hashlib, json, sys
from pathlib import Path

sys.path.insert(0, "scripts/v39"); sys.path.insert(0, "scripts/v36"); sys.path.insert(0, "scripts/v38")
import plans39 as P39

D = Path("docs/cross_effector_wm_3_11"); MAN = {}
for f in ("MANIFEST_311_final.json", "MANIFEST_311_dev.json"):
    MAN.update({t["id"]: t for t in json.load(open(D / f))["trials"]})
C = json.load(open(D / "CONTROLLERS_311.json"))
METHOD = {"anchor311": "Historical anchor port (Phase 3.9/3.10 controller, original checkpoints)",
          "ours311": "Ours: H-G2 (hierarchical MPC; macro search + world-model check; dual-graph play)",
          "flat311": "Flat-G2 (no macro search; world-model imagination only)",
          "h311_P": "H-P (models from primitive-guided play)", "h311_U": "H-U (models from uniform play)"}
STRATUM = {"id": "in-domain tool and object", "instance_ood": "unseen instance (tool or object)", "category_ood": "unseen category (tool or object)"}


def rec_path(st, ctrl, tid):
    return f"results/phase_3_11/eval/{st}/{ctrl}/{tid}.json"


def ids_of(st):
    return [l.strip() for l in open(D / {"final": "FINAL311_ids.txt", "dev": "DEV311_ids.txt"}[st]) if l.strip()]


P39.rec_path = rec_path; P39.ids_of = ids_of; P39.MAN = MAN; P39.VO = Path("results/phase_3_11/videos"); P39.METHOD.update(METHOD); P = P39.P
valid = lambda r: P.valid(r) and not r.get("invalid_start")
h = lambda s: hashlib.sha256((s + ":311vid").encode()).hexdigest()


def lab(r, prefix=""):
    t = MAN[r["id"]]; return P.lab(r, prefix) + f" · {STRATUM.get(t.get('stratum311'), t.get('stratum311'))}"


def mosaic(name, ctrl, st="final", n_ok=8, n_f=4):
    items = []
    for tid in ids_of(st):
        f = Path(rec_path(st, ctrl, tid))
        if f.exists():
            r = json.load(open(f))
            if valid(r):
                items.append((tid, r, MAN[tid]["stratum311"]))
    items.sort(key=lambda it: h(it[0])); key = lambda it: (round(1000 * float(it[1].get("height_m") or 0)), it[1]["asset"], it[1]["tool"])
    panels = []; info = []
    for s in ("id", "instance_ood", "category_ood"):
        cols_ok = P.deal([it for it in items if it[2] == s and it[1]["success"]], 3, key); cols_f = P.deal([it for it in items if it[2] == s and not it[1]["success"]], 3, key)
        for j in range(3):
            ok, fl = cols_ok[j][:n_ok], cols_f[j][:n_f]
            assert len(ok) == n_ok and len(fl) == n_f, f"{s} panel {j}: {len(ok)} successes / {len(fl)} failures available (want {n_ok} / {n_f}) -- shorten the mosaic"
            panels.append(dict(title=STRATUM[s], episodes=[dict(set=st, ctrl=ctrl, id=it[0], rec=rec_path(st, ctrl, it[0]), label=lab(it[1])) for it in ok + fl]))
        info.append(f"{s}: {sum(1 for it in items if it[2] == s)} valid records ({sum(1 for it in items if it[2] == s and it[1]['success'])} successes)")
    P39.write(name, dict(title="main", style="slimforce", panels=panels,
                         rule=f"{METHOD.get(ctrl, ctrl)} ({ctrl}) on FINAL311 ({st}); rows: in-domain, unseen instance, unseen category (three panels each); per panel {n_ok} successes then {n_f} failures, distinct counted episodes in sha order dealt round robin over (fixture height, object, tool); records on disk at plan time: {'; '.join(info)}; curated, never a rate"))


def compare(name, st, a, b, k=4):
    rows = []
    for tid in ids_of(st):
        R_ = [json.load(open(rec_path(st, c, tid))) if Path(rec_path(st, c, tid)).exists() else None for c in (a, b)]
        if all(valid(r) for r in R_):
            rows.append((tid, R_))
    cat = lambda R_: 0 if (R_[1]["success"] and not R_[0]["success"]) else 1 if (R_[0]["success"] and not R_[1]["success"]) else 2 if R_[0]["success"] else 3
    by = {c: sorted([x for x in rows if cat(x[1]) == c], key=lambda x: h(x[0])) for c in range(4)}; pick = [x for c in range(4) for x in by[c][:k]]; assert pick
    names = ("only B succeeds", "only A succeeds", "both succeed", "both fail")
    P39.write(name, dict(title="compare", style="slimforce", cols=2, columns=[dict(title=METHOD.get(c, c), set=st, ctrl=c) for c in (a, b)],
                         rows=[[dict(set=st, ctrl=c, id=tid, rec=rec_path(st, c, tid), label=lab(r, ("A: " if c == a else "B: "))) for c, r in zip((a, b), R_)] for tid, R_ in pick],
                         rule=f"same {st} trial per row (same start, goal, physics and grasp) under A = {a} and B = {b}; {len(rows)} common valid trials on disk: " + ", ".join(f"{names[c]} {len(by[c])}" for c in range(4)) + f"; shown: up to {k} of each category in sha order, in the order " + " / ".join(names) + "; curated, never a rate"))


def overview(name, ctrl, st="final"):
    P39.overview(name, ctrl, [st])


if __name__ == "__main__":
    cmd, name = sys.argv[1], sys.argv[2]
    if cmd == "mosaic":
        mosaic(name, sys.argv[3], *(sys.argv[4:5] or ["final"]), *[int(x) for x in sys.argv[5:7]])
    elif cmd == "compare":
        compare(name, sys.argv[3], sys.argv[4], sys.argv[5], *[int(x) for x in sys.argv[6:7]])
    elif cmd == "overview":
        overview(name, sys.argv[3], *(sys.argv[4:5] or ["final"]))
