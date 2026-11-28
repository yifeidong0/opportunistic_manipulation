"""Phase 5.7 item 4 table: privileged planner (simulator ranking, Ours 5.6 settings) on other tool-object systems, roots 200-207 x 3 tasks per
combination (scripts/v57/geofullq57.sh) -> results/phase_5_7/analysis/geo57.{json,md}. Per combination x task: success / n, physical losses,
face-change-goal subset (goal needs a support-face change: odd reorient and odd repose roots), median wall time per trial, termination causes,
invalid trials (NO_ROOT / NO_GOAL / NO_GOAL_RULE). References: f_B2_phillips = the block with the Phillips screwdriver under identical settings
(matched); Phase 5.6 privileged O_Lall on the same roots (block + Phillips, same seeds, but 48 decisions, tick caps x2, stop 8 deg / 1.5 cm).
  PYTHONPATH=src python scripts/v57/geotab57.py"""
import json, os, time
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path("results/phase_5_7/eval/geo"); OUT = Path("results/phase_5_7/analysis"); ROOTS = list(range(200, 208)); TASKS = ("reorient", "reposition", "repose")
COMBOS = [("a_B2_flat", "Wood block + flat screwdriver (g0)"), ("b_B2_knife", "Wood block + knife (g0)"), ("c_FB_phillips", "Foam brick + Phillips screwdriver (g0)"),
          ("d_OD_marker", "Ink-cartridge box (Office Depot HP 74XL/75) + large marker (g0)"), ("e_CP_wrench", "Cosmetics box (Perricone Cold Plasma) + adjustable wrench (g0)"),
          ("f_B2_phillips", "Wood block + Phillips screwdriver (g0), matched block reference")]
REF56 = ("results/phase_5_6/eval/dev/{task}/O_Lall", "Phase 5.6 privileged O_Lall, block + Phillips, same roots and seeds; 48 decisions, tick caps x2, stop 8 deg / 1.5 cm")


def stats(files, n_expected):
    R = [json.loads(Path(f).read_text()) for f in files]; done = [r for r in R if r.get("status") == "DONE"]; face = [r for r in done if (r.get("goal") or {}).get("needs_face")]
    walls = [float(r["wall"]) for r in R if r.get("wall") is not None]
    return dict(n_expected=n_expected, n_records=len(R), n_valid=len(done), invalid=dict(Counter(r["status"] for r in R if r.get("status") != "DONE")), success=sum(bool(r.get("success")) for r in done),
                lost=sum(bool(r.get("lost")) for r in done), face_goal_n=len(face), face_goal_success=sum(bool(r.get("success")) for r in face), face_reached=sum(bool(r.get("goal_face_reached")) for r in face),
                median_wall_s=(round(float(np.median(walls)), 1) if walls else None), mean_wall_s=(round(float(np.mean(walls)), 1) if walls else None), mean_decisions=(round(float(np.mean([r.get("n_decisions", 0) for r in done])), 1) if done else None),
                termination=dict(Counter(r.get("termination", r.get("status")) for r in R)), pivot_shift_m=((R[0].get("system57") or {}).get("pivot_shift_m") if R else None),
                failures=[dict(root=r["root"], goal=(r.get("goal") or {}).get("kind"), needs_face=(r.get("goal") or {}).get("needs_face"), termination=r.get("termination"), final=r.get("final")) for r in done if not r.get("success")])


