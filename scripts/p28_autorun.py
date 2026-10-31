"""Phase 2.8 resumable driver. Runs a list of stages one after another, each a guarded job file; a finished job is skipped on restart because scripts/guard/queue.py keeps a .done list next to the job file.
After every stage the report is re-aggregated, so an interrupted night still leaves a current page data file. Stops at the deadline with whatever finished; unfinished cells stay "not run" on the page.
  python scripts/p28_autorun.py --stages docs/cross_object_2_8/AUTORUN.json --deadline-hours 12
Stage entry: {"name": "...", "job": "jobs/x.txt", "parallel": 4, "prefix": "p28_fi_x", "min_free_gb": 7} or {"name": "...", "cmd": "shell command"}."""
import argparse, json, os, subprocess, sys, time
from pathlib import Path
ap = argparse.ArgumentParser(); ap.add_argument("--stages", required=True); ap.add_argument("--deadline-hours", type=float, default=12.0); ap.add_argument("--started", type=float, default=None, help="unix time of the phase start; default now")
a = ap.parse_args(); t0 = a.started or time.time(); end = t0 + 3600 * a.deadline_hours; S = json.loads(Path(a.stages).read_text()); env = dict(os.environ, PYTHONPATH="src"); log = Path("results/logs/p28_autorun_state.json"); done = json.loads(log.read_text()) if log.exists() else {}
for st in S:
    if done.get(st["name"]):
        print("skip", st["name"], flush=True); continue
    if time.time() > end:
        print("deadline reached before", st["name"], flush=True); break
    print("stage", st["name"], time.strftime("%H:%M"), flush=True)
    cmd = st.get("cmd") or f"timeout {int(end - time.time())} python scripts/guard/queue.py {st['job']} --parallel {st.get('parallel', 4)} --global-prefix {st['prefix']} --min-free-gb {st.get('min_free_gb', 7)}"
    r = subprocess.run(cmd, shell=True, env=env); done[st["name"]] = r.returncode == 0; log.write_text(json.dumps(done, indent=1))
    subprocess.run([sys.executable, "-m", "opportunistic_play.reporting.aggregate28"], env=env)
print("autorun finished", {k: v for k, v in done.items()}, flush=True)
