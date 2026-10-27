"""Render result videos for every finished run that has none yet (one subprocess per run), then compose per-teacher grids
(teacher clip + every student strategy of part A) once the runs exist.
  python scripts/gct/render_pending.py [--arms VM] [--grids-only]
"""
import argparse
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUNS = REPO / "results/gct/runs"; MEDIA = REPO / "results/gct/media"
ORDER = ["jaw_table", "push_table", "push_wall", "push_corner", "push_stop", "jaw_wall", "spatula_table", "spatula_wall", "hook_table", "hook_wall", "rod_corner"]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--names", nargs="*", default=["VM_s0_fc"]); ap.add_argument("--grids-only", action="store_true")
    ap.add_argument("--teachers", nargs="*", default=None); ap.add_argument("--grid-name", default="VM_s0_fc")
    ap.add_argument("--best-per-student", action="store_true", help="per (teacher, student) only the better executor of VM_s0 / VM_s0_fc")
    ap.add_argument("--older-than", type=float, default=None, help="re-render clips whose file is older than this epoch time")
    a = ap.parse_args()
    if a.best_per_student:
        import json
        rows = json.loads((REPO / "results/gct/summary.json").read_text())
        pick = {}
        for r in rows:
            if r["arm"] == "VM" and r["seed"] == 0 and r["name"] in ("VM_s0", "VM_s0_fc", "VM_s0_rc", "VM_s0_fl") and (not a.teachers or r["teacher"] in a.teachers):
                k = (r["teacher"], r["student"])
                if k not in pick or (r["succ"], r["V"]) > (pick[k]["succ"], pick[k]["V"]):
                    pick[k] = r
        for (t, st), r in sorted(pick.items()):
            out = MEDIA / f"{t}__{st}__{r['name']}.mp4"
            if not out.exists() or (a.older_than and out.stat().st_mtime < a.older_than):
                print("render", r["run"], flush=True)
                subprocess.run([sys.executable, str(REPO / "scripts/gct/render_result.py"), str(REPO / r["run"]), "--out", str(out)], check=False)
    elif not a.grids_only:
        for h in sorted(RUNS.glob("*/*/*/heldout.json")):
            run = h.parent
            if run.name not in a.names or (a.teachers and run.parts[-3] not in a.teachers):
                continue
            out = MEDIA / f"{run.parts[-3]}__{run.parts[-2]}__{run.name}.mp4"
            if out.exists():
                continue
            print("render", run, flush=True)
            subprocess.run([sys.executable, str(REPO / "scripts/gct/render_result.py"), str(run), "--out", str(out)], check=False)
    import json
    rows = json.loads((REPO / "results/gct/summary.json").read_text()) if (REPO / "results/gct/summary.json").exists() else []
    for t in ("cube_tumble", "ball_spin", "cyl_lift", "bowl_tilt"):
        cells = [f"{MEDIA}/teacher_{t}.mp4:TEACHER ({t})"]
        for st in ORDER:                 # per student the better executor (held-out successes, then V score) among the rendered runs
            R = [r for r in rows if r["teacher"] == t and r["student"] == st and r["arm"] == "VM" and r["seed"] == 0
                 and (MEDIA / f"{t}__{st}__{r['name']}_student.mp4").exists()]
            if not R:
                continue
            r = max(R, key=lambda r: (r["succ"], r["V"]))
            cells.append(f"{MEDIA}/{t}__{st}__{r['name']}_student.mp4:{r['label']} ({dict(fc='force', rc='recovery', fl='force, long budget').get(r['tag'], 'depth')}), held-out {r['succ']}/{r['n']}")
        if len(cells) >= 5:
            out = MEDIA / f"grid_{t}.mp4"
            subprocess.run([sys.executable, str(REPO / "scripts/gct/grid.py"), "grid", "--out", str(out), "--cols", "4",
                            "--title", f"{t}: teacher (top left) and every student strategy (orange outline = teacher's object pose at the aligned instant)"] + cells[:12], check=False)


if __name__ == "__main__":
    main()
