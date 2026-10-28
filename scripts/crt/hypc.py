"""Hypotheses A and C on the 13 cells with a success: every arm (goal, the four v2 teacher arms, the four physics-teacher arms)
at k_seq 4 (all candidates refined) and k_seq 1 (only the top-ranked sequence: the ranking decides). Held-out success
without a force flag, and the per-arm totals over the cells that ran in both arms.
  python scripts/crt/hypc.py  ->  docs/crt/results_hypC.md
"""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUNS = REPO / "results" / "crt" / "runs"
CELLS = [("box_tip", s) for s in ("push_stop", "spatula_table", "hook_table", "rod_stop", "spatula_stop")] + \
        [("box_flip", s) for s in ("push_stop", "push_stops", "spatula_stop", "hook_table", "rod_stop", "spatula_table")] + \
        [("box_turn_air", s) for s in ("push_stop", "spatula_stop")]
ARMS = ["goal", "roles", "subgoals", "traj", "all", "constraints", "wrench", "transitions", "physics"]
NAME = dict(goal="goal only", roles="+ roles", subgoals="+ subgoals", traj="+ trajectory", all="all v2", constraints="+ constraints (C)",
            wrench="+ wrench (C)", transitions="+ transitions (C)", physics="+ physics (C)")


def get(t, s, a, tag):
    f = RUNS / t / s / f"{a}_s0{tag}" / "heldout.json"
    if not f.exists():
        return None
    x = json.loads(f.read_text()); m = x["summary"]
    return dict(n=m.get("n", 0) or 0, k=m.get("n_success") or 0, first=m.get("cem_rollouts_to_first_success"), wall=x.get("wall_clock_s", 0) / 60)


def table(tag, title):
    md = ["**%s** — held-out success without a force flag / 12 (– = not run yet; no plan = 0/12)." % title, "",
          "| task | student | " + " | ".join(NAME[a] for a in ARMS) + " |", "|---|---|" + "---|" * len(ARMS)]
    tot = {a: [0, 0] for a in ARMS}; both = {a: [0, 0, 0] for a in ARMS}       # vs goal on cells where both ran: arm k, goal k, n
    for t, s in CELLS:
        R = {a: get(t, s, a, tag) for a in ARMS}
        md.append("| %s | %s | %s |" % (t, s, " | ".join("–" if R[a] is None else ("%d" % R[a]["k"] if R[a]["n"] else "0 (no plan)") for a in ARMS)))
        for a in ARMS:
            if R[a] is not None:
                tot[a][0] += R[a]["k"]; tot[a][1] += 12
                if R["goal"] is not None:
                    both[a][0] += R[a]["k"]; both[a][1] += R["goal"]["k"]; both[a][2] += 12
    md.append("| **total** | | " + " | ".join("%d/%d" % tuple(tot[a]) if tot[a][1] else "–" for a in ARMS) + " |")
    md.append("| **minus goal only, same cells** | | " + " | ".join("%+d of %d" % (both[a][0] - both[a][1], both[a][2]) if both[a][2] and a != "goal" else "–" for a in ARMS) + " |")
    return md


def main():
    md = table("", "k_seq 4: all candidates refined (the v2 protocol)") + [""] + table("_k1", "k_seq 1: only the top-ranked sequence is refined (the ranking decides)")
    md += ["", "*One run per cell and arm (seed 0); differences of a few starts are within run-to-run variance (the same cell scores 0/12 and 12/12 in different arms).*"]
    (REPO / "docs" / "crt" / "results_hypC.md").write_text("\n".join(md) + "\n"); print("\n".join(md))


if __name__ == "__main__":
    main()
