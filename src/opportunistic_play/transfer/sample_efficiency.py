"""jaw -> apple (or box) transfer at matched target-effector budgets. Arms per budget n:
  both      : apple play initialised from the jaw contact archive (semantic bins only, no jaw actions) + WM initialised from the jaw WM,
              fine-tuned on n apple ticks with balanced jaw replay
  wm_only   : jaw WM init, apple play from an empty archive
  archive_only: jaw archive init, apple WM from scratch (n apple ticks only)
  scratch   : empty archive, WM from scratch on n apple ticks
n = 0 is the zero-shot diagnostic (jaw WM evaluated on the apple; OOD, not in-distribution).
This module only WRITES the guarded job file; the jobs themselves are the ordinary CLI commands (collect / train-wm / eval-mpc)."""
from __future__ import annotations

from pathlib import Path

from opportunistic_play.common import REPO

ARMS = ("both", "wm_only", "archive_only", "scratch")


def write_jobs(source, target, fixture, budgets, config, tag="tr", seeds=1):
    """One guarded job per (arm, budget, seed) that runs collect -> train -> eval in sequence (the queue has no dependencies)."""
    import shlex
    root = f"results/oplay/{tag}"
    src_ds = f"results/oplay/s2/ds_{source}_{fixture}"; src_wm = f"results/oplay/s2/wm_sep_{source}_{fixture}"
    lines = [f"# transfer {source}->{target} ({fixture}); source data {src_ds}, source WM {src_wm}; budgets {budgets}"]
    for seed in range(seeds):
        for n in budgets:
            for arm in ARMS:
                if n == 0 and arm != "wm_only":
                    continue                              # zero-shot: only the source WM exists
                d = f"{root}/{arm}_n{n}_s{seed}"; ds = f"{d}/ds"; wm = f"{d}/wm"; ev = f"{d}/eval"
                init_arch = f"--init-archive {src_ds}/archive.json" if arm in ("both", "archive_only") else ""
                init_wm = f"--init-wm {src_wm}" if arm in ("both", "wm_only") else ""
                cmds = []
                if n > 0:
                    cmds.append(f"python -m opportunistic_play.cli collect --config {config} --effector {target} --fixture {fixture} --teacher none --seed {seed} --steps {n} "
                                f"--out {ds} {init_arch} {init_wm} --wm-refit-every 1000 --video-every 2 --video-episodes 3")
                    tr_init = f"--init {src_wm} --replay {src_ds}" if arm in ("both", "wm_only") else ""
                    cmds.append(f"python -m opportunistic_play.cli train-wm --config {config} --dataset {ds} --out {wm} --seed {seed} {tr_init} --steps 2000")
                    arch = f"{ds}/archive.json"; ckpt = wm
                else:
                    arch = f"{src_ds}/archive.json"; ckpt = src_wm
                cmds.append(f"python -m opportunistic_play.cli eval-mpc --config {config} --checkpoint {ckpt} --effector {target} --fixture {fixture} "
                            f"--archive {arch} --eval-seeds 5 --max-actions 120 --out {ev} --seed {seed} --label {arm}_n{n} --video-every {2 if n in (0, 2500) else 0}")
                lines.append(f"op_{tag}_{arm}_n{n}_s{seed} 4G -- bash -c {shlex.quote(' && '.join(cmds))}")
    jf = REPO / "jobs" / f"oplay_{tag}.txt"; jf.write_text("\n".join(lines) + "\n")
    print(f"{len(lines) - 1} jobs ->", jf)
    return jf
