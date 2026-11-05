"""Phase 2.13 pre-registration (written before any 2.13 outcome is seen) -> results/phase_2_13/DESIGN_213.json (+ copy in docs/cross_effector_wm_2_13/).
Rules, all from existing assets and geometry (no result of this phase is read):
  tools      A = ycb:040_large_marker (elongated training tool with play data), B = ycb:011_banana (curved elongated; the 2.10b new tool, no play data),
             C = ycb:004_sugar_box (flat box tool): A -> B is the small step (both elongated), A -> C the larger one.
  objects    training targets of family "box": 1 = 036_wood_block (near-square section, 9 x 9 x 21 cm, the 2.12 edge-pivot object), 2 = 003_cracker_box
             (7 x 16 x 22 cm), 3 = Wrigley Orbit Mint box (5 x 19 x 23 cm, the 2.12 flat wide box): extents change one axis at a time.
  fixtures   single-box training recipes of SPLITS_210B.json: i = straight wall (|turn| < 3 deg, 2-5 cm gap, wall height >= 0.8 H; the smallest gap),
             ii = low step (|turn| < 3 deg, height <= 0.3 H, gap <= 3 cm; the smallest gap), iii = turned wall (20-35 deg, gap <= 5 cm; the largest turn).
  curriculum anchor A-1-i; tool axis B-1-i, C-1-i; object axis A-2-i, A-3-i; fixture axis A-1-ii, A-1-iii; then the remaining 20 contexts in greedy
             nearest-neighbour order by the descriptor distance to the contexts already visited (ties by id).
  budgets    charged simulator ticks per context (every labelled branch and its settling, counterfactual branches included): anchor 12,000, others 4,000;
             seeds 1-2 (seed 3 if time allows, decided before any seed-3 outcome); arm-independent scene seeds (identical scenes across arms).
  python scripts/v213/freeze213.py"""
import hashlib, json, sys, time
from pathlib import Path

import numpy as np
sys.path.insert(0, "src")
from opportunistic_play.bench210.fixtures210 import realize
from opportunistic_play.envs.effectors import EffectorGeometry
from opportunistic_play.envs.scenes29 import load_cfg, start_pose, world_hull
from opportunistic_play.graph213.graph_store import ctx_distance, descriptor
from opportunistic_play.objects import ObjectModel
from opportunistic_play.planning.eval28 import object_spec

SP = json.load(open("docs/cross_effector_wm_2_11/SPLITS_210B.json")); TB = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); OUT = Path("results/phase_2_13/DESIGN_213.json")
TOOLS = dict(A="ycb:040_large_marker", B="ycb:011_banana", C="ycb:004_sugar_box"); OBJS = {"1": "036_wood_block", "2": "003_cracker_box", "3": "Wrigley_Orbit_Mint_Variety_18_Count"}


def pick_fixtures():
    W = [r for r in SP["fixtures"]["train"] if r["n"] == 1]; f = lambda r: r["fixtures"][0]
    i = min([r for r in W if f(r)["kind"] == "wall" and abs(f(r)["turn_deg"]) < 3 and 0.02 <= f(r)["gap"] <= 0.05 and f(r)["H_H"] >= 0.8], key=lambda r: f(r)["gap"])
    ii = min([r for r in W if f(r)["kind"] == "step" and abs(f(r)["turn_deg"]) < 3 and f(r)["H_H"] <= 0.3 and f(r)["gap"] <= 0.03], key=lambda r: f(r)["gap"])
    iii = max([r for r in W if f(r)["kind"] == "wall" and 20 <= abs(f(r)["turn_deg"]) <= 35 and f(r)["gap"] <= 0.05], key=lambda r: abs(f(r)["turn_deg"]))
    return {"i": i, "ii": ii, "iii": iii}


