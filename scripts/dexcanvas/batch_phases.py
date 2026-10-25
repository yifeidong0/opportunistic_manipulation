"""Batch phase statistics over DexCanvas trajectories (no video): per rotating phase, the rotation angle/axis, lift, which fingers
drive/resist/support, make/break events and sliding fraction. Output results/dexcanvas/phases_batch.csv (+ summary figure via --plot).

  python scripts/dexcanvas/batch_phases.py --shards 75 150 250 400 450 125 775 750 --per-shard 24
  python scripts/dexcanvas/batch_phases.py --plot
"""
import argparse, csv, json
from pathlib import Path

import numpy as np

from bdex.contact_redistribution.dexcanvas_import import dexcanvas_record, infer_phases_general, load_row

ROOT = Path("/home/yif/datasets/dexcanvas")
OUT = Path("results/dexcanvas/phases_batch.csv")
FIELDS = ["traj", "category", "label", "phase", "type", "angle_deg", "axis_z", "lift_cm", "airborne", "duration_s", "n_contacts", "drivers", "resisters",
          "supporters", "pivots", "n_make", "n_release", "slide_frac", "max_f"]


def analyse(shard, row):
    r = load_row(ROOT / "data" / f"train-{shard:05d}.parquet", row)
    rec, ex = dexcanvas_record(r, ROOT)
    phases = infer_phases_general(rec)
    rows = []
    for p in phases:
        o = p.objective
        if o["type"] not in ("yaw", "rotation"):
            continue
        cs = [c for c in rec.contacts if p.t_start <= c["t"] <= p.t_end and c["contact_id"] != "table"]
        on = [c for c in cs if c["active"]]
        f = lambda name: ",".join(sorted({x["contact_id"] for x in p.functions if x["function"] == name}))
        rows.append(dict(traj=rec.name, category=ex["category"], label=ex["label"], phase=p.phase_id, type=o["type"], angle_deg=round(np.degrees(o["angle_rad"]), 1),
                         axis_z=round(abs(o["axis_world"][2]), 2), lift_cm=round(o["lift_m"] * 100, 1), airborne=int(o["airborne_in_teacher"]),
                         duration_s=round(p.t_end - p.t_start, 2), n_contacts=len({c["contact_id"] for c in on}), drivers=f("drive_rotation"),
                         resisters=f("resist_rotation") + ("|" if f("resist_rotation") and f("resist_translation") else "") + f("resist_translation"),
                         supporters=f("support_weight"), pivots=f("maintain_pivot"), n_make=sum(1 for e in o["events"] if e["event"] == "contact"),
                         n_release=sum(1 for e in o["events"] if e["event"] == "release"),
                         slide_frac=round(float(np.mean([c["mode"] == "slide" for c in on])) if on else 0.0, 2),
                         max_f=round(max((np.linalg.norm(c["f_obj"]) for c in on), default=0.0), 1)))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", type=int, nargs="*", default=[]); ap.add_argument("--per-shard", type=int, default=24); ap.add_argument("--plot", action="store_true")
    a = ap.parse_args()
    if a.shards:
        new = not OUT.exists()
        with OUT.open("a") as fh:
            w = csv.DictWriter(fh, fieldnames=FIELDS)
            if new:
                w.writeheader()
            for sh in a.shards:
                for row in range(0, 128, max(1, 128 // a.per_shard))[:a.per_shard]:
                    try:
                        for r in analyse(sh, row):
                            w.writerow(r)
                    except Exception as e:
                        print("skip", sh, row, e, flush=True)
                fh.flush(); print("done shard", sh, flush=True)
    if a.plot:
        import pandas as pd
        import matplotlib; matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        d = pd.read_csv(OUT).drop_duplicates()
        d["n_drivers"] = d["drivers"].fillna("").apply(lambda s: len([x for x in str(s).split(",") if x]))
        d["events"] = d["n_make"] + d["n_release"]
        g = d.groupby("category").agg(phases=("traj", "size"), trajs=("traj", "nunique"), angle=("angle_deg", "median"), airborne=("airborne", "mean"),
                                      contacts=("n_contacts", "median"), drivers=("n_drivers", "median"), events=("events", "median"), slide=("slide_frac", "mean"),
                                      force=("max_f", "median"), yaw_like=("axis_z", lambda x: float((x > 0.8).mean()))).round(2)
        print(g.to_string())
        g.to_csv("results/dexcanvas/phases_batch_summary.csv")
        fig, axs = plt.subplots(1, 4, figsize=(15, 3.6))
        cats = list(g.index)
        for ax, (col, lab) in zip(axs, [("contacts", "fingers in contact per rotating phase (median)"), ("events", "make/break events per phase (median)"),
                                        ("slide", "sliding fraction of contact samples"), ("yaw_like", "fraction of phases rotating about the vertical")]):
            ax.barh(cats, g[col], color="#2a78d6"); ax.set_title(lab, fontsize=9); ax.grid(axis="x", alpha=.3)
        fig.suptitle(f"DexCanvas rotating phases, {len(d)} phases from {d.traj.nunique()} trajectories: what the hand does per object class", fontsize=10)
        fig.tight_layout(); fig.savefig("results/dexcanvas/phases_batch.png", dpi=110)
        # driver finger histogram
        fingers = ["thumb", "index", "middle", "ring", "pinky", "palm"]
        H = {c: [d[d.category == c]["drivers"].fillna("").str.contains(f).mean() for f in fingers] for c in cats}
        fig, ax = plt.subplots(figsize=(8, 3.4))
        M = np.array([H[c] for c in cats]); im = ax.imshow(M, cmap="Blues", aspect="auto", vmin=0, vmax=1)
        ax.set_xticks(range(len(fingers))); ax.set_xticklabels(fingers); ax.set_yticks(range(len(cats))); ax.set_yticklabels(cats)
        for i in range(len(cats)):
            for j in range(len(fingers)):
                ax.text(j, i, f"{M[i, j]:.2f}", ha="center", va="center", fontsize=7, color="k" if M[i, j] < 0.6 else "w")
        ax.set_title("which finger drives the rotation (fraction of rotating phases with a positive torque along the axis)", fontsize=9)
        fig.tight_layout(); fig.savefig("results/dexcanvas/phases_drivers.png", dpi=110)


if __name__ == "__main__":
    main()
