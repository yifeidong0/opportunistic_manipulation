"""Block until every play210 dataset under the given roots has reached its budget (index.json ticks >= args.budget), reading files on disk only.
  python scripts/v210/wait_play.py results/oplay210/play/A1 results/oplay210/play/B1 --n 10"""
import glob, json, sys, time
import argparse
ap = argparse.ArgumentParser(); ap.add_argument("roots", nargs="+"); ap.add_argument("--n", type=int, default=10); a = ap.parse_args(); roots = a.roots; n = a.n
while True:
    ok = 0; tot = 0
    for r in roots:
        for f in glob.glob(f"{r}/*/*/ds/index.json"):
            try:
                I = json.load(open(f)); tot += 1; ok += int(I["ticks"] >= I["manifest"]["args"]["budget"])
            except Exception:
                pass
    if ok >= n * len(roots):
        print("all budgets reached", ok, flush=True); break
    print(time.strftime("%H:%M:%S"), ok, "of", n * len(roots), "datasets at budget", flush=True); time.sleep(60)
