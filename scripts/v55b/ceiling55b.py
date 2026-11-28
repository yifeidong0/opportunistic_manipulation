"""Phase 5.5b physical ceiling of landing-face prediction (from scripts/v55b/predict55b.py re-executions). For each recorded candidate, the 17
runs (exact replay + 16 runs with the block nudged by <= 1 mm / 0.5 deg yaw) give an empirical landing-face distribution. A predictor that cannot
resolve state differences below that scale is right at most max_f frac(f) of the time (face ceiling) and max(frac(flip), frac(no flip)) for the
flip / no-flip decision. Also the entropy of the landing face and the empirical flip probability.
  python3 scripts/v55b/ceiling55b.py"""
import glob, json, os
from pathlib import Path

import numpy as np

FACES = ["+c0", "-c0", "+c1", "-c1", "+c2", "-c2"]


def face_of(Rm):
    d = -np.asarray(Rm)[2, :]; i = int(np.argmax(np.abs(d))); return ("+" if d[i] > 0 else "-") + f"c{i}"


def main():
    rows = [json.loads(Path(p).read_text()) for p in sorted(glob.glob("results/phase_5_5b/analysis/predictability/cand_*.json"))]; out = []
    for r in rows:
        f = Path(r["file"]); z = np.load(f.with_name(f.stem + "_dec.npz")); f0 = face_of(z[f"d{r['d']}/st_cR"][0]); fs = r["faces"]
        cnt = {k: fs.count(k) for k in set(fs)}; p = np.array(list(cnt.values()), float) / len(fs); pflip = float(np.mean([x != f0 for x in fs]))
        out.append(dict(cat=r["cat"], family=r["family"], n=len(fs), start_face=f0, face_ceiling=float(p.max()), flip_ceiling=max(pflip, 1 - pflip), p_flip=pflip, entropy_bits=float(-(p * np.log2(p)).sum()), n_faces=len(cnt), record_is_mode=bool(cnt.get(r["record_face"], 0) == max(cnt.values()))))
    S = dict(n=len(out), rows=out, by_cat={})
    for c in ("face", "other", "refine"):
        o = [x for x in out if x["cat"] == c]
        if o:
            S["by_cat"][c] = dict(n=len(o), face_ceiling_mean=float(np.mean([x["face_ceiling"] for x in o])), flip_ceiling_mean=float(np.mean([x["flip_ceiling"] for x in o])), p_flip_mean=float(np.mean([x["p_flip"] for x in o])), entropy_bits_mean=float(np.mean([x["entropy_bits"] for x in o])), frac_multi_face=float(np.mean([x["n_faces"] > 1 for x in o])), frac_record_is_mode=float(np.mean([x["record_is_mode"] for x in o])), frac_p_flip_lt_half=float(np.mean([x["p_flip"] < 0.5 for x in o])))
    fam = sorted({x["family"] for x in out if x["cat"] == "face"}); S["face_by_family"] = {k: dict(n=sum(1 for x in out if x["cat"] == "face" and x["family"] == k), face_ceiling_mean=float(np.mean([x["face_ceiling"] for x in out if x["cat"] == "face" and x["family"] == k]))) for k in fam}
    p = Path("results/phase_5_5b/analysis/ceiling.json"); Path(str(p) + ".tmp").write_text(json.dumps(S, indent=1)); os.replace(str(p) + ".tmp", p)
    print(json.dumps({k: v for k, v in S.items() if k != "rows"}, indent=1))


if __name__ == "__main__":
    main()
