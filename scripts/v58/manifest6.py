"""Phase 5.8 -> Phase 6 configuration manifest (EXECUTION_58 deliverable): the selected Phase 6 predictor and controller, the frozen
definitions of the three large-study factors Phase 5.8 executed (outcome / per-tick / hybrid; MLP / DiT; geometry levels), with sha256 of every
checkpoint, data file and scripts/v58 source file, the root suites already used (not to be reused for selection), and the evidence pointers.
  python3 scripts/v58/manifest6.py   -> results/phase_5_8/manifests/phase6_config.json"""
import hashlib, json, os, subprocess, time
from pathlib import Path

sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]
MD = Path("results/phase_5_8/models"); CTL = "--arm wm --pool full --max-decisions 24 --stop-rot 12 --stop-pos 2.4 --kin-check --refine-multi --wm-sel hinge --pool-mult 2"
m = dict(
    created=subprocess.check_output(["date", "+%Y-%m-%d %H:%M %Z"]).decode().strip(), git_head=subprocess.check_output(["git", "rev-parse", "HEAD"]).decode().strip(),
    note="Nothing committed (user rule); code identified by file hashes below. Decision text: docs/cross_effector_wm_5_8/DECISION_58.md.",
    selected=dict(
        predictor="outcome model (O): settled end pose + landing face + loss probability per candidate primitive; no per-tick rollout in the planner",
        family="DiT (scripts/v57/dit57.py DIT_a recipe; 8 DDIM samples x 10 steps per candidate as equally weighted outcome modes)",
        geometry="G0 (no geometry input)",
        training_data="all Phase 6 training candidates of the privileged teacher (as C_all used all 90 206 Phase 5.5 candidates)",
        reference_arm="C_all recipe (3-member outcome MLP, pc55b face head) trained on the same data -- the Phase 5.7 reference",
        controller=dict(script="scripts/v56/mpc56x.py (Ours 5.6, unchanged)", flags=CTL, env="P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OMP_NUM_THREADS=1"),
        inference="GPU or fewer DDIM steps required: 10 s per decision on one CPU thread (Phase 5.8 smoke / Gate C), above one primitive's 2-4 s",
        conditions="O-DiT has not been compared with C_all at equal (all) data on the block system; Phase 6 must run that paired comparison first"),
    factors=dict(
        predictor=dict(
            O=dict(spec="pc55b:<model dir> (MLP) / dit57:<model dir> (DiT)", trained_on="identical candidates as L1"),
            L1=dict(spec="l158:<model dir>[:samples:steps]", script="scripts/v58/l158.py + pred58.L1Core", start_state="planning-time (l158.plan_state; first-tick modes = training-split prior results/phase_5_8/models/m0_prior_ga58.json)",
                    end_rule="cumulative end probability > 0.5", clamp="training mean +- 8 sd", h_max=160, plan_start_transitions="off (I11: worse for both families)", dit_sampling="2 samples x 2 DDIM steps"),
            H=dict(spec="h58:<L1 dir>|<O spec>|<tag>[|samples:steps]", gate="veto (p_lost = 1) if < 50 % members predict tool contact, L1 p_lost > 0.5, or end-rotation spread > validation p95 (results/phase_5_8/models/gate58.json); skipped if every candidate is vetoed")),
        family=dict(MLP="3-member ensemble (O 2.76 M, L1 2.31 M parameters)", DiT="conditional DiT (O 2.89 M, L1 2.90 M parameters)"),
        geometry=dict(G0="none", G1="6-d global vector (scripts/v57/geomvec57.py)", G2="PointNet z_obj / z_tool / z_fix, 32-d each from 256 / 256 / 128 surface points (scripts/v58/geom58.py, trainb58.GeoEnc)",
                      G3="G2 + per-candidate patch (16 contact + 16 support points) + contact normal / push tangent (geom58.patch_one)", spec="gb58:<model dir>|<combo>", augmentation="keep 75 % of points per training step")),
    checkpoints={p.name: sha(p / "model.pt") for p in sorted(MD.iterdir()) if (p / "model.pt").exists()},
    model_files={f: sha(MD / f) for f in ("gate58.json", "m0_prior_ga58.json") if (MD / f).exists()},
    data={p.name: sha(p) for p in sorted(Path("results/phase_5_8/data").glob("*")) if p.is_file() and p.suffix in (".pt", ".npz")},
    code={str(p): sha(p) for p in sorted(Path("scripts/v58").glob("*")) if p.is_file()},
    used_root_suites=dict(smoke58="696-707 (development)", gbcl58="708-719 (Gate B, incl. held-out combination a)", conf58="672-695 (Gate C, run once; now previously evaluated)",
                          training="ga58 roots 1000-1411; Gate B roots 2000+"),
    evidence=dict(report="docs/cross_effector_wm_5_8/REPORT_58.md", decision="docs/cross_effector_wm_5_8/DECISION_58.md", gate_c="results/phase_5_8/analysis/conf58_*_vs_*.json",
                  gate_b="results/phase_5_8/analysis/gateB_offline.json, gateB_closed.json, gateB_closed_a.json", gate_a="results/phase_5_8/analysis/gateA_offline*.json, gateA_hybrid.json, smoke58_*.json, smokechk_*.json"))
p = Path("results/phase_5_8/manifests/phase6_config.json"); t = p.with_suffix(".tmp"); t.write_text(json.dumps(m, indent=1)); os.replace(t, p); print(p, len(m["checkpoints"]), "checkpoints", len(m["data"]), "data files", len(m["code"]), "code files")
