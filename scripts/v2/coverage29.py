"""Coverage of the Phase 2.9 interaction data: rotation increments, tilt bins, contact transitions, fixture-count and distance bins, multi-contact success density per 1000 simulated ticks, against Phase 2.8 labelled proposals where the older records allow it.
  python scripts/v2/coverage29.py [--out docs/cross_effector_wm_2_9/COVERAGE.json] f1 c1 f2 u1 c2"""
import argparse, collections, glob, json, os
import numpy as np
from scipy.spatial.transform import Rotation as R
ap = argparse.ArgumentParser(); ap.add_argument("sets", nargs="+"); ap.add_argument("--out"); a = ap.parse_args(); OUT = {}
def tr_counts(seq):
    c = collections.Counter(); s = seq.split(">")
    for x, y in zip(s[:-1], s[1:]):
        c[f"{x}>{y}"] += 1
    return c
for name in a.sets:
    N = 0; T = 0; sec = 0.0; tips = 0; peak30 = 0; rot = collections.Counter(); ts = collections.Counter(); byn = collections.defaultdict(lambda: [0, 0]); src = collections.defaultdict(lambda: [0, 0]); trans = collections.Counter(); multi = 0; lost = 0; piv = set(); scenes = 0; inv = 0; arm = 0; gapb = collections.defaultdict(lambda: [0, 0]); force = []; dec = 0; two = 0
    for f in glob.glob(f"results/oplay29/play/{name}/*/*/ds/index.json"):
        I = json.load(open(f)); sec += I["seconds"]; T += sum(e["n_ticks"] for e in I["episodes"]); d = os.path.dirname(f); scenes += len(I["scenes"])
        for i, s in enumerate(I["scenes"]):
            inv += int(s["stat"]["invalid"]); dec += s["stat"]["decisions"]; rf = f"{d}/rec_{i:05d}.json"
            if not os.path.exists(rf):
                continue
            ch = []
            for r in json.load(open(rf)):
                e = r["effect"]; N += 1; g = r["graph"]; rv = np.degrees((R.from_quat(np.array(g["q2"])[[1, 2, 3, 0]]) * R.from_quat(np.array(g["q0"])[[1, 2, 3, 0]]).inv()).magnitude()); rot[min(int(rv // 15) * 15, 120)] += 1; t = e["tilt_settled"]; ts[">=90" if t >= 90 else ">=60" if t >= 60 else ">=30" if t >= 30 else "<30"] += 1; tip = t > 25; tips += tip; peak30 += e["tilt_peak"] > 30; byn[s["n"]][0] += 1; byn[s["n"]][1] += tip; src[r["source"]][0] += 1; src[r["source"]][1] += tip; trans.update(tr_counts(e["seq"])); lost += r.get("reason") is not None; arm += bool(r.get("arm_reset")); force.append(e["force"])
                fr = "F" in e["seq"] and "R" in e["seq"]
                multi += tip and fr and e["rest"]
                if tip and e["rest"]:
                    piv.add((d, tuple(np.round(R.from_quat(np.array(g["q0"])[[1, 2, 3, 0]]).inv().apply([0, 0, -1.0]), 0)), tuple(np.round(R.from_quat(np.array(g["q2"])[[1, 2, 3, 0]]).inv().apply([0, 0, -1.0]), 0))))
                if r.get("chosen"):
                    ch.append(tip)
            two += sum(1 for x, y in zip(ch[:-1], ch[1:]) if x and y)
    OUT[name] = dict(seconds=round(sec), ticks=T, records=N, scenes=scenes, invalid_scenes=inv, decisions=dec, tips_settled_gt25=tips, tip_rate=round(tips / max(N, 1), 4), peak_gt30=peak30, multi_contact_tips=multi, multi_contact_tips_per_1000_ticks=round(1000 * multi / max(T, 1), 3), tips_per_core_hour=round(tips / max(sec / 3600, 1e-6)), lost=lost, arm_reset_share=round(arm / max(N, 1), 3), distinct_support_changes=len(piv), consecutive_chosen_tips=two, rotation_hist_deg={str(k): rot[k] for k in sorted(rot)}, tilt_settled=dict(ts), by_fixture_count={str(k): dict(n=v[0], tip=round(v[1] / max(v[0], 1), 4)) for k, v in sorted(byn.items())}, by_source={k: dict(n=v[0], tip=round(v[1] / max(v[0], 1), 4)) for k, v in sorted(src.items(), key=lambda x: str(x[0]))}, top_transitions=trans.most_common(14), force_p50=float(np.median(force)) if force else None, force_p95=float(np.percentile(force, 95)) if force else None)
    print(name, json.dumps({k: v for k, v in OUT[name].items() if k in ("seconds", "ticks", "records", "tips_settled_gt25", "tip_rate", "multi_contact_tips_per_1000_ticks", "tips_per_core_hour", "by_source", "by_fixture_count", "lost", "invalid_scenes")}))
if a.out:
    t = a.out + ".tmp"; json.dump(OUT, open(t, "w"), indent=1); os.replace(t, a.out)
