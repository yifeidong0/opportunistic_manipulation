"""Phase 3.11 S1-CL rank check (ITERATION_311.md): where do the targeted tipping candidates rank in the closed-loop route choice?
Reads eval311g records of the tgt arms (planner.trace entries carry 'tags', aligned with 'Jm', since 03:55) and reports per route decision:
number of targeted candidates, rank of the best one under the L2 sequence cost Jm (0 = lowest cost), its cost gap to the chosen candidate,
whether it reached the L1 shortlist ('top'), whether it was chosen, and the acceptance gate (use38). Development data only.
  python3 scripts/v311/tgtrank311.py results/phase_3_11/eval/dev_rank/ours311_tgt results/phase_3_11/eval/dev_rank/ours311_pmode_tgt"""
import glob, json, os, sys

import numpy as np


def arm_rows(d):
    out = []
    for f in sorted(glob.glob(os.path.join(d, "*.json"))):
        r = json.load(open(f))
        for t in (r.get("planner") or {}).get("trace") or []:
            tags = t.get("tags")
            if not tags or "Jm" not in t:
                continue
            Jm = np.asarray(t["Jm"], float); it = [k for k, g in enumerate(tags) if g == "tgt"]; order = np.argsort(Jm); rank = {int(k): j for j, k in enumerate(order)}
            row = dict(id=r["id"], tick=t.get("tick"), n=len(tags), n_tgt=len(it), chosen_tag=t.get("tag"), use38=t.get("use38"), top=t.get("top"))
            if it:
                b = min(it, key=lambda k: Jm[k]); row.update(best_rank=rank[b], best_gap=round(float(Jm[b] - Jm[order[0]]), 3), in_top=bool(set(it) & set(t.get("top") or [])),
                                                         median_rank_frac=round(float(np.median([rank[k] / max(len(tags) - 1, 1) for k in it])), 3))
            out.append(row)
    return out


def summ(rows):
    e = [x for x in rows if x["n_tgt"]]
    return dict(decisions=len(rows), with_tgt=len(e), in_top=sum(x["in_top"] for x in e), chosen=sum(x["chosen_tag"] == "tgt" for x in e),
                chosen_and_used=sum(x["chosen_tag"] == "tgt" and bool(x["use38"]) for x in e),
                best_rank_median=(float(np.median([x["best_rank"] for x in e])) if e else None), best_gap_median=(float(np.median([x["best_gap"] for x in e])) if e else None),
                median_rank_frac=(float(np.median([x["median_rank_frac"] for x in e])) if e else None))


def main():
    res = {}
    for d in sys.argv[1:]:
        rows = arm_rows(d); res[os.path.basename(d.rstrip("/"))] = dict(summary=summ(rows), rows=rows)
        print(os.path.basename(d.rstrip("/")), json.dumps(summ(rows)))
    o = "results/phase_3_11/analysis/tgtrank311.json"; os.makedirs(os.path.dirname(o), exist_ok=True)
    json.dump(res, open(o + ".tmp", "w"), indent=1); os.replace(o + ".tmp", o)


if __name__ == "__main__":
    main()
