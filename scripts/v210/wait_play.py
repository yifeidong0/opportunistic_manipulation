"""Block until every play210 dataset under the given roots has reached its budget (index.json ticks >= args.budget), reading files on disk only.
  python scripts/v210/wait_play.py results/oplay210/play/A1 results/oplay210/play/B1 --n 10"""
import glob, json, sys, time
roots = [r for r in sys.argv[1:] if not r.startswith("--")]; n = int(sys.argv[sys.argv.index("--n") + 1]) if "--n" in sys.argv else 10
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
