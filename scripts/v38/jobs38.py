"""Phase 3.8 evaluation job files: SMOKE38_DEV (360) or LOCKED38 (673) ids in a frozen hash order (sha256(id + ':38eval')), chunked, one guard job
per chunk per controller; ids whose record already exists are skipped (resume from disk, never from the queue).
  python scripts/v38/jobs38.py --set dev --ctrls ours36 flat38 ours38 --chunk 3 --out jobs/p38_dev_<ctrl>.txt [--prefix 72]"""
import argparse, hashlib, json
from pathlib import Path

D = Path("docs/cross_effector_wm_3_8")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--set", default="dev", choices=["dev", "locked"]); ap.add_argument("--ctrls", nargs="+", required=True); ap.add_argument("--chunk", type=int, default=3); ap.add_argument("--mem", default="4G"); ap.add_argument("--prefix", type=int, default=0); ap.add_argument("--out", default=None); x = ap.parse_args()
    ids = [l.strip() for l in open(D / ("SMOKE38_DEV_ids.txt" if x.set == "dev" else "LOCKED38_ids.txt")) if l.strip()]; ids.sort(key=lambda i: hashlib.sha256((i + ":38eval").encode()).hexdigest())
    if x.prefix:
        M = json.loads((D / "MANIFEST_38_full.json").read_text()); T = {t["id"]: t for t in M["trials"]}; by = {}
        for i in ids:                                                                 # stratified prefix: round-robin over family/stratum in hash order
            by.setdefault(f"{T[i]['family']}/{T[i].get('stratum')}", []).append(i)
        pref = []
        while len(pref) < x.prefix and any(by.values()):
            for k in sorted(by):
                if by[k] and len(pref) < x.prefix:
                    pref.append(by[k].pop(0))
        ids = pref; (D / f"PREFIX{x.prefix}_{x.set}_ids.txt").write_text("\n".join(ids) + "\n")
    for c in x.ctrls:
        out = Path(x.out.replace("<ctrl>", c)) if x.out else Path(f"jobs/p38_{x.set}_{c}.txt"); od = Path(f"results/phase_3_8/eval/{x.set}/{c}"); todo = [i for i in ids if not (od / f"{i}.json").exists()]; lines = []
        for k in range(0, len(todo), x.chunk):
            ch = todo[k:k + x.chunk]; name = f"p38e_{x.set[:3]}_{c}_{hashlib.sha1(' '.join(ch).encode()).hexdigest()[:8]}"
            lines.append(f"{name} {x.mem} -- env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 OPLAY_DEVICE=cpu python scripts/v38/eval38.py --ctrl {c} --ids {' '.join(ch)} --out {od}")
        out.write_text("\n".join(lines) + ("\n" if lines else "")); print(c, len(todo), "ids ->", len(lines), "jobs", out)


if __name__ == "__main__":
    main()
