"""Summary of the second-flip study (scripts/v311/second311.py records, results/phase_3_11/second/*.json): per base case and goal, the
success counts of the frozen repertoire ('base') and the targeted generator, the no-action control, repeatability from perturbed starts,
first-flip reproducibility / stability, and the failure taxonomy (endpoint:reason of failed candidates; landing on another face).
Output results/phase_3_11/analysis/second311.json and a Markdown table on stdout.
  python3 scripts/v311/second_anal311.py"""
import glob, json, os
from collections import Counter
from pathlib import Path


def main():
    R = [json.loads(Path(f).read_text()) for f in sorted(glob.glob("results/phase_3_11/second/*.json"))]
    st = Counter(r["status"] for r in R); out = dict(n_cases=len(R), status=dict(st), goals=[], gens={})
    for g in ("base", "targeted"):
        rows = [x for r in R for G in r.get("goals", []) if not G.get("null_reaches_C") for x in G["gens"].get(g, {}).get("rows", [])]
        goals = [(r["id"], G) for r in R for G in r.get("goals", []) if not G.get("null_reaches_C") and g in G["gens"]]
        n_goal_ok = sum(G["gens"][g]["successes"] > 0 for _, G in goals); rep = [x for _, G in goals for x in G["gens"][g]["repeat"]]
        fails = Counter(f'{x["endpoint"]}:{x["reason"]}' for x in rows if not x["success"])
        wrong_face = sum(1 for x in rows if not x["success"] and x["endpoint"] in ("released_settled", "handoff") and not x["lost"])
        out["gens"][g] = dict(goals=len(goals), goals_with_success=n_goal_ok, executions=len(rows), successes=sum(x["success"] for x in rows), lost=sum(x["lost"] for x in rows),
                              repeat_first_ok=sum(x["first_ok"] for x in rep), repeat_second_ok=sum(x["second_ok"] for x in rep), repeat_n=len(rep), fail_reasons=dict(fails.most_common(12)), settled_on_other_face_or_unchanged=wrong_face)
    for r in R:
        for G in r.get("goals", []):
            out["goals"].append(dict(case=r["id"], asset=r["asset"], tool=r["tool"], face_C=G["face_C"], null=G.get("null_reaches_C"), **{g: f'{v["successes"]}/{v["n"]}' for g, v in G["gens"].items()}))
    out["unstable_cases"] = [dict(case=r["id"], asset=r["asset"], status=r["status"]) for r in R if r["status"] != "done"]
    out["replay_max_dev_mm"] = max([r.get("s1_replay_max_dev_mm", 0.0) for r in R] or [0.0])
    o = Path("results/phase_3_11/analysis/second311.json"); tmp = o.with_suffix(".tmp"); tmp.write_text(json.dumps(out, indent=1)); os.replace(tmp, o)
    print(f"cases {len(R)} {dict(st)}; replay max deviation {out['replay_max_dev_mm']} mm")
    print("| generator | goals tested | goals with >= 1 success | executions | successes | objects lost | repeat: first flip ok | repeat: second flip ok |"); print("|---|---:|---:|---:|---:|---:|---:|---:|")
    for g, v in out["gens"].items():
        print(f"| {g} | {v['goals']} | {v['goals_with_success']} | {v['executions']} | {v['successes']} | {v['lost']} | {v['repeat_first_ok']} / {v['repeat_n']} | {v['repeat_second_ok']} / {v['repeat_n']} |")
    for g, v in out["gens"].items():
        print(g, "failures:", v["fail_reasons"])


if __name__ == "__main__":
    main()
