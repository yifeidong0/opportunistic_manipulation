"""Phase 5.2 freeze (Gate 5.2.0): results/phase_5_2/registry/freeze52.json — layout hash, budgets, Ours52 stage / mixture / adaptation rules,
route programs, signature fields, effective-action thresholds, metrics, decision bars, seeds, WM and MPC protocol constants. Refuses to
overwrite.   PYTHONPATH=src python3 scripts/v52/freeze52.py"""
import datetime, hashlib, json, sys
from pathlib import Path

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "scripts/v5"); sys.path.insert(0, "scripts/v51")
from opportunistic_play.phase51 import desc51 as D
import scene52 as S

OUT = Path("results/phase_5_2/registry/freeze52.json")
FREEZE = dict(
    budgets=dict(smoke_ticks=600, dev_ticks=10000, dev_seed=0, confirm_ticks=40000, confirm_seeds=(0, 1, 2), nonovelty_ticks=10000, nonovelty_seed=0, eval_collection=dict(arm="Ours52", seed=9, ticks=10000, use="sealed common held-out set for the offline WM gates; never used for training or selection")),
    collectors=dict(U52="uniform source (root 0.2 / archive 0.8) and uniform feasible family / parameter draws, K = 4 per decision", G3R52="Phase 3 local graph-guided continuation reproduced from Phase 5.1 (new-node-first child continuation, root 0.1)", Cov51R52="Phase 5.1 coverage-only selector (low-density source + cost-aware strata proposals + novelty cache, constructed share 0.10) on the 5.2 layout", Ours52="stage A uniform bootstrap for ticks [0, 8000) then stage B: uniform 0.15 / generic coverage 0.15 / route coverage 0.70 (table, fixture, edge pivot; adaptive weights every 2000 ticks, bounds [0.15, 0.50] of the route bucket)", Ours52_noNovelty="Ours52 with the novelty cache disabled (one seed, 10000 ticks, optional)"),
    route_programs=dict(table_pivot=["tpivot (upper-side / upper-edge contact, inward preload, arc about a support edge; CW / CCW axes, several moment arms, short / medium / long horizons, matched low-torque controls = poke)"], fixture_pivot=["seat (transport toward the fixture until contact)", "hpivot (pivot over the fixture edge)"], edge_pivot=["to_edge (transport to a safe overhang)", "eflip5 (flip about the table-edge axis, recover onto the table)"], controls="matched purely-inward pokes at the same patches (no-rotation controls)"),
    constructed_sources=dict(table_pivot=("partial", "balanced"), fixture_pivot=("near_step", "seated"), edge_pivot=("edge_near", "edge_over"), max_share_of_route_ticks=0.40, label="constructed_pre_pivot (never root-reachable)"),
    adaptation=dict(window_ticks=2000, score="marginal new orientation cells + new contact-mode cells per 1000 ticks + 2 x complete route transitions per 1000 ticks - entry-failure rate - 2 x loss rate (z-scored across routes)", bounds=(0.15, 0.50), logged="results/phase_5_2/runs/<run>/registry/adapt.jsonl"),
    signature=dict(fields=("source cell @10 mm / 15 deg", "route", "stage", "family", "object patch face + uv @20 mm", "tool patch", "pivot axis bin (CW / CCW x body axis)", "approach cone", "push-direction azimuth", "preload bin", "speed bin", "duration class", "fixture gap bin / overhang bin", "executor version"), batch_diversity="a batch must differ in >= 2 of patch, moment direction, magnitude, duration, route stage", verification_cap=0.05, novelty_threshold=D.FREEZE["novelty_threshold"]),
    effective_action=dict(translation_m=0.01, rotation_deg=5.0, impulse_Ns=0.05, note="an executed action is effective when the object moved >= 1 cm or rotated >= 5 deg or the tool-object contact impulse integral >= 0.05 N s"),
    metrics=dict(orientation_cells="rotation-vector bins at 15 deg (translation ignored), raw and symmetry-reduced", support_faces="stable support cells (gravity cube-map faces)", support_transition_matrix="source support -> destination support over settled transitions", contact_modes=("free", "acquisition", "stick", "slide", "pivot", "slip", "release", "loss"), route_stage_transitions="complete (prep -> pivot -> settled new support) chains", face_changes_per_1k="settled support-face changes per 1000 charged ticks", action=("signature cells + entropy", "unique per 1k", "patch coverage", "direction coverage", "magnitude / duration", "pivot-axis coverage", "conditioned on route / support", "effective-action rate", "near-duplicate rates", "no-contact / no-motion / abort / loss")),
    decision_bars=dict(orientation_support_auc_gain=0.25, face_changes_per_1k_gain=0.50, unique_effective_signatures_per_1k_gain=0.20, loss_increase_pp_max=5, replayable_routes_min=2, references=("U52", "G3R52")),
    wm=dict(model="ensemble MLP (phase5/ens5 recipe), 5 members, fixed 40-tick horizon, chunks5 tokens + a 20-dim route / action descriptor token", capacity_screen=("w128 d3", "w256 d3", "w512 d3"), selection="smallest width whose validation composite (rot40 on face-change chunks + same-start regret) is within 5 % of the best and whose train-val gap stays bounded", training="batch 128, lr 2e-4 warmup 500, val every 500 steps, early stop on the composite with patience 6 evaluations, max 12000 steps; best / last checkpoints", split="root lineage (hash % 5 == 0 -> val) and same-start sibling groups never split", matched_count="deterministic subsample of every dataset to the smallest admitted transition count"),
    mpc=dict(controllers=("random", "WM-U52", "WM-G3R52", "WM-Cov51R52", "WM-Ours52", "privileged simulator"), oracle_gate="privileged selector >= 60 % support-face-change success on a 20-root smoke panel", dev_roots=24, confirm_roots=96, goals=("orientation-only: target support face (face change) or yaw", "full pose: face change + COM position"), episode_limits=dict(planar=6, route=10)),
    seed_schedule="rng = default_rng(1_000_003 * seed + 52); scene seed = play5 scene5(seed) with the 5.2 fixture; identical across collectors for a given seed", disk=dict(reserve_gb=1.2, hard_stop_gb=1.25))


def main():
    if OUT.exists():
        print("freeze exists", OUT); return
    rec = dict(created=datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), layout=S.LAYOUT, descriptor=D.freeze_record(), **FREEZE); rec["sha"] = hashlib.sha256(json.dumps(rec, sort_keys=True, default=str).encode()).hexdigest()[:16]
    OUT.parent.mkdir(parents=True, exist_ok=True); OUT.write_text(json.dumps(rec, indent=1, default=str)); print("frozen", rec["sha"])


if __name__ == "__main__":
    main()
