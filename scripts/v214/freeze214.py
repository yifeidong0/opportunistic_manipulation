"""Phase 2.14 pre-registration (written before any 2.14 outcome is seen) -> results/phase_2_14/DESIGN_214.json (+ copy in docs/cross_effector_wm_2_14/).
Factors (all from existing assets; audited 2026-11-06 11:50 by loading every object and building every tool in the environment):
  tools   development T0 ycb:040_large_marker, T1 ycb:011_banana, T2 ycb:004_sugar_box (the Phase 2.13 tools), T3 ycb:013_apple (round), T4 ycb:030_fork
          (flat elongated), T5 ycb:007_tuna_fish_can (short cylinder); held-out tool H ycb:037_scissors (unseen category of SPLITS_210B).
  objects development O0 036_wood_block, O1 003_cracker_box, O2 Wrigley box (Phase 2.13), O3 008_pudding_box (flat box, standing poses ease 2.6),
          O4 061_foam_brick (near-cube, every face ease ~1), O5 073-e_lego_duplo (small brick); held-out P Whey_Protein_Chocolate_12_Packets (unseen
          instance of the box family, heavy near-cube, 6 stable faces), Q SCHOOL_BUS (unseen category, 4 stable faces). 071_nine_hole_peg_test was
          excluded: only two (flat) stable poses, so no support-face goal exists.
  fixtures i straight wall, ii low step, iii turned wall: the Phase 2.13 recipes (same selection rules).
  design   balanced sparse tuples: primary context (T_i, O_(i+j) mod 6, F_(2i+j) mod 3), j = 0..2 -> 18 contexts, every tool 3x with all three
          fixtures, every object 3x with all three fixtures, every fixture 6x (object and fixture are not aliased). OOD (confirmation only, never tuned on): H x {O0, O1, O3} x {i, ii, iii}; P x {T0, T1, T3}; Q x {T2, T4, T5} -> 9 contexts.
  budgets 12,000 charged ticks per context (amended from 6,000 before any primary run: the smoke measured 5,931 charged ticks per 12-decision scene, so 6,000 would be a single scene) (every labelled branch + settling, counterfactuals included), 12 decisions per scene, K = 8, pool 30,
          scene wall cap 600 s; one simulator per session (fixed fixture layout realised once per (context, seed) around the first start; later
          scenes re-draw only the object start pose), so every archived snapshot of a session is restorable in the same geometry.
  python scripts/v214/freeze214.py"""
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

SP = json.load(open("docs/cross_effector_wm_2_11/SPLITS_210B.json")); TB = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); OUT = Path("results/phase_2_14/DESIGN_214.json")
TOOLS = dict(T0="ycb:040_large_marker", T1="ycb:011_banana", T2="ycb:004_sugar_box", T3="ycb:013_apple", T4="ycb:030_fork", T5="ycb:007_tuna_fish_can", H="ycb:037_scissors")
OBJS = dict(O0="036_wood_block", O1="003_cracker_box", O2="Wrigley_Orbit_Mint_Variety_18_Count", O3="008_pudding_box", O4="061_foam_brick", O5="073-e_lego_duplo", P="Whey_Protein_Chocolate_12_Packets", Q="SCHOOL_BUS")
FIX = ("i", "ii", "iii")


def pick_fixtures():
    W = [r for r in SP["fixtures"]["train"] if r["n"] == 1]; f = lambda r: r["fixtures"][0]
    i = min([r for r in W if f(r)["kind"] == "wall" and abs(f(r)["turn_deg"]) < 3 and 0.02 <= f(r)["gap"] <= 0.05 and f(r)["H_H"] >= 0.8], key=lambda r: f(r)["gap"])
    ii = min([r for r in W if f(r)["kind"] == "step" and abs(f(r)["turn_deg"]) < 3 and f(r)["H_H"] <= 0.3 and f(r)["gap"] <= 0.03], key=lambda r: f(r)["gap"])
    iii = max([r for r in W if f(r)["kind"] == "wall" and 20 <= abs(f(r)["turn_deg"]) <= 35 and f(r)["gap"] <= 0.05], key=lambda r: abs(f(r)["turn_deg"]))
    return {"i": i, "ii": ii, "iii": iii}


