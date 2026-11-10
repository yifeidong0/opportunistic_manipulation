"""Skill tuning loop report: one iteration directory (results/phase_3_5/eval/iter/<name>) vs the a1f smoke records on the same cells.
  python scripts/v35/iter35.py <name> [<name> ...]"""
import json, sys, collections
from pathlib import Path

cats = json.load(open("results/phase_3_5/analysis/smoke_face_classes.json"))
A = {}
for f in Path("results/phase_3_5/eval/smoke/a1f").glob("*.json"):
    r = json.load(open(f)); A[r["id"]] = r
for name in sys.argv[1:]:
    R = {}
    for f in Path(f"results/phase_3_5/eval/iter/{name}").glob("*.json"):
        r = json.load(open(f)); R[r["id"]] = r
    ids = sorted(set(R) & set(A)); k = sum(int(R[i]["success"]) for i in ids); b = sum(int(A[i]["success"]) for i in ids); d10 = sum(1 for i in ids if R[i]["success"] and not A[i]["success"]); d01 = sum(1 for i in ids if A[i]["success"] and not R[i]["success"])
    reasons = collections.Counter(); comp = 0; fc = 0; att = 0; stage_end = collections.Counter(); t_skill = []
    for i in ids:
        sk = (R[i].get("planner") or {}).get("skill") or {}
        if sk.get("attempts"):
            att += 1; o = sk.get("outcome") or {}; ev = sk.get("events") or []; comp += int(any(e.get("ev") == "release" for e in ev)); fc += int(bool(o.get("face_changed"))); reasons[o.get("reason") or ("face_changed" if o.get("face_changed") else "none")] += 1
            st = [e.get("stage") for e in ev if e.get("ev") == "stage"]; stage_end[st[-1] if st else "?"] += 1; t_skill.append(R[i].get("skill_ticks", 0))
    cls = collections.Counter(cats.get(i) for i in ids)
    print(f"{name}: {k}/{len(ids)} vs a1f {b}/{len(ids)} (wins {d10}, losses {d01}); skill attempted {att}, released {comp}, face changed {fc}; classes {dict(cls)}")
    print("   reasons", dict(reasons.most_common(10))); print("   last stage", dict(stage_end.most_common(6)), "median skill ticks", sorted(t_skill)[len(t_skill) // 2] if t_skill else None)
    lost = [i for i in ids if A[i]["success"] and not R[i]["success"]]
    for i in lost[:6]:
        sk = (R[i].get("planner") or {}).get("skill") or {}; print("   LOSS", i[4:50], (sk.get("outcome") or {}).get("reason"), [(e["tick"], e["ev"]) for e in (sk.get("events") or []) if e["ev"] in ("abort", "recover", "release", "rotate_start", "force_up")][:8])
