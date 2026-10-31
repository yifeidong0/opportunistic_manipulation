"""Phase 2.5 job files from the split: W40 world model (GPU) and the 40/10 evaluation cells with the Phase 2.4 final planner + two-stage proposals.
Datasets / libraries: only training effectors (oplay2 seq, oplay21 a/b22/c24, oplay22 g1-g4, oplay24 g5fp, oplay25 g6)."""
import json, glob, os
S = json.load(open("configs/oplay/split_2_5.json")); train, test = S["train"], S["test"]
def ds_for(e):
    pats = [f"results/oplay2/seq/*_{e}/ds", f"results/oplay21/play/*/{e}/ds", f"results/oplay22/play/g[1-4]/{e}/ds", f"results/oplay24/play/g5fp/{e}/ds", f"results/oplay25/play/g6/{e}/ds"]
    return sorted(d for p in pats for d in glob.glob(p) if os.path.exists(d + "/index.json"))
datasets = [d for e in train for d in ds_for(e)]
libs = [d + "/effect_library.json" for d in datasets if os.path.exists(d + "/effect_library.json")]
effs = ",".join(f"ycb:{e}" for e in train + test)
open("jobs/p25_wm.txt", "w").write("# Phase 2.5 W40: w768 ensemble on all training-effector play (test effectors excluded)\n"
    f"p25_wm_w40 8G -- bash scripts/p22_train_gpu.sh --config src/opportunistic_play/configs/phase24_wm_w768.yaml --dataset {' '.join(datasets)} --out results/oplay25/wm/w40 --seed 0 --cond-mode both --effectors {effs}\n")
PJ = '{"contact_match": true, "per_bin": 2, "abort_deg": 90.0, "w_library": 0.3, "horizon": 45, "w_brace": 1.0, "frac_brace": 0.3}'
PJL = '{"contact_match": true, "per_bin": 2, "abort_deg": 90.0, "w_brace": 1.0}'
L = " ".join(libs); lines = [f"# Phase 2.5 evaluation: L40 library ({len(libs)} files), W40 model; hybrid two-stage (final) and library-only; 5 starts x 3 goals per effector"]
import numpy as _np
_rng = _np.random.default_rng(25); _fam = S["families"]; lib_train = []
for f in sorted(set(_fam.values())):                                        # library-only control on the 10 test effectors + 2 training effectors per family
    m = sorted(e for e in train if _fam[e] == f); _rng.shuffle(m); lib_train += m[:2]
for grp, effs_ in (("eval_test", test), ("eval_train", train)):
    for e in effs_:
        if grp == "eval_train" and e not in lib_train:
            lines.append(f"p25_ev_hyb_{e} 3G -- python -m opportunistic_play.cli eval-mpc --config src/opportunistic_play/configs/phase22_step.yaml --policy skill_hybrid --checkpoint results/oplay25/wm/w40 --effector ycb:{e} --fixture step --library {L} --eval-seeds 5 --max-actions 300 --planner-json '{PJ}' --out results/oplay25/{grp}/hyb_w40_a300/{e} --video-every 2 --label p25_hyb_w40")
            continue
        lines.append(f"p25_ev_hyb_{e} 3G -- python -m opportunistic_play.cli eval-mpc --config src/opportunistic_play/configs/phase22_step.yaml --policy skill_hybrid --checkpoint results/oplay25/wm/w40 --effector ycb:{e} --fixture step --library {L} --eval-seeds 5 --max-actions 300 --planner-json '{PJ}' --out results/oplay25/{grp}/hyb_w40_a300/{e} --video-every 2 --label p25_hyb_w40")
        lines.append(f"p25_ev_lib_{e} 3G -- python -m opportunistic_play.cli eval-mpc --config src/opportunistic_play/configs/phase22_step.yaml --policy skill_template --effector ycb:{e} --fixture step --library {L} --eval-seeds 5 --max-actions 300 --planner-json '{PJL}' --out results/oplay25/{grp}/lib_l40_a300/{e} --video-every 2 --label p25_lib_l40")
open("jobs/p25_eval.txt", "w").write("\n".join(lines) + "\n")
print(len(datasets), "datasets,", len(libs), "libraries,", len(lines) - 1, "eval cells; g6 present for", sum(1 for e in train if glob.glob(f"results/oplay25/play/g6/{e}/ds/index.json")), "of", len(train))