def main():
    FX = pick_fixtures(); cfg = load_cfg(); objs = {k: ObjectModel.from_spec(object_spec(TB, v)) for k, v in OBJS.items()}; tools = {k: EffectorGeometry(v) for k, v in TOOLS.items()}
    tuples = [(f"T{i}", f"O{(i + j) % 6}", FIX[(2 * i + j) % 3], "primary") for i in range(6) for j in range(3)]   # fixture (2i+j) mod 3: every object meets all three fixtures, every tool meets all three, every fixture 6x
    tuples += [("H", o, FIX[k], "ood_tool") for k, o in enumerate(("O0", "O1", "O3"))] + [(t, "P", FIX[k], "ood_object_instance") for k, t in enumerate(("T0", "T1", "T3"))] + [(t, "Q", FIX[k], "ood_object_category") for k, t in enumerate(("T2", "T4", "T5"))]
    ctxs = {}
    for t, o, fk, role in tuples:
        cid = f"{t}-{o}-{fk}"; rec = FX[fk]; obj = objs[o]; V = np.asarray(obj.hull.vertices, float); rng = np.random.default_rng(int(hashlib.sha256(cid.encode()).hexdigest(), 16) % 2 ** 32); ok = 0; bx = None
        for _ in range(40):
            ip, yaw, xy, Rs = start_pose(rng, TB["objects"][OBJS[o]], cfg); b, _ = realize(rec, world_hull(V, Rs, xy)); ok += b is not None; bx = b if b is not None else bx
        ctxs[cid] = dict(id=cid, tool=TOOLS[t], object=OBJS[o], fixture=fk, recipe=rec["hash"], role=role, realise_rate=ok / 40, budget=12000, desc=descriptor(obj, tools[t], bx or [dict(half=[0, 0, 0], mu=0.6)]))
    primary = [c for c in ctxs if ctxs[c]["role"] == "primary"]; ood = [c for c in ctxs if ctxs[c]["role"] != "primary"]
    body = dict(frozen=time.strftime("%Y-%m-%d %H:%M CET"), phase="2.14", t0="2026-11-06 11:34 CET", deadline="2026-11-06 23:34 CET", parent_branch="nov_5_contact_graph_2_13", parent_commit="4d514e0", tools=TOOLS, objects=OBJS,
                fixtures={k: dict(hash=v["hash"], spec=v["fixtures"][0]) for k, v in FX.items()}, contexts=ctxs, primary=primary, ood=ood,
                seeds=dict(primary=[1, 2, 3], development=[11, 12], note="primary seeds are never used for a tuning decision; development seeds only for the Gt pilot"),
                hardware="20 CPU threads, RTX 3080 Laptop 8 GB present but torch 2.14.1+cpu (no CUDA in env opman; not changed within the budget), cgroup bdex.slice MemoryMax 19 GB / MemoryHigh 15 GB, 63 GB disk free",
                throughput_prior="Phase 2.13: 4,000-tick session 190-250 s at 10-11 parallel units; MPC trial 72 s mean (M0) / 80 s (graph); WM fine-tune 600 steps ~1.5 h on CPU under load. Phase 2.14 smoke (11:52, unloaded): one 12-decision scene = 5,931 charged ticks in 65 s wall, RSS 576 MB",
                play=dict(K=8, pool=30, decisions=12, settle=14, p_hold=0.25, reflex=2, scene_limit=600.0, intent_timeout=90, max_scenes=40, uniform_floor=3,
                          session="one simulator per (arm, context, seed); fixture layout realised once around scene 0's start pose (seed-determined, identical across arms); each later scene re-draws the object start pose (rejecting poses that intersect a fixture or leave the start region) by set_start + reset in the same simulator",
                          charged="ticks + settle ticks of every labelled branch, counterfactuals included; identical across arms; archive restores are counted separately and reported with a sensitivity analysis at 0 / 50 / 200 equivalent ticks per restore"),
                arms=dict(U="uniform feasible proposals, K = 8 labelled uniformly, continue from a random settled branch end (Phase 2.13 U)",
                          G0c="U proposals and labelled set; continue from the branch end with the highest local frontier value 1/sqrt(1+visits(node)) + 0.5 min(ease/3, 1) + 0.3 [touch/near] - 0.5 [not settled], epsilon 0.2 random (Phase 2.13 kept method)",
                          Ua="archive control: every settled branch end of the session is stored as a full restorable snapshot (object pose/velocity, robot q/qd, fixture pose, provenance, charged cost); at each decision an eligible archived snapshot is drawn uniformly and restored; same storage, reservoir and eligibility as Gg",
                          Gg="global frontier graph: same archive as Ua; node chosen by softmax (temperature 0.3) of the priority below, entry within the node uniformly among its reservoir; with probability 0.2 a uniform archive draw (which includes the current branch ends)",
                          Gt="cold-start transfer: G0c plus, while the context's charged ticks are below the frozen window, up to 4 transferred candidates per decision from the frozen G0c graphs of the other primary contexts of the same seed (aligned by canonical axes), ranked by the frozen advantage predictor; they compete for the K - 3 non-uniform labelled slots with the local candidates (no guaranteed slot; uniform floor 3 of 8 = 37.5 %); transfer off after the window",
                          Gts="Gt with the source-edge-to-destination-state assignment shuffled (matched negative control)"),
                priority=dict(form="w_n/sqrt(1+node_visits) + w_t*min(ease/3,1) + w_f*[gap touch/near] + w_i*new_node_yield(node; Laplace 0.5/1) + w_u/sqrt(1+node_expansions) - w_e*log(1+entry_expansions) - w_d*dead_end_rate(node) - w_r*[restore, not a current branch end] - w_q*[not settled]",
                              w=dict(w_n=1.0, w_t=0.5, w_f=0.3, w_i=0.5, w_u=0.3, w_e=0.5, w_d=0.5, w_r=0.1, w_q=0.5), temperature=0.3, epsilon=0.2,
                              dead_end="an expansion whose 8 branches produced no settled end or no node different from the source", reservoir="<= 5 snapshots per node; a new snapshot replaces the most-expanded one of its node only if its COM is > 3 cm or its yaw > 20 deg from every stored one; otherwise dropped",
                              eligibility="restores deterministically (checked on 20 random entries in the smoke test), settled, same session (context, seed, fixture layout), has a feasible pool at expansion (else counted as a dead end)"),
                transfer=dict(windows_declared=["10 % of the budget (1,200 ticks)", "20 % (2,400 ticks)"], capacity=4, predictor="logistic advantage predictor fitted on the Phase 2.13 G1 mapped-edge logs (development data) from source-edge labels, alignment kind, gap / size / mass / tipping-ease differences and descriptor distance; frozen as JSON before the pilot; descriptor-distance ranking as the baseline",
                              pilot="development seeds 11-12, the 6 primary contexts of tools T0-T1 (sources = G0c dev graphs of the other 5): window {10 %, 20 %} x ranking {predictor, descriptor}; keep rule: highest mean paired Gt - G0c distinct-node AUC at 20 % of the budget; ties -> descriptor, 10 %",
                              primary_metrics="node / transition AUC at 5 / 10 / 20 %, ticks to 80 % of U's final node count, first useful transition (new node, flat-to-standing, face change); final metrics mandatory", funnel="retrieved -> matched -> instantiated -> IK feasible -> selected -> executed -> same mode -> new node -> flat-to-standing -> settled face change"),
                metrics=dict(grid=[0.05, 0.1, 0.2, 0.5, 1.0], exploration=["distinct nodes", "distinct transitions", "node-curve AUC", "tool-induced settled face changes", "fixture-assisted face changes", "flat-to-standing/edge transitions (settled dst tip ease >= 1 from src < 1)", "standing/edge-to-face-change conversion", "first rare event (censored)", "archive selection entropy, repeated expansions, dead-end rate, restore failures", "new-node yield per expansion", "high-force ticks per 1k", "RSS peak"],
                             contrasts_primary=["Gg-G0c", "Gg-Ua", "G0c-U", "Ua-U", "Gt-G0c", "Gt-Gts"], stats="paired by (context, seed), cluster bootstrap 4,000 resamples, 95 % intervals; MPC: paired discordant counts and exact binomial (McNemar) test"),
                wm=dict(init="results/oplay210/wm/c5w", steps=600, lr=2e-4, n_fix=1, seed=0, data="all COMPLETE primary-context sessions of the arm, seeds 1-3 (equal charged budget by construction: 18 x 3 x 12,000 ticks)", arms=["U", "G0c", "Gg"], G0="only if G0 play is run (priority 4)",
                        heldout="U play of the 9 OOD contexts, seed 1 (never used for training); free-running error by realised motion class at 10/30/60 ticks (wm_err213 protocol)"),
                mpc=dict(trials_per_context=dict(reorientation_yaw=4, reorientation_face=4, reposition=2, repose=4), start_classes="alternating flat (ease < 1) / tippable (>= 1) start poses where the object has both", contexts="18 primary + 9 OOD = 27 -> 378 trials", cap_ticks=600, scored=24, graph_k=6, rule="graph candidates replace the planner's own proposals (same scored count)",
                         controllers=dict(M_U="WM_U + U graph cache", M_G0c="WM_G0c + G0c cache", M_Gg="WM_Gg + Gg cache", M_none="WM_G0c, no graph", M_G0c_shuf="WM_G0c + shuffled G0c cache", M_cacheG0c_wmU="WM_U + G0c cache", M_c5w="no fine-tune WM, no graph (2.13 M0 reference)"),
                         priority=["M_U, M_G0c, M_Gg on all 378 trials", "M_none, M_G0c_shuf, M_cacheG0c_wmU on the face + repose strata (216 trials)", "M_c5w on the face + repose strata"], target="300 valid paired trials, >= 100 face/repose; achieved counts reported with intervals"),
                videos="same-scene 2x2 comparisons (U / G0c / Ua / Gg) selected by rules declared in DECISIONS before looking; archive-selection diagnostics figure; MPC clips only if time remains after the 11:35 render stop (22:40 CET)",
                schedule=dict(design_freeze="12:14", smoke="12:14-13:34", play_panel="13:34-15:50", wm_and_coldstart="15:50-18:05", mpc="18:05-22:10", final="22:10-23:34"))
    body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True, default=float).encode()).hexdigest(); tmp = OUT.with_suffix(".tmp"); tmp.write_text(json.dumps(body, indent=1, default=float)); tmp.replace(OUT)
    Path("docs/cross_effector_wm_2_14/DESIGN_214.json").write_text(OUT.read_text()); print(OUT, len(ctxs), "contexts", body["sha256"][:12]); print({c: round(x["realise_rate"], 2) for c, x in ctxs.items()})


if __name__ == "__main__":
    main()
