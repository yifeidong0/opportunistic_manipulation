"""Why does the teacher not help? Evidence for hypothesis A (the search already finds a working sequence from the goal alone)
and B (the teacher's prior moves the student away from sequences that work), from the finished seed-0 runs.
A sequence "works" for a (task, student) cell when some arm's run executed it with held-out success >= 1/2.
  python scripts/crt/hypotheses.py  ->  docs/crt/results_hypotheses.md, results/crt/hypotheses.json
"""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUNS = REPO / "results" / "crt" / "runs"; DOC = REPO / "docs" / "crt"
ARMS = ["goal", "roles", "subgoals", "traj", "all"]
ARM_N = dict(goal="goal only", roles="+ roles", subgoals="+ subgoals", traj="+ trajectory", all="all")


def load(task, student, arm, tag=""):
    d = RUNS / task / student / f"{arm}_s0{tag}"
    if not (d / "heldout.json").exists():
        return None
    s = json.loads((d / "heldout.json").read_text())["summary"]
    sj = json.loads((d / "search.json").read_text()) if (d / "search.json").exists() else {}
    bj = json.loads((d / "best.json").read_text()) if (d / "best.json").exists() else {}
    return dict(n=s.get("n", 0), succ=s.get("n_success", 0), cands=sj.get("candidates", []), n_goal=sj.get("n_reaching_goal"),
                seq=bj.get("sequence"), wall=json.loads((d / "heldout.json").read_text()).get("wall_clock_s"))


def main():
    cells = sorted({(p.parts[-4], p.parts[-3]) for p in RUNS.glob("*/*/goal_s0/heldout.json")})
    rows, out = [], []
    for t, st in cells:
        R = {a: load(t, st, a) for a in ARMS}
        if not all(R.values()) or not any(r["n"] for r in R.values()):
            continue
        works = {r["seq"] for r in R.values() if r["n"] and r["succ"] >= r["n"] / 2}
        def first(r):
            return next((i for i, c in enumerate(r["cands"]) if c in works), None)
        rec = dict(task=t, student=st, n_goal=R["goal"]["n_goal"], works=sorted(works),
                   arms={a: dict(rank=first(R[a]), n_cand=len(R[a]["cands"]), chosen=R[a]["seq"], succ=R[a]["succ"], n=R[a]["n"], top=(R[a]["cands"] or [None])[0]) for a in ARMS})
        out.append(rec)
    # A: how often does goal-only already rank a working sequence first?
    W = [r for r in out if r["works"]]
    a_first = sum(r["arms"]["goal"]["rank"] == 0 for r in W)
    md = ["**Hypothesis A — is the search already easy?** For each (task, student) cell: the number of sequences the search finds that reach the goal, how many survive the contact allocation (kept, ≤ 4), and the rank in each arm's kept list of the first sequence that works (held-out success ≥ 1/2 in some arm's run). Rank 0 = the arm's first choice; – = no working sequence in its list.", "",
          "| task | student | goal sequences found | working sequences | " + " | ".join("rank of first working: " + ARM_N[a] for a in ARMS) + " |",
          "|---|---|---|---|" + "---|" * len(ARMS)]
    for r in out:
        md.append("| %s | %s | %s | %d | %s |" % (r["task"], r["student"], r["n_goal"], len(r["works"]),
                  " | ".join("–" if r["arms"][a]["rank"] is None else str(r["arms"][a]["rank"]) for a in ARMS)))
    md += ["", "*Of %d cells with a working sequence, goal only ranks one first in %d; the teacher arms rank one first in: %s.*" % (
        len(W), a_first, ", ".join("%s %d" % (ARM_N[a], sum(r["arms"][a]["rank"] == 0 for r in W)) for a in ARMS[1:]))]
    # B: where a teacher arm's first choice differs from goal only's, what happens?
    md += ["", "**Hypothesis B — does the teacher's prior move the student away from what works?** Cells where an arm's first candidate differs from goal only's first candidate; held-out success of the two runs (success without a force flag / 12).", "",
           "| task | student | arm | goal only: first candidate → held-out | this arm: first candidate → held-out |", "|---|---|---|---|---|"]
    nb = dict(better=0, worse=0, same=0)
    for r in out:
        g = r["arms"]["goal"]
        for a in ARMS[1:]:
            x = r["arms"][a]
            if x["top"] and g["top"] and x["top"] != g["top"]:
                md.append("| %s | %s | %s | %s → %d/%d | %s → %d/%d |" % (r["task"], r["student"], ARM_N[a], g["top"], g["succ"], g["n"], x["top"], x["succ"], x["n"]))
                nb["better" if x["succ"] > g["succ"] else "worse" if x["succ"] < g["succ"] else "same"] += 1
    md += ["", "*Teacher-reordered first choices: %d better than goal only, %d worse, %d equal.*" % (nb["better"], nb["worse"], nb["same"])]
    (DOC / "results_hypotheses.md").write_text("\n".join(md) + "\n")
    (REPO / "results" / "crt" / "hypotheses.json").write_text(json.dumps(out, indent=1))
    print("\n".join(md))


if __name__ == "__main__":
    main()
