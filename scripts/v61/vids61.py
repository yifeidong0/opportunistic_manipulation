"""Phase 6.1 videos at the layer-300 milestone (EXECUTION_61 §9, user: render at layer 300). Waits for results/phase_6_1/snapshots/L300.json,
lowers collection to --workers-render workers (control.json), renders the panels of the three videos with at most --max-units render units at a
time (datavid61: 9 panels x 30 min; mpcvid61: 9 panels over the listed checks; wmvid61: 4 panels x 10 min with the latest milestone model), stacks
each mosaic, copies the results to interesting_results/61, and restores the worker count. Resumable: panel scripts write segments and skip
finished ones; a finished stack is not redone.
  bash scripts/guard/launch.sh p61_vids 1G --env opman -- python scripts/v61/vids61.py"""
import argparse, json, os, shutil, subprocess, sys, time
from pathlib import Path

R = Path("results/phase_6_1"); V = R / "videos"; CTL = R / "control.json"
ENV = ["env", "P39_CTX=p55", "P39_SCALE=1.0", "OPLAY_OBJ_COLLISION=decomp", "OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json", "PYTHONPATH=src", "OMP_NUM_THREADS=1"]


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def active(u):
    return subprocess.run(["systemctl", "--user", "is-active", "--quiet", f"bdex-{u}.service"]).returncode == 0


def set_workers(n):
    c = json.loads(CTL.read_text()); c["workers"] = n; t = CTL.with_suffix(".tmp"); t.write_text(json.dumps(c, indent=1)); os.replace(t, CTL)


def run_units(jobs, max_units, tries=5):
    """jobs: list of (unit, argv). At most max_units alive. A unit that ends without printing PANEL_DONE in its log since its launch (e.g. killed
    at the memory cap; the panel scripts resume from their finished segments) is relaunched, up to `tries` times."""
    pend = list(jobs); live = {}; n_try = {}
    while pend or live:
        for u in [u for u in live if not active(u)]:
            argv, off = live.pop(u); lf = Path(f"results/logs/{u}.log")
            txt = lf.read_text(errors="ignore") if lf.exists() else ""
            txt = txt[off:] if len(txt) >= off else txt
            if "PANEL_DONE" not in txt:
                if n_try.get(u, 0) < tries:
                    log("relaunch", u, "(ended without PANEL_DONE)"); pend.insert(0, (u, argv))
                else:
                    log("GIVING UP", u, "after", tries, "launches")
        while pend and len(live) < max_units:
            u, argv = pend.pop(0); lf = Path(f"results/logs/{u}.log"); off = lf.stat().st_size if lf.exists() else 0
            if not active(u):
                subprocess.run(["bash", "scripts/guard/launch.sh", u, "6G", "--env", "opman", "--"] + ENV + argv); n_try[u] = n_try.get(u, 0) + 1; time.sleep(2)
            live[u] = (argv, off)
        time.sleep(15)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--workers-render", type=int, default=9); ap.add_argument("--max-units", type=int, default=6)
    ap.add_argument("--checks", default="D61_L300,D61_L200,D61_L100"); ap.add_argument("--model", default="results/phase_6_1/models/D61_L200"); a = ap.parse_args()
    while not (R / "snapshots" / "L300.json").exists():
        time.sleep(30)
    log("L300 snapshot present -> rendering"); w0 = json.loads(CTL.read_text())["workers"]; set_workers(min(w0, a.workers_render)); log("workers", w0, "->", a.workers_render)
    try:
        # fix both selections once, before any panel starts (resumed panels then render exactly the same roots / transitions)
        subprocess.run(ENV + ["python", "-c", "import sys; sys.path.insert(0, 'scripts/v61'); import datavid61 as D, wmvid61 as W; print(len(D.roots_order()[0]), 'roots'); print(len(W.selection()), 'wm rows')"], check=True)
        subprocess.run(ENV + ["python", "-c", f"import sys; sys.path.insert(0, 'scripts/v61'); import mpcvid61 as M; P = M.assign(M.trials('{a.checks}'.split(','))); print(sum(map(len, P)), 'mpc trials')"], check=True)
        if not (V / "data_overview.mp4").exists():
            run_units([(f"p61_dv{p}", ["python", "scripts/v61/datavid61.py", "panel", "--p", str(p), "--minutes", "30"]) for p in range(9)], a.max_units)
            subprocess.run(ENV + ["python", "scripts/v61/datavid61.py", "stack", "--minutes", "30"], check=True); log("data overview done")
        if not (V / "mpc_routes.mp4").exists():
            run_units([(f"p61_mv{p}", ["python", "scripts/v61/mpcvid61.py", "panel", "--p", str(p), "--checks", a.checks]) for p in range(9)], a.max_units)
            subprocess.run(ENV + ["python", "scripts/v61/mpcvid61.py", "stack"], check=True); log("mpc routes done")
        if not (V / "wm_error.mp4").exists():
            run_units([(f"p61_wv{p}", ["python", "scripts/v61/wmvid61.py", "panel", "--p", str(p), "--model", a.model, "--minutes", "10"]) for p in range(4)], min(2, a.max_units))
            subprocess.run(ENV + ["python", "scripts/v61/wmvid61.py", "stack"], check=True); log("wm error done")
    finally:
        set_workers(w0); log("workers restored to", w0)
    dst = Path("interesting_results/61"); dst.mkdir(parents=True, exist_ok=True)
    for f in ["data_overview.mp4", "mpc_routes.mp4", "wm_error.mp4"]:
        if (V / f).exists():
            shutil.copy2(V / f, dst / f)
    log("copied to", dst)


if __name__ == "__main__":
    main()
