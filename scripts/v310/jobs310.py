"""Phase 3.10 job lines for scripts/guard/queue.py: eval310 over an id set for controllers, chunked, only trials without a record on disk
(resume = regenerate and relaunch). Sets: smoke, dev (DEV310), devface (DEVFACE310), face (DEV310 face-change trials + DEVFACE310), hold (HOLD310), hold_face (its
face-change trials; records go to eval/hold).
  python scripts/v310/jobs310.py --set face --ctrls anchor310 flat310 oracle310 --seed 0 --chunk 3 >> jobs/q310_dev.txt"""
import argparse, json
from pathlib import Path

D = Path("docs/cross_effector_wm_3_10"); ENV = "env OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OPLAY_DEVICE=cpu OMP_NUM_THREADS=1"


def ids_of(s):
    rd = lambda f: [l.strip() for l in open(D / f) if l.strip()]
    if s == "face":
        T = {t["id"]: t for t in json.loads((D / "MANIFEST_310_full.json").read_text())["trials"]}
        return sorted(i for i in rd("DEV310_ids.txt") if T[i].get("stratum") == "face") + rd("DEVFACE310_ids.txt")
    if s == "dev_nonface":
        T = {t["id"]: t for t in json.loads((D / "MANIFEST_310_full.json").read_text())["trials"]}
        return sorted(i for i in rd("DEV310_ids.txt") if T[i].get("stratum") != "face")
    if s == "hold_face":
        T = {t["id"]: t for t in json.loads((D / "MANIFEST_310_full.json").read_text())["trials"]}
        return [i for i in rd("HOLD310_ids.txt") if T[i].get("stratum") == "face"]
    return rd({"smoke": "SMOKE310_ids.txt", "dev": "DEV310_ids.txt", "devface": "DEVFACE310_ids.txt", "hold": "HOLD310_ids.txt"}[s])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--set", required=True); ap.add_argument("--ctrls", nargs="+", required=True); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--chunk", type=int, default=3); ap.add_argument("--mem", default="4G"); a = ap.parse_args()
    ids = ids_of(a.set); sd = a.set if a.seed == 0 else f"{a.set}_s{a.seed}"; setdir = {"face": "dev", "dev_nonface": "dev", "devface": "dev", "hold_face": "hold"}.get(a.set, a.set); sd = setdir if a.seed == 0 else f"{setdir}_s{a.seed}"
    for k in range(0, len(ids), a.chunk):
        for c in a.ctrls:
            todo = [i for i in ids[k:k + a.chunk] if not (Path(f"results/phase_3_10/eval/{sd}/{c}") / f"{i}.json").exists()]
            if todo:
                print(f"p310e_{sd}_{c}_{k:03d} {a.mem} -- {ENV} python scripts/v310/eval310.py --ctrl {c} --seed {a.seed} --out results/phase_3_10/eval/{sd}/{c} --ids {' '.join(todo)}")


if __name__ == "__main__":
    main()
