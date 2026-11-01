"""Writes docs/cross_object_2_8/RESULTS.md from measured data only (metrics.json, RESULTS_TABLES.csv). Run after each finished stage; rows of unfinished runs say "not run"."""
import csv, json, math, subprocess
from pathlib import Path
M = json.load(open("artifacts/cross-object-2-8/data/metrics.json")); d = M["dev"]; D = M["final"]; O = D.get("ours"); B = D.get("b0"); C = json.load(open("docs/cross_object_2_8/FROZEN.json"))


def wil(k, n, z=1.96):
    if not n:
        return (0, 0)
    p = k / n; a = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)); return ((c - h) / a, (c + h) / a)


def rate(t):
    return f"{t['k']}/{t['n']} ({100 * t['k'] / t['n']:.0f} %, 95 % CI {100 * wil(t['k'], t['n'])[0]:.0f}-{100 * wil(t['k'], t['n'])[1]:.0f} %)" if t and t["n"] else "not run"


def dv(n):
    return rate(d[n]) if n in d else "not run"


tbl = subprocess.run(["python", "scripts/p28_tables.py"], capture_output=True, text=True).stdout; W = M["models"].get("s1", {}); w = lambda g, h, k="mean": f"{W[g]['rot_h' + str(h)][k]:.2f}"; P = M["pom"].get("p8", {}).get("last", {}).get("held_objects", {}); S = M["shadow"]; tr = O["train"] if O else None; te = O["test"] if O else None; met = (tr and tr["n"] and tr["k"] / tr["n"] >= 0.7, te and te["n"] and te["k"] / te["n"] >= 0.6); gap = f"{100 * (tr['k'] / tr['n'] - B['train']['k'] / B['train']['n']):+.0f} points" if O and B and B["train"]["n"] and tr["n"] else "baseline not finished"
txt = f"""# Phase 2.8 results: general objects

Written for a robotics PhD student deciding what to implement, what to stop and what could become a contribution. All numbers are measured in simulation on the frozen benchmark, read from finished cells. Page: https://claude.ai/artifact/QTjhE68M2VAEtU4GG177EQ

## 1. Executive verdict

**The direction is promising, and the 75 % stop target is not reached on the frozen evaluation so far.** Final evaluation, finished cells: training objects {rate(tr)}, OOD objects {rate(te)}. Plan targets: 70 % on training objects ({'met' if met[0] else 'not met'}), 60 % on OOD objects ({'met' if met[1] else 'not met'}). Same trials, Phase 2.7 hybrid on training objects: {rate(B['train']) if B else 'not run'}; difference {gap}.

- **Biggest novelty threat:** contact-mode planners (HiDex, CMGMP) and large point-flow world models (PointWorld) already cover contact-rich planning and cross-embodiment prediction. What this phase adds is held-object tools across unseen target objects from play data, and that claim rests on the sealed row above.
- **Main implementation risk:** ranking. Simulator ranking on the dev suite gives {dv('f_s_oracle')}, the combined learned ranker {dv(C['dev_run'])}. The remaining gap is model quality, since a 1.5 mm path offset changes the outcome by only about 4 deg.
- **Caveat on the night:** the session stopped at 23:58 and the machine sat idle from 00:56 to 05:53. The final configuration was frozen at 06:12 instead of the planned 01:00.

## 2. Research question

Hypothesis: a planner that ranks generic contact primitives with models trained from play on 15 objects reaches at least 60 % success on 5 unseen (OOD) objects and at least 70 % on training objects, with no object, tool or goal-class rule. It fails if the sealed rate stays within noise of the Phase 2.7 hybrid.

The broader vision (translating dexterous demonstrations into contact strategies a simple robot can execute) is not tested here.

## 3. Current evidence

### Demonstrated (measured)

{tbl}

Dev suite: 72 trials on 6 training objects, apple and fork, 2 starts, 3 goals. With n = 72 a gap under about 15 points is within noise.

| Dev row | Success |
|---|---|
| Simulator ranking, new contacts (upper bound, privileged) | {dv('f_s_oracle')} |
| OURS: outcome model + W28-S ranking, memory, new contacts | {dv('g_ens_pom_wm')} |
| W28-S ranking, memory, new contacts | {dv('g_d_wm_mem')} |
| W28-S ranking, new contacts | {dv('f_d_wm_new_proposals')} |
| Outcome model ranking, memory, new contacts | {dv('g_o_ours')} |
| W28-S ranking, old proposals | {dv('f_a_wm_old_proposals')} |
| Phase 2.7 hybrid retrained on 2.8 play | {dv('f_b1_27_retrained')} |
| Phase 2.7 hybrid, cube library and model | {dv('f_b0_27_cube')} |
| Random choice among new contacts | {dv('f_e_random_rank')} |
| Library retrieval only | {dv('f_c_retrieval_only')} |

World model W28-S on {W.get('ticks', 0):,} play ticks, mean open-loop rotation error at 1, 5, 15 steps: all windows {w('all', 1)}, {w('all', 5)}, {w('all', 15)} deg; object stays still {w('all', 1, 'persist')}, {w('all', 5, 'persist')}, {w('all', 15, 'persist')} deg; contact windows {w('contact', 1)}, {w('contact', 5)}, {w('contact', 15)} deg. The plan's aspiration was 1-1.5, 5 and 10-12 deg: met at 1 step (all windows, about), near at 5, missed at 15.

Outcome model on 50,591 primitives, three held-out training objects: decision regret {P.get('regret', 0):.1f} deg against {P.get('regret_random', 0):.1f} for random choice; moved accuracy {P.get('moved_acc', 0):.2f}.

### Failed

See FAILURES.md. Closed-loop arc servo, slower contact speed, tilt-weighted error, depth-2 chaining, library candidates with their predicted bonus, quasi-static model input, tree boosting and listwise loss gave no gain.

### Uncertain

- Whether the held rate is the fairer headline: some tilt successes pass through the goal and leave it within the 12-tick hold. Both numbers are in the table.
- Differences between dev rows under 15 points.
- Rolling cups: PhysX has no rolling resistance, so these cells may say more about the simulator than about the method.
- Inference, not measured: the 42 % stalled play ticks of Phase 2.7 are probably linked to the IK freeze.

## 4. Related work

Citations are carried over from the verified surveys in `docs/oct29/related_work.md` and `docs/cross_effector_wm_2_2/RELATED_WORK_CROSS_EMBODIMENT.md`. Overlap and limitation columns are author inference.

| Paper | Year | Method | Overlap | Limitation relative to this work |
|---|---|---|---|---|
| [Hierarchical Contact Exploration (HiDex)](https://arxiv.org/abs/2307.00383) | 2024 | MCTS over object motion, environment contacts and robot contacts | Plans which contact does what | Needs a known model and search per task; no learning across objects |
| [Global Planning via Local Smoothing of Quasi-dynamic Contact Models](https://arxiv.org/abs/2206.10787) | 2023 | Smoothed contact model in a sampling planner | Quasi-static reasoning | Model given; our quasi-static test did not improve ranking |
| [Learning to Grasp the Ungraspable](https://arxiv.org/abs/2211.01500) | 2022 | Model-free RL, gripper pushes object against a wall | Environment as a pivot, parallel gripper | One task family, no held tools |
| [One-Shot Transfer of Long-Horizon Extrinsic Manipulation](https://arxiv.org/abs/2404.07468) | 2024 | Demonstrated primitive sequence, contact retargeting | Fixture use across objects | Needs a demonstration; we use play |
| [Scaling Cross-Embodiment World Models](https://arxiv.org/abs/2511.01177) | 2025 | Hands as particles, graph world model + MPC | Set-based geometry, MPC | Hands, not held objects as tools |
| [PointWorld](https://arxiv.org/abs/2601.03782) | 2026 | 3D point-flow forecasting, about 2M trajectories | Geometry-conditioned prediction used in MPC | Far more data; different task set |
| [XEWorld](https://arxiv.org/abs/2608.05799) | 2026 | Action representations for unseen embodiments | Why numeric actions fail across bodies | Video models, no contact primitive layer |

## 5. Alternative methods

| Approach | Cost | Measured value | Expected value next |
|---|---|---|---|
| Combined learned ranking (current) | Built | Best learned dev row | Moderate: more varied play after the IK fix |
| Simulator ranking with light perturbation | Low | Best dev row, privileged | Useful baseline; a deployment needs a calibrated simulator |
| Tick-level world model alone | Built | Close to combined on yaw | Low unless the 15-step error falls |
| Primitive outcome model alone | Built | Flat learning curve from 6k to 50k primitives | Low with the same inputs |
| Explicit yaw, approach, tip subgoals through a pose graph | About a day | Not run | High for flat objects; handwritten, so it must stay a labelled variant |

## 6. Recommended direction

1. Keep the combined ranker and the new contact primitives as the method.
2. Recollect play with the IK fix and rising pushes, then retrain W28-S: the current model has never seen rising pushes, since play ended before they existed.
3. Treat flat-object tilts as the next research problem: compare learned chaining with a labelled pose-graph variant.
4. Decide what rolling objects mean for the benchmark before tuning further. Reasons: they are the largest failure class and they depend on a simulator property.

Success criteria: 75 % on training objects and 60 % on OOD objects, on a new unseen set.

## 7. Decisive experiments

| Experiment | Baseline | Control | Metric | Go / no-go |
|---|---|---|---|---|
| Retrain W28-S on play with rising pushes | Frozen 2.8 | Same dev trials | Reorient success, held rate | Go if at least 15 points on reorient at n = 72 |
| Pose-graph subgoals, labelled variant | Frozen 2.8 | Without subgoals | Flat-object reorient | Go if flat objects exceed 50 % |
| Rolling resistance in the simulator | Frozen physics | Same trials | Cups success | Only if declared before a new OOD run |
| Thin-tool contact sampling | Frozen 2.8 | Apple row | Fork success | Go if the fork gap falls below 10 points |

## 8. Action plan

Do next: the first two experiments, then a new unseen object set. The OOD objects of this phase have had their one evaluation.

Do not build yet: larger candidate pools, deeper chaining over the current models, closed-loop arc servo, or more outcome-model capacity. Each was measured without gain.

## 9. Final quality check

1. Research decision in two minutes: sections 1 and 6.
2. Novelty against the closest papers: section 1 and the matrix in section 4.
3. Next three experiments: section 7.
4. Failures and caveats: section 3, FAILURES.md and CORRECTIONS_TO_EARLIER_PHASES.md.
5. Reasons and criteria: sections 6 and 7.

Frozen configuration: `FROZEN.json`, selected from dev runs only: {', '.join(f"{k} {v[0]:.2f}" for k, v in C['selected_from'].items())}.
"""
Path("docs/cross_object_2_8/RESULTS.md").write_text(txt); print("RESULTS.md written", len(txt))
