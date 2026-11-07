"""Phase 2.15 design -> results/phase_2_15/DESIGN_215.json (+ docs copy). Play contexts on the Phase 2.10b TRAINING factors only (15 training tools,
21 training targets of SPLIT_V3): tool i gets objects 4i..4i+3 (mod 21) with the fixture family cycled none / i (straight wall) / ii (low step) /
iii (turned wall) -> 60 contexts, every object in ~3 contexts, every fixture family 15 times. Budget 16,000 charged ticks per context. Two waves:
wave 1 arm G0cw (local rule + wedge quota, seed 1) and wave 2 arm Gvw (state-value transfer from the wave-1 graphs + wedge quota, seed 2).
The 2.14 collector is reused (P214_DESIGN points at this file), so play / priority / binning parameters are those of DESIGN_214.
  python scripts/v215/freeze215.py"""
import hashlib, json, sys, time
from pathlib import Path

import numpy as np
sys.path.insert(0, "src")
from opportunistic_play.bench210.fixtures210 import realize
from opportunistic_play.envs.effectors import EffectorGeometry
from opportunistic_play.envs.scenes29 import load_cfg, start_pose, world_hull
from opportunistic_play.graph213.graph_store import descriptor
from opportunistic_play.objects import ObjectModel
from opportunistic_play.planning.eval28 import object_spec

SP = json.load(open("docs/cross_effector_wm_2_11/SPLITS_210B.json")); TB = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); D14 = json.load(open("results/phase_2_14/DESIGN_214.json")); OUT = Path("results/phase_2_15/DESIGN_215.json")
TOOLS = SP["tools"]["train"]; OBJS = TB["train"]; FAM = ["none", "i", "ii", "iii"]


def main():
    FX = D14["fixtures"]; recs = {k: next(r for r in SP["fixtures"]["train"] if r["hash"] == v["hash"]) for k, v in FX.items()}; cfg = load_cfg(); ctxs = {}; objs = {}; tools = {}
    for i, tool in enumerate(TOOLS):
        for j in range(4):
            o = OBJS[(4 * i + j) % len(OBJS)]; fk = FAM[(i + j) % 4]; cid = f"t{i:02d}-{Path(o).name[:14]}-{fk}".replace(" ", "_")
            if o not in objs:
                objs[o] = ObjectModel.from_spec(object_spec(TB, o))
            if tool not in tools:
                tools[tool] = EffectorGeometry(tool)
            obj = objs[o]; V = np.asarray(obj.hull.vertices, float); rng = np.random.default_rng(int(hashlib.sha256(cid.encode()).hexdigest(), 16) % 2 ** 32); ok = 0; bx = None
            if fk != "none":
                for _ in range(20):
                    ip, yaw, xy, Rs = start_pose(rng, TB["objects"][o], cfg); b, _ = realize(recs[fk], world_hull(V, Rs, xy)); ok += b is not None; bx = b if b is not None else bx
            ctxs[cid] = dict(id=cid, tool=tool, object=o, fixture=fk, recipe=(FX[fk]["hash"] if fk != "none" else FX["i"]["hash"]), role="train", realise_rate=(ok / 20 if fk != "none" else 1.0), budget=16000, desc=descriptor(obj, tools[tool], bx or [dict(half=[0, 0, 0], mu=0.6)]))
    body = dict(frozen=time.strftime("%Y-%m-%d %H:%M CET"), phase="2.15", t0="2026-11-07 06:15 CET", deadline="2026-11-07 18:15 CET", parent_design=D14["sha256"][:12], tools=TOOLS, objects=OBJS, fixtures=FX, contexts=ctxs, primary=list(ctxs), ood=[],
                seeds=dict(wave1=[1], wave2=[2]), play=dict(D14["play"], max_scenes=60, p_wedge=0.4), priority=D14["priority"], bins=D14.get("bins", {}),
                arms=dict(G0cw="Phase 2.13 local continuation rule + wedge family at p_wedge 0.4 of the proposals when a fixture is within 25 cm (wave 1, seed 1)", Gvw="state-value transfer (P(useful | class) from the wave-1 graphs of the other contexts) + wedge family (wave 2, seed 2)"),
                wedge=dict(push="face away from the fixture, height fraction 0.25-0.9, horizontal push toward the nearest fixture point, length gap + 1-4 cm", arc="rotation about the fixture edge axis with the pivot from pivot_for(fixture), angle 20 + 80 * depth deg, contact on the face away from the fixture chosen by arc.contacts", when="arc when the gap < 1.2 cm, push otherwise; planner quota frac_wedge for support-face goals"),
                wm=dict(init=None, steps=6000, lr="trainer default", data="all COMPLETE wave-1 and wave-2 sessions", device="cuda (opman_gpu)", heldout="2.14 OOD U rollouts (wm_err214) and the trainer's own validation split"),
                value=dict(builder="scripts/v215/build_vdata215.py (per-ds 120, heldout 008_pudding_box, 036_wood_block)", trainer="scripts/v210b/train_v210b.py"),
                controller=dict(base="r1_m3h planner config (candidates 24, frac_arc 0.7, mem, rising, fly_turn, min_turn, kin, w_wm 0.75, mpc29, reflex median, retry, twist_geo, mix210, fix_sweep, kin_extra 232, prerank value, hold_tol 0.8)", changes="checkpoint = 2.15 world model; value_path = 2.15 V; frac_wedge 0.3; p_wedge 0.3; graph cache = all 2.15 play graphs (k 6, replacement)", om="results/oplay28c/pom/p (Phase 2.8c outcome model, reused and declared)"),
                evaluation=dict(manifest="MANIFEST_210B_official (1,080 trials)", cap_ticks=600, seed=0, baselines=["c10b_m0", "ours210", "r1_m3h"], contrasts="paired by trial, cluster bootstrap by cell, McNemar; strata as Phase 2.10b"),
                schedule=dict(smoke="07:00", play="08:00-10:30", models="10:30-11:45", matrix="11:45-15:30", final="15:30-18:15"))
    body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True, default=float).encode()).hexdigest(); tmp = OUT.with_suffix(".tmp"); tmp.write_text(json.dumps(body, indent=1, default=float)); tmp.replace(OUT); Path("docs/cross_effector_wm_2_15/DESIGN_215.json").write_text(OUT.read_text())
    import collections; print(OUT, len(ctxs), "contexts", body["sha256"][:12]); print("fixtures", collections.Counter(c["fixture"] for c in ctxs.values()), "objects", len({c["object"] for c in ctxs.values()}), "min realise", min(c["realise_rate"] for c in ctxs.values()))


if __name__ == "__main__":
    main()
