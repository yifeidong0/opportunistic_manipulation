"""Phase 5.4 oracle-gap waterfall (CLAUDE_INSTRUCTIONS_54 §14, §16.5) on paired development trials: every trial of a learned controller is
classified against the privileged simulator selector on the same (task, root) and pool:
  success                                   learned controller succeeded
  ranking gap — physical loss               simulator selector succeeded; learned controller lost the box
  ranking gap — goal face never reached     simulator selector succeeded; learned controller ended on a wrong support face
  ranking gap — refinement (face reached, rotation / position missed)
  beyond the one-step selector — the simulator selector also failed (candidate coverage / greedy horizon / post-flip refinement limit);
                                            split by whether the full pool's simulator selector succeeded (fixed-pool coverage) or not
  python scripts/v54/waterfall54.py --tags Base54 F_mix_A1"""
import argparse, json
from collections import Counter
from pathlib import Path

PANEL = Path("results/phase_5_4/mpc/dev24c")                                                     # --panel overrides (e.g. the sealed confirmation)


def load(tag):
    out = {}
    for f in PANEL.glob(f"*/{tag}/root_*.json"):
        r = json.loads(f.read_text())
        if r.get("status") == "DONE":
            out[(r["task"], r["root"])] = r
    return out


def classify(r, s, sf):
    if r["success"]:
        return "success"
    if s["success"]:
        if r["lost"]:
            return "ranking gap: physical loss"
        if not r.get("goal_face_reached"):
            return "ranking gap: goal face not reached"
        return "ranking gap: refinement (goal face reached, error above threshold)"
    if sf is not None and sf["success"]:
        return "beyond fixed pool: full-pool simulator selector succeeds"
    return "beyond the one-step simulator selector (both pools fail)"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tags", nargs="+", default=["Base54"]); ap.add_argument("--out", default="results/phase_5_4/eval/waterfall54.json"); ap.add_argument("--panel", default=None); a = ap.parse_args()
    global PANEL
    if a.panel:
        PANEL = Path(a.panel)
    S = load("sim"); SF = load("sim_full"); res = {}
    for tag in a.tags:
        R = load(tag); c = Counter(); per = {}
        for k, r in R.items():
            if k in S:
                lab = classify(r, S[k], SF.get(k)); c[lab] += 1; per.setdefault(k[0], Counter())[lab] += 1
        res[tag] = dict(n=sum(c.values()), all=dict(c), by_task={t: dict(v) for t, v in per.items()})
        print(tag, res[tag]["n"], dict(c.most_common()))
    Path(a.out).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