def main():
    FX = pick_fixtures(); cfg = load_cfg(); objs = {k: ObjectModel.from_spec(object_spec(TB, v)) for k, v in OBJS.items()}; tools = {k: EffectorGeometry(v) for k, v in TOOLS.items()}
    ctxs = {}
    for t in "ABC":
        for o in "123":
            for fk in ("i", "ii", "iii"):
                cid = f"{t}-{o}-{fk}"; rec = FX[fk]; obj = objs[o]; V = np.asarray(obj.hull.vertices, float); rng = np.random.default_rng(int(hashlib.sha256(cid.encode()).hexdigest(), 16) % 2 ** 32); ok = 0
                for _ in range(40):                                              # how often the recipe realises around a random start of this object (feasibility audit, no outcome)
                    ip, yaw, xy, Rs = start_pose(rng, TB["objects"][OBJS[o]], cfg); bx, _ = realize(rec, world_hull(V, Rs, xy)); ok += bx is not None
                bx, _ = realize(rec, world_hull(V, Rs, xy))
                ctxs[cid] = dict(id=cid, tool=TOOLS[t], object=OBJS[o], fixture=fk, recipe=rec["hash"], realise_rate=ok / 40, desc=descriptor(obj, tools[t], bx or [dict(half=[0, 0, 0], mu=0.6)]))
    order = ["A-1-i", "B-1-i", "C-1-i", "A-2-i", "A-3-i", "A-1-ii", "A-1-iii"]; left = sorted(c for c in ctxs if c not in order)
    while left:
        nxt = min(left, key=lambda c: (min(ctx_distance(ctxs[c]["desc"], ctxs[v]["desc"])["total"] for v in order), c)); order.append(nxt); left.remove(nxt)
    for k, c in enumerate(order):
        ctxs[c]["k"] = k; ctxs[c]["budget"] = 12000 if k == 0 else 4000
        ctxs[c]["nearest_prev"] = (min(((ctx_distance(ctxs[c]["desc"], ctxs[v]["desc"])["total"], v) for v in order[:k]))[1] if k else None)
    body = dict(frozen=time.strftime("%Y-%m-%d %H:%M CET"), phase="2.13", parent_branch="nov_5_h1_diagnosis_2_12", tools=TOOLS, objects=OBJS, fixtures={k: dict(hash=v["hash"], spec=v["fixtures"][0]) for k, v in FX.items()},
                contexts=ctxs, curriculum=order, seeds=[1, 2], seeds_extension=[3], budget_rule="charged simulator ticks = every labelled branch (ticks + settle ticks), counterfactual branches included; identical per arm",
                arms=dict(U="uniform feasible play (Phase 2.10b arm A, unchanged): random labelled set of K = 8 of up to 30 IK-feasible proposals, continue from a random settled branch",
                          S="state-blind frozen contact atlas (Phase 2.12 Ez: 2.10b arm E with the atlas frozen): atlas top-2 per target mode first in the pool, labelled set 2 random + 2 disagreement + 2 atlas + novelty, continue from the rarest effect bin",
                          G0="graph-frontier play, no source graph: own graph only; labelled set 3 uniform + 2 frontier (predicted new node, kernel over own edges from the same cell) + 2 bridge (predicted gain in tipping ease / fixture approach) + 1 retry of a rare own edge; continue from the branch end with the highest frontier value",
                          G1="G0 + frozen mapped source graphs: at context k the graphs of this arm's finished contexts < k (similarity-weighted), mapped by canonical object axes; 1-2 mapped edges per decision first in the pool and one labelled slot; the sources are never updated by destination outcomes within a context",
                          G1s="G1 with the source graphs' source cells shuffled across their edges (same edges, wrong states): transfer-specific negative control"),
                play=dict(K=8, pool=30, decisions=6, settle=14, p_hold=0.25, reflex=2, scene_limit=150.0, intent_timeout=90, n_map=2, n_own=2, uniform_floor=3, frontier_slots=2, bridge_slots=2,
                          continue_score="1/sqrt(1+visits(dst node)) + 0.5 min(tip_ease/3, 1) + 0.3 [gap bin in touch/near] - 0.5 [not at rest]; epsilon 0.2 random; U random; S rarest effect bin",
                          kernel="Gaussian on standardised 12-d canonical contact features (atlas210b.features) over edges from the same source cell (unsigned cell fallback), bandwidth 1.0"),
                bins=dict(gravity_cell="cube-map cell of the canonical body-frame gravity direction, component threshold 0.4 (faces, edges, corners)", gap_bins="touch < 5 mm, near < 4 cm, far", yaw_bins="object longest axis vs fixture face, folded to [0, 45] deg, 15 deg bins", pos_bin="4 cm planar bins (position coverage only)",
                          node_key="cell | gap bin | yaw bin", tip_ease="COM height / min distance from COM projection to a support edge (geometry only)"),
                modes=dict(definition="multi-label per executed branch: contact (tool touched), env (fixture touched), tip_onset (peak tilt >= 25 deg), face_change (settled tilt >= 25 deg), mode = atlas210b.mode_of (tip > fixture > pivot > slide > none; no contact); tool-induced settled face change = face_change and contact",
                           coverage="distinct node keys (cell | gap | yaw) and distinct transitions (src cell, mode, dst cell) vs charged ticks; AUC = mean distinct count over the budget, normalised by the budget"),
                metrics=dict(primary=["distinct node keys per 1k charged ticks (AUC over the context budget)", "distinct (src cell, mode, dst cell) transitions per 1k ticks", "tool-induced settled face changes per context", "tick of the first tool-induced settled face change (censored at the budget)", "share of decision states with tip_ease >= 1.0 (tippable states reached)"],
                             transfer=["mapped edges: retrieved -> instantiated -> IK-feasible -> executed -> same mode as the source edge -> settled face change", "G1 - G0 and G1 - G1s paired by (context, seed) on the primary metrics", "ticks to reach the anchor's distinct-node count (first 4,000 ticks of the anchor as reference)"],
                             oracle="post-hoc only: at 6 decision states per (arm, context) of the anchor and the first-step contexts (stratified by tip_ease tercile), 100 sampled contacts executed from the saved state; P(tip candidate exists | state); never used by any policy"),
                gates=dict(g0="one command replays start -> candidate -> IK -> executed branch -> settled node from a saved state with no leak across branches (scripts/v213/smoke213.py)", g1="by 02:30 at least one real multi-edge path (continued branches) and one replayable edge, else reduced graph only",
                           g2="05:30 freeze graph data; WM fine-tune only if G0 or G1 shows a rare-mode/state-coverage gain over U (paired CI excluding 0 or >= +20 % mean) and a CPU fine-tune fits in 90 min", g3="07:00-09:15 graph-MPC only with same WM / same K; freeze by 09:15",
                           render_stop="2026-11-06 09:44 CET", deadline="2026-11-06 09:59 CET", t0="2026-11-05 21:59:52 CET"),
                memory=dict(slice="bdex.slice MemoryMax 18G, MemoryHigh 14G", per_job="3G cap (S: 4G), <= 10 simulator jobs at once, one render at a time", gate="job polls its cgroup memory.current / memory.max between scenes: >= 0.85 stop after an atomic checkpoint, >= 0.75 flush tick logs"),
                videos=dict(hero="G1 seed 1, every context in curriculum order: executed branches replayed from tick logs (truth), graph pane from the edge ledger; scene-reset slate between contexts",
                            microscope="anchor graph (G1 seed 1 = G0 seed 1 for the anchor): 20 verified edges, deterministic seeded sample stratified by mode (all face changes first, then fixture, pivot, slide, none), rendered from tick logs",
                            bridge="first scene of each anchor seed where any arm reached a tip_ease >= 1.0 state within 3 decisions: U / S / G0 synchronised by charged tick", dna="A-1-i vs B-1-i and A-1-i vs A-2-i: aligned node overlap, shared / source-only / target-only transitions, from the G1 graphs"),
                e4_scope="8/8/8 and 4/4/4 factor sets are declared in E4_FACTORS of this file but NOT run unless gates g1-g2 pass with time left; any omission is reported as such",
                E4_FACTORS=dict(tools_train=SP["tools"]["train"][:8], tools_test=SP["tools"]["test"][:4], targets_train=[a for a in SP["targets"]["train"] if TB["objects"][a]["family"] == "box"][:8], targets_test=[a for a in SP["targets"]["test"] if TB["objects"][a]["family"] == "box"][:4],
                                fixtures_train="8 single-box training recipes (2 per kind) by seed order", fixtures_test="4 OOD recipes (one per kind) by seed order"))
    body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True, default=float).encode()).hexdigest()
    OUT.parent.mkdir(parents=True, exist_ok=True); tmp = OUT.with_suffix(".tmp"); tmp.write_text(json.dumps(body, indent=1, default=float)); tmp.replace(OUT); Path("docs/cross_effector_wm_2_13/DESIGN_213.json").write_text(json.dumps(body, indent=1, default=float))
    print(OUT, body["sha256"][:12]); print("fixtures", {k: (v["hash"], v["fixtures"][0]["kind"], round(v["fixtures"][0]["gap"], 3), round(v["fixtures"][0]["turn_deg"], 1), round(v["fixtures"][0]["H_H"], 2)) for k, v in FX.items()})
    print("curriculum", order); print("realise rates", {c: ctxs[c]["realise_rate"] for c in order if ctxs[c]["realise_rate"] < 1})


if __name__ == "__main__":
    main()
