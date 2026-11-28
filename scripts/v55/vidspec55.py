"""Phase 5.5 video specs for scripts/v55/mpcvid55.py (grid mode). Selection rules are fixed here, before any Test55 outcome is read:
  grid <task>    same-trial 2 x 2 grid on Test55 (prefix roots 500-547 present for every listed arm), panels = --arms. Roots: in increasing
                 root order, the first 2 roots where at least one LEARNER arm (non-teacher) succeeded, then the first root where every learner
                 failed (curated qualitative selection; not a success-rate estimate).
  concat <arm>   one arm's Test55 trials, per task the first k successes then the first ceil(k/2) failures in root order (2/3 successes, 1/3
                 failures; curated), single panel, white separators.
  python scripts/v55/vidspec55.py grid --task repose --arms T1 Full54 Bcomb2_all A_DP_DA1 --out results/phase_5_5/videos/spec_grid_repose.json"""
import argparse, json, math
from pathlib import Path

P = Path("results/phase_5_5/eval/test55"); TEACHERS = ("T0", "T0ext", "T1", "T1a")
LAB = {"T1": "T1 teacher", "T0ext": "T0 teacher", "Full54": "Full54 MPC", "Bcomb2_all": "B-combined MPC", "Bfinal": "B-final MPC", "A_DP_SR1": "Diffusion Policy SR", "A_DP_DA1": "Diffusion Policy DA"}


def rec(task, arm, r):
    f = P / task / arm / f"root_{r:03d}.json"
    return (f, json.loads(f.read_text())) if f.exists() else (None, None)


def outcome(x):
    return "success" if x["success"] else ("physical loss" if x["lost"] else "failure")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["grid", "concat"]); ap.add_argument("--task", default=None); ap.add_argument("--arms", nargs="*", default=[]); ap.add_argument("--arm", default=None); ap.add_argument("--k", type=int, default=4); ap.add_argument("--out", required=True); ap.add_argument("--roots", default="500-547"); a = ap.parse_args()
    lo, hi = map(int, a.roots.split("-")); roots = range(lo, hi + 1); slots = []; ticks = []; chosen = []
    if a.mode == "grid":
        common = [r for r in roots if all(rec(a.task, m, r)[0] is not None for m in a.arms)]; learners = [m for m in a.arms if m not in TEACHERS]
        good = [r for r in common if any(rec(a.task, m, r)[1]["success"] for m in learners)][:2]; bad = [r for r in common if not any(rec(a.task, m, r)[1]["success"] for m in learners)][:1]
        for r in good + bad:
            slot = []; n = 0
            for m in a.arms:
                f, x = rec(a.task, m, r); slot.append(dict(rec=str(f), style="slimforce", label=f"{LAB.get(m, m)} · sealed root {r} · {outcome(x)}")); n = max(n, int(x.get("log_ticks", 0)))
            slots.append(slot); ticks.append(min(n, 1601)); chosen.append(r)
        spec = dict(cols=2, cap=1600, slots=slots, slot_ticks=ticks, rule="first 2 roots where a learner succeeded, then the first root where all learners failed (root order); curated")
    else:
        for task in ("reorient", "reposition", "repose"):
            rs = [(r, *rec(task, a.arm, r)) for r in roots]; rs = [x for x in rs if x[1] is not None]; s = [x for x in rs if x[2]["success"]][:a.k]; f_ = [x for x in rs if not x[2]["success"]][:math.ceil(a.k / 2)]
            for r, f, x in s + f_:
                slots.append([dict(rec=str(f), style="slimforce", label=f"{task} · sealed root {r} · {outcome(x)}")]); ticks.append(min(int(x.get("log_ticks", 0)), 1601)); chosen.append((task, r, outcome(x)))
        spec = dict(cols=1, cap=1600, slots=slots, slot_ticks=ticks, rule=f"per task first {a.k} successes then first {math.ceil(a.k / 2)} failures (root order); curated qualitative selection, not a success-rate estimate")
    spec["chosen"] = chosen; Path(a.out).parent.mkdir(parents=True, exist_ok=True); Path(a.out).write_text(json.dumps(spec, indent=1)); print(a.out, len(slots), "slots", chosen)


if __name__ == "__main__":
    main()
