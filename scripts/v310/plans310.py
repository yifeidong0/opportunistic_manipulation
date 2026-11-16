"""Phase 3.10 video plans (curated qualitative evidence, never a rate): the Phase 3.9 planners (scripts/v39/plans39.py) pointed at Phase 3.10
records (results/phase_3_10/eval/<set>/<ctrl>/<id>.json) and names. Consumed by scripts/v36/mosaic36.py --plan, rendered by scripts/v310/video310.py.
  compare <name> <set> <ctrl...>   same trial per row (all controllers on the same start / goal / physics); rows where the LAST controller succeeds and
                                   the first fails first, then the reverse, then the rest (hash order)
  mosaic <name> <ctrl> <set...>    (MOSAIC_S=<seconds> sets the target length, default 420) 3 x 3: panels 1-6 training-split object and tool, 7-9 test-split object or tool; per panel 2/3 successes then 1/3 failures
  overview <name> <ctrl> <set...>  2 x 3: reorientation / reposition / repose; top clean, bottom contact-annotated, same episode
Sets: dev (DEV310 + DEVFACE310), hold, hold_s1, smoke, spare; dev_s1..dev_s3 = video-only anchor310 seeds of the training-split dev trials (jobs/q310_mosx.txt)."""
import json, os, sys
from pathlib import Path

sys.path.insert(0, "scripts/v39"); sys.path.insert(0, "scripts/v36"); sys.path.insert(0, "scripts/v38")
import plans39 as P39

D = Path("docs/cross_effector_wm_3_10"); MAN = {}
for f in ("MANIFEST_310_full.json", "MANIFEST_310_devface.json", "MANIFEST_310_train.json"):
    if (D / f).exists():
        MAN.update({t["id"]: t for t in json.load(open(D / f))["trials"]})
METHOD = {"anchor310": "Anchor — Phase 3.9 controller (MPC + macro-model routes), corrected geometry",
          "flat310": "Flat — anchor without the macro model (tick-model imagination on every route candidate)",
          "ours310_ft": "Adapted — macro model fine-tuned on corrected-geometry candidate sets",
          "ours310": "Ours — macro model fine-tuned with ranking consistency on corrected-geometry candidate sets",
          "mpc310": "MPC only — anchor without the route step (short-horizon MPC with the tick model)",
          "oracle310": "PRIVILEGED — same candidate pool ranked by simulated outcomes (diagnostic, not deployable)"}


def rec_path(st, ctrl, tid):
    return f"results/phase_3_10/eval/{st}/{ctrl}/{tid}.json"


def ids_of(st):
    rd = lambda f: [l.strip() for l in open(D / f) if l.strip()]
    dev = lambda: rd("DEV310_ids.txt") + rd("DEVFACE310_ids.txt")
    return {"dev": dev, "dev_s1": dev, "dev_s2": dev, "dev_s3": dev, "hold": lambda: rd("HOLD310_ids.txt"), "hold_s1": lambda: rd("HOLD310_ids.txt"),
            "smoke": lambda: rd("SMOKE310_ids.txt"), "spare": lambda: rd("SPARE310_ids.txt")}[st]()


P39.rec_path = rec_path; P39.ids_of = ids_of; P39.MAN = MAN; P39.VO = Path("results/phase_3_10/videos"); P39.METHOD.update(METHOD)

if __name__ == "__main__":
    cmd, name = sys.argv[1], sys.argv[2]
    if cmd == "compare":
        P39.compare(name, sys.argv[3], sys.argv[4:])
    elif cmd == "mosaic":
        P39.mosaic(name, sys.argv[3], sys.argv[4:], target_s=float(os.environ.get("MOSAIC_S", "420")))
    elif cmd == "overview":
        P39.overview(name, sys.argv[3], sys.argv[4:])