def main():
    body = dict(kind="geo57", created=time.strftime("%Y-%m-%d %H:%M"), roots=ROOTS, settings="--arm sim --pool full --max-decisions 24 --kin-check --refine-multi --sel-cost hinge --pool-mult 2 --stop-rot 12 --stop-pos 2.4 (scripts/v57/mpc57s.py, tag O_geo)",
                success_rule="rotation <= 15 deg (reposition: <= 45 deg) and position <= 3 cm when scored, after 30 hold ticks, no physical loss", combos={}, reference56={})
    for c, label in COMBOS:
        rows = {t: stats([ROOT / c / t / "O_geo" / f"root_{r:03d}.json" for r in ROOTS if (ROOT / c / t / "O_geo" / f"root_{r:03d}.json").exists()], len(ROOTS)) for t in TASKS}
        tot = {k: sum(rows[t][k] for t in TASKS) for k in ("n_expected", "n_records", "n_valid", "success", "lost", "face_goal_n", "face_goal_success", "face_reached")}
        body["combos"][c] = dict(label=label, tasks=rows, total=tot)
    for t in TASKS:
        d = Path(REF56[0].format(task=t)); body["reference56"][t] = stats([d / f"root_{r:03d}.json" for r in ROOTS if (d / f"root_{r:03d}.json").exists()], len(ROOTS))
    OUT.mkdir(parents=True, exist_ok=True); tj = OUT / "geo57.json.tmp"; tj.write_text(json.dumps(body, indent=1, default=str)); os.replace(tj, OUT / "geo57.json")
    n_all = sum(v["total"]["n_records"] for v in body["combos"].values()); n_exp = sum(v["total"]["n_expected"] for v in body["combos"].values())
    L = [f"# Phase 5.7 other geometries: privileged planner (simulator ranking)", "", f"Updated {body['created']}. {'COMPLETE' if n_all == n_exp else f'PARTIAL: {n_all} / {n_exp} trials recorded'}. Roots 200-207 per task; settings: {body['settings']}.",
         "Success = measured final state after 30 hold ticks: rotation error <= 15 deg (reposition: <= 45 deg) and COM position error <= 3 cm when scored, no physical loss. Face-change goals: odd reorient roots (90 deg tilt) and odd repose roots (tilt + yaw + position).",
         "Privileged diagnostic: every candidate is simulated from the saved decision state; not a deployable controller.", "",
         "| Combination | Task | Success / n | Lost | Face-change goals: success / n (face reached) | Median wall per trial (s) | Mean decisions | Terminations |", "|---|---|---|---|---|---|---|---|"]
    for c, v in body["combos"].items():
        for t in TASKS:
            s = v["tasks"][t]; inv = f" (+{sum(s['invalid'].values())} invalid)" if s["invalid"] else ""
            part = "" if s["n_records"] == s["n_expected"] else f" [{s['n_records']}/{s['n_expected']} recorded]"; term = ", ".join(f"{k} {n}" for k, n in sorted(s["termination"].items()))
            L.append(f"| {v['label']} | {t} | {s['success']} / {s['n_valid']}{inv}{part} | {s['lost']} | {s['face_goal_success']} / {s['face_goal_n']} ({s['face_reached']}) | {s['median_wall_s']} | {s['mean_decisions']} | {term} |")
        tt = v["total"]; L.append(f"| **{v['label']}** | **all** | **{tt['success']} / {tt['n_valid']}** | {tt['lost']} | {tt['face_goal_success']} / {tt['face_goal_n']} ({tt['face_reached']}) | | | |")
    L += ["", f"Reference: {REF56[1]} (not identical settings).", "", "| Task | Success / n | Lost | Face-change goals | Median wall (s) |", "|---|---|---|---|---|"]
    for t in TASKS:
        s = body["reference56"][t]; L.append(f"| {t} | {s['success']} / {s['n_valid']} | {s['lost']} | {s['face_goal_success']} / {s['face_goal_n']} | {s['median_wall_s']} |")
    L += ["", "Pivot shift (planar reference of face-change goals) per combination: " + ", ".join(f"{c} {v['tasks']['reorient']['pivot_shift_m']}" for c, v in body["combos"].items()) + " m (0.12 m x longest hull extent / wood block's)."]
    tm = OUT / "geo57.md.tmp"; tm.write_text("\n".join(L) + "\n"); os.replace(tm, OUT / "geo57.md"); print("\n".join(L))


if __name__ == "__main__":
    main()
