"""Phase 2.14 MPC trial manifest: the 27 contexts of DESIGN_214.json, per context 4 reorientation (yaw / face alternating by index), 2 reposition and
4 repose trials, plus 4 more reorientation trials = 14 per context (378 trials), with the start pose class balanced by rejection sampling:
trial slots alternate between a flat start (geometric tipping ease < 1) and a tippable start (>= 1) where the object has both classes
(bench210b/goals210b.sample_trial rules, 30 deg / 3 cm, 600-tick cap at run time). Deterministic from the context id; frozen before any MPC outcome.
-> docs/cross_effector_wm_2_14/MANIFEST_214.json
  python scripts/v214/manifest214.py"""
import hashlib, json, sys, time
from pathlib import Path

import numpy as np
sys.path.insert(0, "src")
from opportunistic_play.bench210b.goals210b import CLEAR, STABLE, TOL, sample_trial, stable_table
from opportunistic_play.graph213.binning import support_and_tip_ease
from opportunistic_play.objects import ObjectModel
from opportunistic_play.planning.eval28 import object_spec

D = json.load(open("results/phase_2_14/DESIGN_214.json")); SP = json.load(open("docs/cross_effector_wm_2_11/SPLITS_210B.json")); TB = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); SHORT = dict(reorientation="rot", reposition="pos", repose="pose")
SLOTS = (("reorientation", 8), ("reposition", 2), ("repose", 4))


def pose_classes(o, table):
    V = np.asarray(o.hull.vertices, float); com = np.asarray(o.hull.center_mass, float); cls = {}
    for i, Rr, info in table[0]:
        Vw = Rr.apply(V); z0 = Vw[:, 2].min(); Vw[:, 2] -= z0; cw = Rr.apply(com); cw[2] -= z0; e, _ = support_and_tip_ease(Vw, cw); cls[i] = ("tippable" if e >= 1.0 else "flat", round(float(e), 3))
    return cls


def main():
    cells = {}; rej = {}; objs = {}; n_req = dict(flat=0, tippable=0); n_got = dict(flat=0, tippable=0, unavailable=0); unreal = []; skipped = []
    for cid in D["primary"] + D["ood"]:
        c = D["contexts"][cid]; rec = next(r for r in SP["fixtures"]["train"] if r["hash"] == c["recipe"])
        if c["object"] not in objs:
            o = ObjectModel.from_spec(object_spec(TB, c["object"])); tb = stable_table(TB["objects"][c["object"]]); objs[c["object"]] = (np.asarray(o.hull.vertices, float), np.asarray(o.hull.center_mass, float), float(o.size), tb, pose_classes(o, tb))
        V, com_b, size, table, cls = objs[c["object"]]; have = {v[0] for v in cls.values()}; rng = np.random.default_rng(int(hashlib.sha256((cid + ":214mpc").encode()).hexdigest(), 16) % 2 ** 32); trials = []
        for fam, n in SLOTS:
            for i in range(n):
                want = "flat" if (i // 2) % 2 == 0 else "tippable"; n_req[want] += 1; t = None
                for attempt in range(8):
                    try:
                        cand = sample_trial(f"{cid}_{SHORT[fam]}_{i}", i, c["object"], c["tool"], fam, V, com_b, size, table, [rec], rng, max_attempts=40)
                    except RuntimeError as ex:                                      # the sampler's own 120 attempts found no layout: count and draw again
                        unreal.append(dict(ctx=cid, slot=f"{SHORT[fam]}_{i}", attempt=attempt, why=str(ex)[:120])); continue
                    if cls[cand["pose_start"]][0] == want or want not in have:
                        t = cand; break
                    t = cand                                                        # last attempt kept if the class never came up
                if t is None:
                    skipped.append(dict(ctx=cid, slot=f"{SHORT[fam]}_{i}", family=fam)); continue
                for k, v in t["rejected"].items():
                    rej[k] = rej.get(k, 0) + v
                t.update(ctx=cid, role=c["role"], start_class=cls[t["pose_start"]][0], start_ease=cls[t["pose_start"]][1], start_class_requested=want, start_class_available=(want in have), attempts_class=attempt + 1); n_got[t["start_class"] if want in have else "unavailable"] += 1; trials.append(t)
        cells[cid] = dict(ctx=cid, tool=c["tool"], object=c["object"], fixture=c["fixture"], recipe=c["recipe"], role=c["role"], trials=trials)
    body = dict(kind="214mpc", version="2.14", frozen=time.strftime("%Y-%m-%d %H:%M CET"), design_sha=D["sha256"], rules=dict(stable=STABLE, clear=CLEAR, tol=TOL, min_rot_deg=60, min_disp_m=0.06, cap_ticks=600, per_context="8 reorientation (yaw/face alternating), 2 reposition, 4 repose; start class alternating flat / tippable by rejection sampling (up to 8 draws of 40 sampler attempts) where available; a slot with no valid layout is skipped and listed"),
                cells=cells, n=sum(len(c["trials"]) for c in cells.values()), rejected=rej, start_classes=dict(requested=n_req, obtained=n_got), sampler_failures=len(unreal), skipped_slots=skipped)
    body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True, default=float).encode()).hexdigest(); out = Path("docs/cross_effector_wm_2_14/MANIFEST_214.json"); tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(body, default=float)); tmp.replace(out)
    T = [t for c in cells.values() for t in c["trials"]]; print(out, len(cells), "cells", body["n"], "trials; rejected", rej, "sampler failures", len(unreal), "skipped slots", skipped, body["sha256"][:12]); print("face-change trials:", sum(1 for t in T if t.get("rot") and t["rot"]["support_change"]), "repose:", sum(t["family"] == "repose" for t in T), "start classes", n_got, "by role", {r: sum(t["role"] == r for t in T) for r in ("primary", "ood_tool", "ood_object_instance", "ood_object_category")})


if __name__ == "__main__":
    main()
