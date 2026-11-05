"""Phase 2.12 design freeze (written before any 2.12 outcome is seen): diagnostic objects, saved states, source tools, E2 play sessions, metric
definitions and video-selection rules -> results/phase_2_12/DESIGN_212.json (+ copy in docs/cross_effector_wm_2_12/).
Rules (deterministic, from geometry only):
  flat wide box      = training target of family "box" with the largest middle/smallest extent ratio (Wrigley Orbit Mint box, 5 x 19 x 23 cm)
  edge-pivot object  = training target of family "box" with the largest longest/middle ratio among near-square sections (036 wood block, 9 x 9 x 21 cm)
  new tools B        = Phase 2.10b H1 effectors banana, sponge; source tool S per B = a training tool of similar shape class
                       (banana -> large marker, both elongated; sponge -> sugar box, both flat boxes)
  states             = B x object x {no fixture, one wall} x the object's 3 most probable screened stable poses; start origin (-0.10, -0.02), yaw from
                       a seeded draw; wall = the first training single-box wall recipe that realises around the start
  E2 sessions        = B x {flat box without fixture, wood block with the wall recipe} x arms A/D/E/F x seeds 1-2, 4,000 charged simulator ticks each,
                       arm-independent scene seeds (identical scenes across arms)
  python scripts/v212/freeze212.py"""
import hashlib, json, sys, time
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R
sys.path.insert(0, "src")
from opportunistic_play.bench210.fixtures210 import realize
from opportunistic_play.bench210b.goals210b import stable_table
from opportunistic_play.envs.scenes29 import world_hull
from opportunistic_play.objects import ObjectModel
from opportunistic_play.planning.eval28 import object_spec

SP = json.load(open("docs/cross_effector_wm_2_11/SPLITS_210B.json")); TB = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json"))
OUT = Path("results/phase_2_12/DESIGN_212.json")


def ext(a):
    e = TB["objects"][a]["extents"]; return np.sort(np.asarray(eval(e) if isinstance(e, str) else e, float))


def main():
    boxes = [a for a in SP["targets"]["train"] if TB["objects"][a]["family"] == "box"]
    flat = max(boxes, key=lambda a: ext(a)[1] / ext(a)[0]); pivot = max([a for a in boxes if ext(a)[1] / ext(a)[0] < 1.2], key=lambda a: ext(a)[2] / ext(a)[1])
    src = {"ycb:011_banana": "ycb:040_large_marker", "ycb:026_sponge": "ycb:004_sugar_box"}
    walls = [r for r in SP["fixtures"]["train"] if r["fixtures"][0]["kind"] == "wall"]; states = []; xy = np.array([-0.10, -0.02])
    for obj in (flat, pivot):
        o = ObjectModel.from_spec(object_spec(TB, obj)); V = np.asarray(o.hull.vertices, float); keep, _ = stable_table(TB["objects"][obj]); keep = sorted(keep, key=lambda k: -k[2]["prob"])[:3]
        for b in src:
            for fx in ("none", "wall"):
                for j, (pi, Rp, info) in enumerate(keep):
                    sid = f"{obj.split('_')[0][:8]}_{b.split('_')[1]}_{fx}_p{pi}"; rng = np.random.default_rng(int(hashlib.sha256(sid.encode()).hexdigest(), 16) % 2 ** 32)
                    Rs = R.from_rotvec([0, 0, rng.uniform(-np.pi, np.pi)]) * Rp; Vs = world_hull(V, Rs, xy); bx, turn, rid = [], None, None
                    if fx == "wall":
                        for rec in walls:
                            bx, turn = realize(rec, Vs)
                            if bx is not None:
                                rid = rec["hash"]; break
                    states.append(dict(sid=sid, asset=obj, tool_b=b, tool_s=src[b], fixture=fx, pose=int(pi), pose_prob=info["prob"], q_start_xyzw=Rs.as_quat().tolist(), origin_xy=xy.tolist(),
                                       boxes=bx or [], recipe=rid, layout_turn=turn, seed=int(rng.integers(1 << 31))))
    sessions = [dict(tool=b, scene=sc, asset=a, fixture=f, arm=arm, seed=s, budget=4000) for b in src for sc, a, f in (("flat_nofix", flat, "none"), ("pivot_wall", pivot, "wall"))
                for arm in "ADEF" for s in (1, 2)]
    body = dict(frozen=time.strftime("%Y-%m-%d %H:%M CET"), objects=dict(flat=flat, pivot=pivot, extents_cm=dict(flat=(ext(flat) * 100).round(1).tolist(), pivot=(ext(pivot) * 100).round(1).tolist())), sources=src,
                states=states, sessions=sessions, pool=dict(n=150, generator="GenericContactGenerator.sample_theta on the B scene (tool-agnostic object-frame contact parameters), seeded per state"),
                rankers=dict(atlas="Phase 2.10b E rule at a fresh state: per target mode, p(mode | canonical features) x prior realisation 0.5 x rarity 1; top-2 per mode",
                             shuffled="same with atlas mode labels permuted (seed 1, as arm F)", library="Phase 2.10 cross-tool library T(a) (arm D)", random="seeded uniform order",
                             oracle="best simulated outcome in the executed pool (privileged, diagnostic only; its branch cost is reported separately)"),
                modes=dict(definition="atlas210b.mode_of: tip (settled tilt >= 25 deg) > fixture (moved while touching a fixture) > pivot (yaw >= 15 deg, < 3 cm) > slide (>= 1 cm or >= 5 deg) > none; no contact if the tool never touched; tip onset = peak tilt >= 25 deg during the branch"),
                video_rules=dict(e1="per state, in sid order: the source-tool branch with the highest settled tilt (else the largest motion), its B-mapped twin, the B atlas top-1 for mode tip (else slide), a seeded random B branch, the B oracle-best (largest settled tilt)",
                                 e2="for each B tool x scene, seed 1: the four arms synchronised by charged tick", e3="face-change states: oracle-best tip vs the B-mapped source tip vs atlas top tip, all failures included"))
    body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True, default=float).encode()).hexdigest()
    OUT.parent.mkdir(parents=True, exist_ok=True); tmp = OUT.with_suffix(".tmp"); tmp.write_text(json.dumps(body, indent=1, default=float)); tmp.replace(OUT)
    Path("docs/cross_effector_wm_2_12/DESIGN_212.json").write_text(json.dumps(body, indent=1, default=float))
    print(OUT, flat, pivot, len(states), "states", len(sessions), "sessions", body["sha256"][:12], [s["sid"] for s in states][:4], sum(1 for s in states if s["fixture"] == "wall" and not s["boxes"]), "wall states without a wall")


if __name__ == "__main__":
    main()
