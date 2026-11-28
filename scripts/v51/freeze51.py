"""Phase 5.1 freeze (5.1.0): writes the immutable definition record results/phase_5_1/registry/freeze51.json (descriptor, distance, node-merge
tolerance, action signature, novelty threshold, charged-budget definition, collector mixtures, budgets and the seed schedule) and the
RESULTS_51.md §A text. Refuses to overwrite an existing freeze file (the comparison must not be re-frozen after it started).
  PYTHONPATH=src python3 scripts/v51/freeze51.py"""
import datetime, hashlib, json, sys
from pathlib import Path

sys.path.insert(0, "src")
from opportunistic_play.phase51 import desc51 as D

OUT = Path("results/phase_5_1/registry/freeze51.json")
BUDGETS = dict(smoke_ticks=400, dev_ticks=4000, confirm_ticks=8000, confirm_seeds=(0, 1, 2), dev_seed=0, nodedup_ticks=4000, nodedup_seeds=(0,), note="registered above the spec defaults (2000 / 4000) because a 400-tick smoke executes only ~9 transitions: ~50 charged ticks per transition, so 8000 ticks ~ 160 transitions per run; runs cost ~3 min each")
MIX = dict(Ours51=dict(coverage=0.35, connectivity=0.35, boundary=0.20, fresh=0.10), Cov51=dict(coverage=0.90, fresh=0.10), Conn51=dict(connectivity=0.90, fresh=0.10))
CFG = dict(k=4, k_matched=8, p_rand=0.2, p_construct=0.35, construct_families=("face", "near_step", "seated", "partial", "balanced", "edge_near", "edge_over"), cand_draws=12, novelty_tries=12, verify_max_repeats=2, verify_budget_frac=0.15, min_disk_gb=1.5, archive_reset_cap=6, g0c_root_p=0.1)
BARS = dict(near_duplicate_reduction_vs_M51=0.50, auc_gain_vs_U51_and_best_graph=0.20, route_replay_max_drop_pp=10, object_loss_max_increase_pp=5)
CHARGED = "root validation ticks + restore validation ticks + every executed branch's charged ticks (navigation, acquire, core, recovery, release, settle; aborted branches included) + verification repeats (charged, reported separately; they do not add unique coverage or edges)"


def main():
    if OUT.exists():
        print("freeze exists:", OUT); print(OUT.read_text()[:400]); return
    rec = dict(created=datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), descriptor=D.freeze_record(), node_merge="desc51.cell_key at resolution index 1 (10 mm, 15 deg) + partition (stable, support cell, contact flags) + velocity bins; sensitivity at index 0 (5 mm, 5 deg) and 2 (20 mm, 30 deg)", near_duplicate_audit="executed transitions whose (source cell, family) share an exact signature key or whose continuous signature distance to an earlier executed one at the same source cell is < novelty_threshold (1.0)",
               charged_ticks=CHARGED, budgets=BUDGETS, mixtures=MIX, collector_cfg=CFG, decision_bars=BARS, seed_schedule="root / proposal RNG = default_rng(1_000_003 * seed + 51); scene seed = play5 scene5(seed); identical across collectors for a given seed",
               families="slide, poke, yawarc, seat, hpivot, tpivot, recontact, to_edge, eflip5 (+ bounded random interaction at p 0.2 in uniform / fresh draws); to_edge and eflip5 enabled only after the 5.1.2 smoke validation recorded in RESULTS_51 §B")
    rec["sha"] = hashlib.sha256(json.dumps(rec, sort_keys=True, default=str).encode()).hexdigest()[:16]; OUT.parent.mkdir(parents=True, exist_ok=True); OUT.write_text(json.dumps(rec, indent=1, default=str))
    txt = f"""## A. Frozen definitions (freeze51.json sha {rec['sha']}, {rec['created']})
- Descriptor desc51_v1 (sha {rec['descriptor']['sha']}): COM position, rotation vector (raw and symmetry-reduced under the 8-element box group), speed / angular-speed bins {D.FREEZE['speed_bins_mps']} m/s / {D.FREEZE['omega_bins_rps']} rad/s, stable flag (|v| < {D.FREEZE['stable_v']}, |ω| < {D.FREEZE['stable_w']}), support cell (gravity cube-map cell of graph213), table / fixture / tool contact flags, fixture patch, object contact patch (face, uv, interior / edge band {1000 * D.FREEZE['edge_band_m']:.0f} mm / corner), tool contact mode (stick / slide / pivot / separating / impact), step gap and side, table-edge margin and overhang fraction.
- Cells: partition (stable, support, contact flags) × translation bins {tuple(1000 * x for x in D.FREEZE['trans_scales_m'])} mm × rotation-vector bins {D.FREEZE['rot_scales_deg']}° (registered approximation of SO(3) geodesic balls); node merge for the executed graph at 10 mm / 15° with compatible partition and velocity bins; sensitivity at 5 mm / 5° and 20 mm / 30°.
- Action signature: (source cell @10 mm/15°, family, object patch face + uv @{1000 * D.FREEZE['patch_uv_m']:.0f} mm, tool patch, approach cone {D.FREEZE['cone_az_deg']:.0f}° / {D.FREEZE['cone_el_deg']:.0f}°, push-direction azimuth {D.FREEZE['dir_az_deg']:.0f}°, preload bins {D.FREEZE['preload_bins_m']} m, speed classes {D.FREEZE['speed_classes']}, length bins {D.FREEZE['length_bins_m']} m / arc bins {D.FREEZE['phi_bins_deg']}°, executor version); continuous novelty vector scales {D.FREEZE['novelty_scales']}, threshold {D.FREEZE['novelty_threshold']}.
- Charged ticks: {CHARGED}.
- Budgets: smoke {BUDGETS['smoke_ticks']}, development {BUDGETS['dev_ticks']} (seed {BUDGETS['dev_seed']}), confirmation {BUDGETS['confirm_ticks']} × seeds {BUDGETS['confirm_seeds']}, Ours51-noDedup {BUDGETS['nodedup_ticks']} × seed {BUDGETS['nodedup_seeds']}. Mixtures: {MIX}. Collector constants: K = {CFG['k']} (matched siblings K = {CFG['k_matched']}), constructed-reset share of the coverage bucket {CFG['p_construct']}, verification ≤ {CFG['verify_max_repeats']} repeats and ≤ {CFG['verify_budget_frac']:.0%} of the budget, archive reset cap {CFG['archive_reset_cap']}, continuation root probability {CFG['g0c_root_p']}.
- Decision bars (unchanged from the spec): near-duplicate reduction ≥ {BARS['near_duplicate_reduction_vs_M51']:.0%} vs M51; AUC gain ≥ {BARS['auc_gain_vs_U51_and_best_graph']:.0%} vs U51 and the best graph baseline; route-replay drop ≤ {BARS['route_replay_max_drop_pp']} pp; object loss increase ≤ {BARS['object_loss_max_increase_pp']} pp.
"""
    p = Path("docs/cross_effector_wm_5_1/RESULTS_51.md"); s = p.read_text(); i = s.find("## A. Frozen definitions"); s = (s[:i] if i >= 0 else s) + txt; p.write_text(s); print("frozen", rec["sha"])


if __name__ == "__main__":
    main()
