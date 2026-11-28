"""Phase 5.5b collection status: candidates per category (face change / refinement / other, the grid55b definitions computed from the raw
records) per source directory -> results/phase_5_5b/analysis/collect_status.json.   python3 scripts/v55b/count55b.py"""
import glob, json, os, time
from pathlib import Path

import numpy as np

SRC = dict(old=["results/phase_5_5/data/t0", "results/phase_5_5/data/t1", "results/phase_5_5/data/bagg", "results/phase_5_5/data/dagger1/labels"], T1flip=["results/phase_5_5b/data/flip"], edge=["results/phase_5_5b/data/edge"], refine=["results/phase_5_5b/data/refine"],
           edge_val=["results/phase_5_5b/data/edge_val"], refine_val=["results/phase_5_5b/data/refine_val"])
TRAIN = (1000, 1999)


def face_of(Rm):
    v = -np.asarray(Rm)[2, :]; k = int(np.argmax(np.abs(v))); return f"{'+' if v[k] >= 0 else '-'}c{k}"


def count(dirs, train):
    c = dict(trials=0, groups=0, cands=0, face=0, refine=0, other=0, lost=0); fam_face = {}; face_by_start_face = {}
    for d in dirs:
        for f in glob.glob(f"{d}/*/*/root_*.json"):
            if not Path(f).stem.split("_")[-1].isdigit():
                continue
            r = json.loads(Path(f).read_text())
            if r.get("status") != "DONE" or not r.get("record") or (train and not (TRAIN[0] <= int(r["root"]) <= TRAIN[1])):
                continue
            z = np.load(Path(f).parent / r["record"]); decs = {int(x["decision"]): x for x in r["decisions"]}; c["trials"] += 1
            for dd in sorted({int(k.split("/")[0][1:]) for k in z.files}):
                if f"d{dd}/valid" not in z.files or dd not in decs:
                    continue
                ok = z[f"d{dd}/ok"].astype(bool)
                if ok.sum() < 3:
                    continue
                c["groups"] += 1; f0 = face_of(z[f"d{dd}/st_cR"][0]); valid = z[f"d{dd}/valid"]
                for j in np.where(ok)[0]:
                    lo = bool(z[f"d{dd}/lost"][j]); fm = decs[dd]["cands"][int(valid[j])]["family"]; fc = (not lo) and face_of(z[f"d{dd}/end_R"][j]) != f0; c["cands"] += 1; c["lost"] += lo
                    cat = "face" if fc else ("refine" if (fm in ("slide", "poke", "yawarc") and not lo) else "other"); c[cat] += 1
                    if fc:
                        fam_face[fm] = fam_face.get(fm, 0) + 1
                    if cat == "refine":
                        face_by_start_face[f0] = face_by_start_face.get(f0, 0) + 1
    c["face_by_family"] = fam_face; c["refine_by_support_face"] = face_by_start_face; return c


def main():
    out = dict(time=time.strftime("%Y-%m-%d %H:%M"), sources={k: count(v, not k.endswith("_val")) for k, v in SRC.items()})
    tr = [v for k, v in out["sources"].items() if not k.endswith("_val")]; out["train_pool"] = {k: sum(v[k] for v in tr) for k in ("cands", "face", "refine", "other", "lost")}
    p = Path("results/phase_5_5b/analysis/collect_status.json"); Path(str(p) + ".tmp").write_text(json.dumps(out, indent=1)); os.replace(str(p) + ".tmp", p)
    for k, v in out["sources"].items():
        print(k, {kk: v[kk] for kk in ("trials", "groups", "cands", "face", "refine", "other")}, "face by family", v["face_by_family"])
    print("TRAIN POOL", out["train_pool"])


if __name__ == "__main__":
    main()
