"""PHASE_2_10B_FAILURES.md from the failure taxonomy files (scripts/v210b/failures210b.py) and the diagnoses recorded in DECISIONS_210B.md."""
import json, time
from pathlib import Path
R = Path("results/oplay210b"); J = lambda p: json.loads(Path(p).read_text()) if Path(p).exists() else None
L = ["# Phase 2.10b failures", "", f"Updated {time.strftime('%Y-%m-%d %H:%M')} CET. Classes (first match, `scripts/v210b/failures210b.py`): object lost (left the table area) | safety stop (tool out of workspace) | no contact | support lost on a goal that keeps the face | support-face change not achieved | close, not held (within 1.5 tolerances, never 3 settled ticks) | partial progress (best error <= half the initial) | no progress.", ""]
for ctrl, name in (("c10b_m0", "frozen 2.10b controller"), ("ours210", "Phase 2.10 controller (baseline)"), ("r1_m3h", "post-hoc variant M3 + hold (seen test set; all 580 records incl. 43 outside the declared 540-trial subset)")):
    F = J(R / f"failures_{ctrl}_official_t600.json")
    if F:
        L += [f"## Official matrix, {name}: {F['n_fail']} failed valid trials", "", "| class | all | reorientation | reposition | repose | with a fixture |", "|---|---|---|---|---|---|"]
        for k, v in sorted(F["all"].items(), key=lambda x: -x[1]):
            L.append(f"| {k} | {v} | {F['by_family']['reorientation'].get(k, 0)} | {F['by_family']['reposition'].get(k, 0)} | {F['by_family']['repose'].get(k, 0)} | {F['fixture'].get(k, 0)} |")
        L.append("")
L += ["## Mechanisms and owner hypotheses", "",
      "1. **Support-face changes are the bottleneck** (the largest class by far). On development trials every controller solves 13-20 % of face-change goals against about 80 % of turns about the vertical and about 90 % of moves. Of the frozen controller's official face-change failures, most never leave the start face and most of those never change support at all; the rest end on a third face. Frame inspection (cracker box flat -> on its long side, tennis-ball tool, no fixture): the tool presses on the top face (hundreds of newtons, repeated reflex back-offs) and pushes the box sideways; nothing lifts an edge. Failed face trials have a median of 33 reflex events against 2 for solved ones. Hypothesis: the push / rotation-following-arc primitive family cannot lift an edge of a low, wide object without a fixture to pivot on; this needs a new primitive (edge lift, wedge, pivot against the fixture with the object, not the tool) and goals screened for dynamic reachability by an independent pilot, not by geometry alone.",
      "2. **Objects lost off the table area and tool out of workspace.** Long episodes drift the object toward the table edge. A workspace guard (tool waypoints 3 cm inside the box, edge penalty on predicted ends) did not help on development (-3.5 points): the drift is not caused by single out-of-range proposals.",
      "3. **Close but not held.** Holding still once inside 0.8 tolerance never lost a paired development trial and won a few (+1.9 points).",
      "4. **Ranking vs coverage.** In the offline coverage suite a tipping proposal that already reduces the rotation error by >= 45 deg is in the labelled pool in 17 of 56 face decisions, yet the planner rarely picks it; making the ensemble less pessimistic for face goals made things worse (-6.4 points). The world model's tip predictions are the weak link (Phase 2.10: 66 % of tip onsets detected).",
      "5. **Fixtures obstruct more than they help** (development paired: hindered 7, helped 2), as in Phase 2.10.", ""]
out = Path("docs/cross_effector_wm_2_11/PHASE_2_10B_FAILURES.md"); out.write_text("\n".join(L)); print(out)
