#!/usr/bin/env python
"""Phase 2 driver: continual cross-effector pipeline on the fixed-step scene.
Sequence (configs/oplay/effector_split.json): for each training effector e_i:
  1. knowledge-guided play (archive + shared WM from e_1..e_{i-1}; the first effector starts cold),
  2. merge its archive into the shared archive,
  3. incremental WM update (init from the shared model, balanced replay over all effectors so far),
  4. at ablation positions: matched-budget arms independent / wm_guided / archive_guided (full = the sequence run) + evals.
Every stage is a guarded CLI job; this script only writes job files and chains queues (resumable: finished stages are skipped).
  python scripts/phase2_driver.py --budget 4000 --stage collect|all
"""
import argparse, json, subprocess, sys
from pathlib import Path

R = Path(__file__).resolve().parents[1]
split = json.loads((R / "configs/oplay/effector_split.json").read_text())
CFG = "src/opportunistic_play/configs/phase2_step.yaml"
OUT = "results/oplay2"


def eff(e):
    return f"ycb:{e}"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--budget", type=int, default=4000); ap.add_argument("--wm-steps", type=int, default=1500)
    ap.add_argument("--eval-starts", type=int, default=5); a = ap.parse_args()
    seq = split["sequence"]; jobs_seq = []; jobs_abl = []
    shared_arch = f"{OUT}/shared/archive.json"; shared_wm = f"{OUT}/shared/wm"
    for i, e in enumerate(seq):
        ds = f"{OUT}/seq/{i:02d}_{e}/ds"; wm_prev = shared_wm if i > 0 else None
        init = (f"--init-archive {shared_arch} --init-wm {shared_wm}" if i > 0 else "")
        replay = " ".join(f"{OUT}/seq/{j:02d}_{seq[j]}/ds" for j in range(i))
        cmds = [f"python -m opportunistic_play.cli collect --config {CFG} --effector {eff(e)} --fixture step --teacher none --seed 0 --steps {a.budget} --out {ds} {init} --video-every 2 --video-episodes 4",
                f"python scripts/phase2_merge_archive.py {ds}/archive.json {shared_arch}",
                f"python -m opportunistic_play.cli train-wm --config {CFG} --dataset {ds} --out {shared_wm} --seed 0 --steps {a.wm_steps} --cond-mode both --effectors {','.join(eff(x) for x in seq + split['ood_familiar'] + split['ood_novel'])}"
                + (f" --init {shared_wm} --replay {replay}" if i > 0 else "")]
        if (i + 1) in split["ablation_positions"]:
            cmds.append(f"python -m opportunistic_play.cli eval-mpc --config {CFG} --policy play_mpc --checkpoint {shared_wm} --effector {eff(e)} --fixture step --archive {ds}/archive.json --eval-seeds {a.eval_starts} --max-actions 120 --out {OUT}/seq/{i:02d}_{e}/eval_full --video-every 2 --label full")
        jobs_seq.append(f"p2_seq_{i:02d}_{e} 4G -- bash -c {json.dumps(' && '.join(cmds))}")
        if (i + 1) in split["ablation_positions"] and i > 0:
            # matched-budget arms from the SAME pretrained shared model (snapshot before this effector) and matched archive state
            snap_wm = f"{OUT}/seq/{i - 1:02d}_{seq[i - 1]}/wm_snapshot"; snap_arch = f"{OUT}/seq/{i - 1:02d}_{seq[i - 1]}/archive_snapshot.json"
            for arm, ia, iw in (("independent", "", ""), ("wm_guided", "", f"--init-wm {snap_wm}"), ("archive_guided", f"--init-archive {snap_arch}", "")):
                d = f"{OUT}/abl/{i:02d}_{e}/{arm}"; ds_a = f"{d}/ds"; wm_a = f"{d}/wm"
                c = [f"python -m opportunistic_play.cli collect --config {CFG} --effector {eff(e)} --fixture step --teacher none --seed 0 --steps {a.budget} --out {ds_a} {ia} {iw} --video-every 2 --video-episodes 8",
                     f"python -m opportunistic_play.cli train-wm --config {CFG} --dataset {ds_a} --out {wm_a} --seed 0 --steps {a.wm_steps} --cond-mode both --effectors {','.join(eff(x) for x in seq + split['ood_familiar'] + split['ood_novel'])} --init {snap_wm} --replay {replay}",
                     f"python -m opportunistic_play.cli eval-mpc --config {CFG} --policy play_mpc --checkpoint {wm_a} --effector {eff(e)} --fixture step --archive {ds_a}/archive.json --eval-seeds {a.eval_starts} --max-actions 120 --out {d}/eval --video-every 2 --label {arm}"]
                jobs_abl.append(f"p2_abl_{i:02d}_{e}_{arm} 4G -- bash -c {json.dumps(' && '.join(c))}")
    # snapshots: the sequence job for effector i-1 ends by copying shared wm/archive to its snapshot folder (used by the arms at i)
    jobs_seq2 = []
    for i, l in enumerate(jobs_seq):
        if (i + 2) in split["ablation_positions"]:
            e = seq[i]; snap = f"cp -r {shared_wm} {OUT}/seq/{i:02d}_{e}/wm_snapshot && cp {shared_arch} {OUT}/seq/{i:02d}_{e}/archive_snapshot.json"
            l = l[:-1] + f" && {snap}\""
        jobs_seq2.append(l)
    (R / "jobs/p2_sequence.txt").write_text("# Phase 2 continual sequence (strictly sequential: run with --parallel 1)\n" + "\n".join(jobs_seq2) + "\n")
    (R / "jobs/p2_ablations.txt").write_text("# Phase 2 matched-budget arms at ablation positions (start after the corresponding snapshot exists)\n" + "\n".join(jobs_abl) + "\n")
    print(len(jobs_seq2), "sequence jobs,", len(jobs_abl), "ablation jobs")


if __name__ == "__main__":
    main()
