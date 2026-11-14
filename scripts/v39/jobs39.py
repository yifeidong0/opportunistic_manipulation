"""Phase 3.9 evaluation job lines on FULL39 (DEV39 / LOCKED39 or any id file), hash order sha256(id + ':39eval'), chunked; ids whose record
exists are skipped (resume from disk). Every command carries OPLAY_MANIFEST / OPLAY_CATALOG and OPLAY_OBJ_COLLISION: --geom hull (default)
reproduces every Phase 3.9 record (one convex hull per object); --geom decomp (convex decomposition, the fix of 2026-11-14) writes to
<set>_decomp so the two never mix.
  python scripts/v39/jobs39.py --set dev39 --ctrls ours36 ours38b_s --chunk 3 [--ids-file ...] [--seed 0] [--geom hull|decomp] >> jobs/<file>.txt"""
import argparse, hashlib
from pathlib import Path

D = Path("docs/cross_effector_wm_3_9"); ENV = "OPLAY_MANIFEST=docs/cross_effector_wm_3_9/MANIFEST_39_full.json OPLAY_CATALOG=docs/cross_effector_wm_3_9/CATALOG_39.json OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 OPLAY_DEVICE=cpu"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--set", default="dev39", choices=["dev39", "locked39"]); ap.add_argument("--ctrls", nargs="+", required=True); ap.add_argument("--chunk", type=int, default=3); ap.add_argument("--mem", default="5G")
    ap.add_argument("--ids-file", default=None); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--tag", default=None); ap.add_argument("--geom", default="hull", choices=["hull", "decomp"]); x = ap.parse_args()
    f = Path(x.ids_file) if x.ids_file else D / ("DEV39_ids.txt" if x.set == "dev39" else "LOCKED39_ids.txt"); ids = [l.strip() for l in open(f) if l.strip()]; ids.sort(key=lambda i: hashlib.sha256((i + ":39eval").encode()).hexdigest())
    sd = x.set + ("" if x.seed == 0 else f"_s{x.seed}") + ("_decomp" if x.geom == "decomp" else "")
    for c in x.ctrls:
        od = Path(f"results/phase_3_9/eval/{sd}/{c}"); todo = [i for i in ids if not (od / f"{i}.json").exists()]
        for k in range(0, len(todo), x.chunk):
            ch = todo[k:k + x.chunk]; name = f"p39e_{sd}_{c}_{hashlib.sha1(' '.join(ch).encode()).hexdigest()[:8]}"
            print(f"{name} {x.mem} -- env {ENV} OPLAY_OBJ_COLLISION={x.geom} python scripts/v38/eval38.py --ctrl {c} --seed {x.seed} --ids {' '.join(ch)} --out {od}")


if __name__ == "__main__":
    main()
