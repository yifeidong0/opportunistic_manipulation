"""Human finger postures for the oracle teachers, taken from DexCanvas frames (not hand-designed angles).

Frames are grouped by which finger links touch the object (DexCanvas contact joint names); per group the medoid frame's
22 finger joint angles (URDF names) is stored, with the source trajectory and frame. Box-like objects only (cube1, cube2,
cuboid2 shards), so the shapes are those people use on flat faces and edges.
  python scripts/crt/posture_library.py  ->  configs/crt/postures.json
"""
import json
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

REPO = Path(__file__).resolve().parents[2]
DEX = Path("/home/yif/datasets/dexcanvas")
SHARDS = ["00075", "00150", "00300", "00450", "00625"]
ROWS_PER_SHARD = 40
FING = ("thumb", "index", "middle", "ring", "pinky")

# posture name -> predicate on the set of fingers (tips = *_dip / thumb_ip) and links in contact
GROUPS = {
    "open": lambda tips, links: len(links) == 0,
    "press": lambda tips, links: {"index", "middle"} <= tips and "thumb" not in tips and "palm" not in links,
    "press3": lambda tips, links: {"index", "middle", "ring"} <= tips and "thumb" not in tips and "palm" not in links,
    "pinch": lambda tips, links: tips == {"thumb", "index"} and len(links) <= 3,
    "tripod": lambda tips, links: {"thumb", "index", "middle"} <= tips and "ring" not in tips and "palm" not in links,
    "span": lambda tips, links: "thumb" in tips and len(tips & {"middle", "ring", "pinky"}) >= 2 and "palm" not in links,
    "palm": lambda tips, links: "palm" in links,
}


def finger_of(joint_name):
    for f in FING:
        if joint_name.startswith(f):
            return f
    return "palm" if joint_name.startswith("palm") else None


def main(shards=SHARDS, prefix="", keep=None):
    names = json.loads((DEX / "assets" / "manifest.json").read_text())["hands"][0]["joint_names"]
    fj = [i for i, n in enumerate(names) if not n.startswith("AR")]
    samples = {g: [] for g in GROUPS}
    for sh in shards:
        f = pq.ParquetFile(DEX / "data" / f"train-{sh}.parquet")
        for rg in np.linspace(0, f.metadata.num_row_groups - 1, ROWS_PER_SHARD).astype(int):
            row = f.read_row_group(int(rg), columns=["trajectory_id", "hands", "contacts"]).to_pylist()[0]
            h = row["hands"][0]
            if h["side"] != "right":
                continue
            Q = np.asarray(h["urdf_dof"], float)
            for k in range(0, len(Q), 5):
                cs = row["contacts"][k]
                links = {cc["joint_name"] for cc in cs if cc["points"]}
                tips = {finger_of(j) for j in links if j.endswith("dip") or j == "thumb_ip"} - {None}
                lk = {finger_of(j) for j in links} - {None}
                for g, pred in GROUPS.items():
                    if pred(tips, lk):
                        samples[g].append((Q[k, fj], row["trajectory_id"], k))
        print(sh, {g: len(v) for g, v in samples.items()}, flush=True)
    out = json.loads((REPO / "configs" / "crt" / "postures.json").read_text()) if prefix else {}
    for g, S in samples.items():
        if not S or (keep and g not in keep):
            continue
        X = np.stack([s[0] for s in S])
        if len(X) > 4000:
            X = X[np.random.default_rng(0).choice(len(X), 4000, replace=False)]
        med = np.median(X, 0); j = int(np.argmin(np.linalg.norm(X - med, axis=1)))      # frame closest to the group median
        out[prefix + g] = dict(q={names[i]: float(v) for i, v in zip(fj, X[j])}, n_frames=len(S), source=[S[j][1], int(S[j][2])] if len(S) <= 4000 else "sampled",
                               shards=list(shards))
    (REPO / "configs" / "crt").mkdir(parents=True, exist_ok=True)
    (REPO / "configs" / "crt" / "postures.json").write_text(json.dumps(out, indent=1))
    print({g: v["n_frames"] for g, v in out.items()})


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "thin":      # thin elongated objects (banana, power-drill shards): postures "thin_<group>"
        main(shards=["00000", "00125"], prefix="thin_", keep=("pinch", "tripod", "span", "press"))
    else:
        main()
