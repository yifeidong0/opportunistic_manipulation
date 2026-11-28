"""Phase 3.11 S2a summary of the multimodality probe (results/phase_3_11/analysis/multimode311.json, scripts/v311/multimode311.py).

Each pair = one depth-1 primitive execution of the SMOKE311B searches, re-executed 6x from fresh scenes: repetition 0 at the nominal start,
1-5 from starts perturbed by N(0, 2 mm) in x / y and N(0, 1.5 deg) in yaw. Fresh-scene replay is deterministic (0.0 mm, S1), so any spread
is sensitivity of the outcome to small start-state differences, the relevant notion for a planner with imperfect state estimates.
Per family group: pairs; pairs whose 6 executions disagree on the contact mode (0 settled without a support change, 1 support change,
2 interrupted) and on the destination face; the probability that a perturbed execution reproduces the nominal mode / face; median spread
(max - min) of settled rotation (deg), displacement (cm) and duration (ticks); agreement of the nominal fresh-scene execution with the
original search row (restored-snapshot execution), mode level. Output: analysis/multimode311_summary.json and a Markdown table on stdout.
  python3 scripts/v311/multimode_anal311.py"""
import json, os
from pathlib import Path

import numpy as np

SRC = Path("results/phase_3_11/analysis/multimode311.json"); OUT = Path("results/phase_3_11/analysis/multimode311_summary.json")
INTR = ("lost", "stalled", "aborted", "timeout", "safety", "no_contact", "entry_fail")


def group(p):
    return "to_edge" if p.get("tag") == "to_edge" else p["family"]


def main():
    P = json.loads(SRC.read_text())["pairs"]; G = {}
    for p in P:
        G.setdefault(group(p), []).append(p)
    rows = {}
    for g, L in sorted(G.items()):
        same_mode = []; same_face = []; snap = []
        for p in L:
            ex = p["ex"]; e0 = ex[0]
            same_mode += [e["mode"] == e0["mode"] for e in ex[1:]]; same_face += [e["face"] == e0["face"] for e in ex[1:]]
            se = p.get("search_endpoint")
            if se is not None:
                snap.append((se in INTR) == (e0["endpoint"] in INTR))
        mode_frac = {k: float(np.mean([e["mode"] == k for p in L for e in p["ex"]])) for k in (0, 1, 2)}
        rows[g] = dict(n=len(L), multimodal=sum(p["n_modes"] > 1 for p in L), multi_face=sum(p["n_faces"] > 1 for p in L),
                       p_same_mode=round(float(np.mean(same_mode)), 3) if same_mode else None, p_same_face=round(float(np.mean(same_face)), 3) if same_face else None,
                       med_rot_spread=round(float(np.median([p["rot_spread"] for p in L])), 1), med_disp_spread=round(float(np.median([max(e["disp_cm"] for e in p["ex"]) - min(e["disp_cm"] for e in p["ex"]) for p in L])), 2),
                       med_ticks_spread=int(np.median([p["ticks_spread"] for p in L])), mode_frac={str(k): round(v, 3) for k, v in mode_frac.items()},
                       lost=sum(e["lost"] for p in L for e in p["ex"]), snapshot_vs_fresh_interrupt_agree=f"{sum(snap)} / {len(snap)}")
    allp = [p for L in G.values() for p in L]
    res = dict(n_pairs=len(allp), multimodal=sum(p["n_modes"] > 1 for p in allp), multi_face=sum(p["n_faces"] > 1 for p in allp), by_group=rows)
    tmp = OUT.with_suffix(".tmp"); tmp.write_text(json.dumps(res, indent=1)); os.replace(tmp, OUT)
    print(f"pairs {res['n_pairs']}; contact mode differs across the 6 executions in {res['multimodal']}; destination face differs in {res['multi_face']}")
    print("| family | pairs | mode differs | face differs | P(perturbed = nominal mode) | P(= nominal face) | median spread rot ° / disp cm / ticks | mode mix settled / support change / interrupted | lost | snapshot vs fresh (interrupted?) |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for g, r in rows.items():
        mf = r["mode_frac"]
        print(f"| {g} | {r['n']} | {r['multimodal']} | {r['multi_face']} | {r['p_same_mode']} | {r['p_same_face']} | {r['med_rot_spread']} / {r['med_disp_spread']} / {r['med_ticks_spread']} | {mf['0']:.2f} / {mf['1']:.2f} / {mf['2']:.2f} | {r['lost']} | {r['snapshot_vs_fresh_interrupt_agree']} |")


if __name__ == "__main__":
    main()
