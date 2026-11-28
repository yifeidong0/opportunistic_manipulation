"""Contact face changes split by whether the END faces (±c0: the box standing on its 8.6 x 5.4 cm end) are involved: all / from an end face /
to an end face / lying-to-lying (neither source nor destination on an end face), per 1k charged ticks, mean ± sd over the runs of each arm.
  python3 scripts/v53/lying53.py --runs results/phase_5_3/runs/confirm results/phase_5_2/runs/confirm --budget 40000 --out results/phase_5_3/analysis/confirm/lying.md"""
import argparse, json, collections
from pathlib import Path

import numpy as np


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--runs", nargs="+", required=True); ap.add_argument("--budget", type=int, default=40000); ap.add_argument("--out", required=True); a = ap.parse_args(); per = collections.defaultdict(list)
    for root in a.runs:
        for run in sorted(Path(root).iterdir()):
            d = run / "registry"
            if not (d / "annotation.jsonl").exists():
                continue
            I = json.loads((run / "index.json").read_text()); arm = I.get("arm53") or I.get("arm52") or I["manifest"]["arm"]; charged = min(I.get("ticks", 0), a.budget)
            T = [json.loads(l) for l in (d / "transition.jsonl").read_text().splitlines() if l.strip()]; A = {x["transition_id"]: x for x in (json.loads(l) for l in (d / "annotation.jsonl").read_text().splitlines() if l.strip())}; S = {x["state_id"]: x for x in (json.loads(l) for l in (d / "state.jsonl").read_text().splitlines() if l.strip())}
            c = dict(all=0, from_end=0, to_end=0, lying=0); pairs = set(); lpairs = set()
            for t in T:
                if t["tick_at_end"] > a.budget:
                    continue
                x = A.get(t["transition_id"], {}); src = S[t["source_state_id"]]["phi_raw"]; dst = S[t["destination_state_id"]]["phi_raw"]
                if t.get("face_change") and x.get("stable_after_release") and x.get("contact_established") and dst.get("stable"):
                    fe = str(src.get("support")) in ("+c0", "-c0"); te = str(dst.get("support")) in ("+c0", "-c0"); c["all"] += 1; c["from_end"] += fe; c["to_end"] += te; c["lying"] += (not fe and not te); pairs.add((src.get("support"), dst.get("support")))
                    if not fe and not te:
                        lpairs.add((src.get("support"), dst.get("support")))
            per[arm].append({k: 1000 * v / max(charged, 1) for k, v in c.items()} | dict(pairs=len(pairs), lying_pairs=len(lpairs), n_all=c["all"], n_lying=c["lying"]))
    L = ["| collector | runs | contact face changes / 1k | from an end face / 1k | to an end face / 1k | lying→lying / 1k | lying→lying per run | distinct contact transitions | distinct lying→lying transitions |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for arm, rs in sorted(per.items(), key=lambda kv: -np.mean([r["lying"] for r in kv[1]])):
        f = lambda k, d=2: f"{np.mean([r[k] for r in rs]):.{d}f} ± {np.std([r[k] for r in rs]):.{d}f}"; L.append(f"| {arm} | {len(rs)} | {f('all')} | {f('from_end')} | {f('to_end')} | {f('lying')} | {f('n_lying', 1)} | {f('pairs', 1)} | {f('lying_pairs', 1)} |")
    Path(a.out).write_text("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
