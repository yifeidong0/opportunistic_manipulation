"""Phase 3.5 offline evaluation of tick-0 skill gates on the development smoke matrix. For every cell with both an a1f record and a t35d
record (same start state; both controllers are deterministic given the seed), a gated controller that decides at tick 0 whether to run the
skill first (t35d) or the MPC only (a1f) has exactly the outcome of the chosen record. Gates: always / never / geometry (blocker in the fall
direction or start tipping ease >= e) / O35 P(face change) >= p (O35 refitted leave-one-object-out for the dev estimate) / oracle (upper bound).
Non-face cells are always a1f (the skill never fires). Writes results/phase_3_5/analysis/gate35.json and prints the dev table.
  OPLAY_SPLIT=... PYTHONPATH=src python scripts/v35/gate35.py"""
import json, sys, time
from pathlib import Path

import numpy as np

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v35")
from opportunistic_play.phase35.feat35 import features, tip_ease_start
from opportunistic_play.phase35.lib35 import blocker_angle
from analyze35 import mcnemar, wilson

D = Path("docs/cross_effector_wm_3_5"); E = Path("results/phase_3_5/eval/smoke"); OUT = Path("results/phase_3_5/analysis"); OUT.mkdir(parents=True, exist_ok=True)


def main():
    SM = {t["id"]: t for t in json.load(open(D / "MANIFEST_35_smoke.json"))["trials"]}; A = {}; B = {}
    for f in E.glob("a1f/*.json"):
        r = json.load(open(f)); A[r["id"]] = r
    for f in E.glob("t35d/*.json"):
        r = json.load(open(f)); B[r["id"]] = r
    ids = sorted(set(A) & set(B) & set(SM)); face = [i for i in ids if SM[i]["stratum"] == "face"]; print(len(ids), "paired cells,", len(face), "face cells", flush=True)
    o35 = json.load(open("results/phase_3_5/models/o35.json")) if Path("results/phase_3_5/models/o35.json").exists() else None
    feats = {}
    for i in face:
        t = SM[i]; ba = blocker_angle(t); ease, _ = tip_ease_start(t["asset"], t["q_start_xyzw"]); feats[i] = dict(blocker=bool(ba and ba[0] < 45 and ba[1] < 0.30), ease=float(ease))
        if o35 is not None:
            x = np.array(features(t, t["tool"], t["grasp_id"])); z = (x - np.array(o35["mu"])) / np.array(o35["sd"]); feats[i]["p_face"] = float(np.mean([1 / (1 + np.exp(-(np.r_[z, 1.0] @ np.array(w)))) for w in o35["heads"]["face"]["w"]]))
    def outcome(gate):
        k = 0; used = 0
        for i in ids:
            fire = gate(i) if i in feats else False; used += int(fire); k += int(B[i]["success"] if fire else A[i]["success"])
        return k, used
    variants = {"never (a1f)": lambda i: False, "always (t35d)": lambda i: True, "geo: blocker": lambda i: feats[i]["blocker"]}
    for e in (0.5, 1.0, 2.0, 3.0):
        variants[f"geo: blocker or ease>={e}"] = (lambda e: lambda i: feats[i]["blocker"] or feats[i]["ease"] >= e)(e)
    if o35 is not None:
        for p in (0.3, 0.4, 0.5, 0.6, 0.7):
            variants[f"o35: p_face>={p}"] = (lambda p: lambda i: feats[i]["p_face"] >= p)(p)
    variants["oracle (upper bound)"] = lambda i: bool(B[i]["success"]) and not bool(A[i]["success"])
    base = sum(int(A[i]["success"]) for i in ids); rows = []
    for name, g in variants.items():
        k, used = outcome(g); d10 = sum(1 for i in face if (g(i) and B[i]["success"] and not A[i]["success"])); d01 = sum(1 for i in face if (g(i) and A[i]["success"] and not B[i]["success"]))
        rows.append(dict(gate=name, success=k, n=len(ids), pct=100 * k / len(ids), fired=used, d_vs_a1f=100 * (k - base) / len(ids), p=mcnemar(d10, d01), ci=wilson(k, len(ids))))
        print(f"{name:32s} {k}/{len(ids)} = {100 * k / len(ids):5.1f} %  fired {used:3d}  Δ vs a1f {100 * (k - base) / len(ids):+5.1f} pp  p={mcnemar(d10, d01):.3f}")
    json.dump(dict(generated=time.strftime("%Y-%m-%d %H:%M CET"), n=len(ids), n_face=len(face), rows=rows, o35=bool(o35)), open(OUT / "gate35.json", "w"), indent=1)


if __name__ == "__main__":
    main()
