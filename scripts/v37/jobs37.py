"""Phase 3.7 job lists for the guard queue: eval37 chunks that skip finished records (resumable from disk).
  python scripts/v37/jobs37.py --set smoke --ctrl hmlp37 --ids-file jobs/p37_prefix48_ids.txt --chunk 3 --out jobs/p37_smoke_hmlp37_p48.txt
  python scripts/v37/jobs37.py prefix48   -> jobs/p37_prefix48_ids.txt (stratified, hash order, frozen) and jobs/p37_smoke288_ids.txt"""
import argparse, hashlib, json, sys
from pathlib import Path


def prefix48():
    M = json.load(open("docs/cross_effector_wm_3_6/MANIFEST_36_smoke.json"))["trials"]; h = lambda t: hashlib.sha256((t["id"] + ":37p").encode()).hexdigest()
    quota = {("reorientation", "face"): 16, ("repose", "face"): 16, ("reorientation", "yaw"): 8, ("reposition", None): 8}; out = []
    for k, n in quota.items():
        for fx in (True, False):
            pool = sorted([t for t in M if (t["family"], t.get("stratum")) == k and bool(t.get("boxes")) == fx], key=h); out += [t["id"] for t in pool[:n // 2]]
    Path("jobs/p37_prefix48_ids.txt").write_text("\n".join(out) + "\n"); Path("jobs/p37_smoke288_ids.txt").write_text("\n".join(t["id"] for t in sorted(M, key=h)) + "\n"); print(len(out), "prefix ids;", len(M), "smoke ids")


def main():
    if sys.argv[1:2] == ["prefix48"]:
        return prefix48()
    ap = argparse.ArgumentParser(); ap.add_argument("--set", default="smoke"); ap.add_argument("--ctrl", required=True); ap.add_argument("--ids-file", required=True); ap.add_argument("--chunk", type=int, default=3); ap.add_argument("--mem", default="4G"); ap.add_argument("--out", required=True); a = ap.parse_args()
    ids = [l.strip() for l in open(a.ids_file) if l.strip()]; done = {p.stem for p in Path(f"results/phase_3_7/eval/{a.set}/{a.ctrl}").glob("*.json")}; todo = [i for i in ids if i not in done]; lines = []
    for b in range(0, len(todo), a.chunk):
        ch = todo[b:b + a.chunk]; tag = hashlib.sha256(" ".join(ch).encode()).hexdigest()[:10]
        lines.append(f"p37_{a.set[:3]}_{a.ctrl}_{tag} {a.mem} -- env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 OPLAY_DEVICE=cpu python scripts/v37/eval37.py --set {a.set} --ctrl {a.ctrl} --ids {' '.join(ch)} --seed 0")
    Path(a.out).write_text("\n".join(lines) + ("\n" if lines else "")); print(a.out, len(lines), "jobs,", len(todo), "trials (", len(ids) - len(todo), "done )")


if __name__ == "__main__":
    main()
