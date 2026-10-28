"""How human-like are the oracle teachers? Wrist and finger kinematics of each teacher demonstration against real DexCanvas
trajectories on box-like objects (the same shards the finger postures come from).

Per trajectory: peak and median wrist speed while the hand moves, the velocity-based log dimensionless jerk of the wrist
path (LDLJ = -log(T^3 / v_peak^2 * integral |d^2v/dt^2|^2 dt), T = moving time; Balasubramanian et al. 2015; closer to 0 =
smoother; dimensionless, so it does not penalise longer movements by itself), finger flexion range (mean over the 15
flexion joints of max - min, rad) and peak finger joint speed (rad/s). The moving time of a teacher joins several
rest-to-rest phases, so its LDLJ also counts the stops between them. "Moving" is an absolute 0.02 m/s threshold, which
trims a slow reach's tails more: a minimum-jerk reach scores about -4.3 at 1 s / 0.2 m and -2.8 at 8 s / 0.2 m.
  python scripts/crt/humanlike.py  ->  docs/crt/results_humanlike.md, results/crt/humanlike.json
  python scripts/crt/humanlike.py --teachers results/crt/teachers_fast --compare <dir of the current teachers>
      --md docs/crt/results_humanlike_fast.md --json results/crt/humanlike_fast.json
                                   (a timing variant, bdex.crt.teacher.TIMINGS, against the current teachers)
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from scipy.signal import savgol_filter

REPO = Path(__file__).resolve().parents[2]
DEX = Path("/home/yif/datasets/dexcanvas")
SHARDS = ["00075", "00150", "00300", "00450", "00625"]
LDLJ_FORM = "T3_vpeak2"           # written to humanlike.json; build_page.sh re-runs this script when it is missing (v1 used T^5)


def metrics(t, wrist, fingers):
    t = np.asarray(t, float); dt = float(np.median(np.diff(t)))
    w = max(5, int(round(0.08 / dt)) | 1)
    if len(t) <= w + 2:
        return None
    v = savgol_filter(wrist, w, 3, deriv=1, delta=dt, axis=0); j = savgol_filter(wrist, w, 3, deriv=3, delta=dt, axis=0)
    sp = np.linalg.norm(v, axis=1); moving = sp > 0.02
    if moving.sum() < 5:
        return None
    T = moving.sum() * dt; vp = sp.max()
    ldlj = -np.log(T ** 3 / vp ** 2 * float((np.linalg.norm(j[moving], axis=1) ** 2).sum() * dt))     # j = d^2v/dt^2 (m/s^3)
    fv = savgol_filter(fingers, w, 3, deriv=1, delta=dt, axis=0)
    return dict(peak_speed=float(vp), median_speed=float(np.median(sp[moving])), ldlj=float(ldlj),
                finger_range=float(np.mean(fingers.max(0) - fingers.min(0))), finger_peak_speed=float(np.abs(fv).max()))


def flex_idx(names):
    return [i for i, n in enumerate(names) if not n.startswith("AR") and any(s in n for s in ("flex", "pip", "dip", "_ip"))]


def dexcanvas(n_per_shard=20):
    names = json.loads((DEX / "assets" / "manifest.json").read_text())["hands"][0]["joint_names"]; fi = flex_idx(names)
    out = []
    for sh in SHARDS:
        f = pq.ParquetFile(DEX / "data" / f"train-{sh}.parquet")
        for rg in np.linspace(0, f.metadata.num_row_groups - 1, n_per_shard).astype(int):
            row = f.read_row_group(int(rg), columns=["timestamps_s", "hands"]).to_pylist()[0]
            h = row["hands"][0]
            if h["side"] != "right":
                continue
            m = metrics(row["timestamps_s"], np.asarray(h["global_position_world_m"], float), np.asarray(h["urdf_dof"], float)[:, fi])
            if m:
                out.append(m)
    return out


def teachers(root=None):
    from bdex.crt.hand import HandKin
    names = HandKin().names; fi = [i for i, n in enumerate(names) if any(s in n for s in ("flex", "pip", "dip", "_ip"))]
    out = {}
    for d in sorted(Path(root or REPO / "results" / "crt" / "teachers").glob("*/demo.npz")):
        tj = json.loads((d.parent / "teacher.json").read_text())
        if not tj["eval"]["success"]:
            continue
        z = np.load(d)
        m = metrics(z["t"], z["palm_p"], z["qf"][:, fi])
        if m:
            out[d.parent.name] = m
    return out


KEYS = [("peak_speed", "peak wrist speed (m/s)", "%.2f"), ("median_speed", "median wrist speed while moving (m/s)", "%.2f"),
        ("ldlj", "LDLJ (wrist)", "%.1f"), ("finger_range", "finger flexion range (rad)", "%.2f"),
        ("finger_peak_speed", "peak finger joint speed (rad/s)", "%.1f")]


def compare(D, root, ref, md_path, json_path):
    """Timing variant (root) against the current teachers (ref): per task nominal success, robust k/8, duration and the
    metrics; values inside the DexCanvas 10th-90th percentile band are marked with *."""
    band = {k: (np.percentile([d[k] for d in D], 10), np.percentile([d[k] for d in D], 90)) for k, _, _ in KEYS}
    rows, data = [], {}
    for d in sorted(Path(root).glob("*/teacher.json")):
        task = d.parent.name; out = {}
        for tag, base in (("current", Path(ref) / task), ("fast", d.parent)):
            if not (base / "teacher.json").exists():
                continue
            tj = json.loads((base / "teacher.json").read_text()); z = np.load(base / "demo.npz")
            from bdex.crt.hand import HandKin
            fi = [i for i, n in enumerate(HandKin().names) if any(s in n for s in ("flex", "pip", "dip", "_ip"))]
            m = metrics(z["t"], z["palm_p"], z["qf"][:, fi]) or {}
            out[tag] = dict(success=bool(tj["eval"]["success"]), robust=int(round(8 * tj["robust_success_8"])), duration=float(tj["duration_s"]),
                            fmax=float(tj.get("fmax_N", np.nan)), drive_fmax=tj.get("drive_fmax_N"), **m)
        data[task] = out
        for tag in ("current", "fast"):
            if tag not in out:
                continue
            o = out[tag]
            cells = [(k[2] % o[k[0]]) + (" *" if band[k[0]][0] <= o[k[0]] <= band[k[0]][1] else "") for k in KEYS]
            rows.append("| %s | %s | %s | %d/8 | %.1f | " % (task if tag == "current" else "", tag, "yes" if o["success"] else "**no**", o["robust"], o["duration"]) + " | ".join(cells) + " |")
    hdr = ["| task | teacher | nominal success | robust (8 noisy starts) | duration (s) | " + " | ".join(k[1] for k in KEYS) + " |",
           "|---|---|---|---|---|" + "---|" * len(KEYS),
           "| DexCanvas, %d human trajectories: 10th–90th percentile | | | | | " % len(D) + " | ".join(
               (k[2] + " – " + k[2]) % band[k[0]] for k in KEYS) + " |"]
    Path(md_path).write_text("\n".join(hdr + rows) + "\n")
    Path(json_path).write_text(json.dumps(dict(ldlj_form=LDLJ_FORM, band={k: list(v) for k, v in band.items()}, teachers=data,
                                               root=str(root), ref=str(ref)), indent=1, default=float))
    print("\n".join(hdr + rows))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--teachers", default=None, help="teacher directory (default results/crt/teachers)")
    ap.add_argument("--compare", default=None, help="with --teachers: the current teachers, for a variant-vs-current table")
    ap.add_argument("--md", default=None); ap.add_argument("--json", default=None)
    a = ap.parse_args()
    if a.compare:
        D = dexcanvas()
        return compare(D, a.teachers, a.compare, a.md or REPO / "docs" / "crt" / "results_humanlike_fast.md",
                       a.json or REPO / "results" / "crt" / "humanlike_fast.json")
    D = dexcanvas(); T = teachers(a.teachers)
    keys = [("peak_speed", "peak wrist speed (m/s)", "%.2f"), ("median_speed", "median wrist speed while moving (m/s)", "%.2f"),
            ("ldlj", "log dimensionless jerk (wrist, velocity-based)", "%.1f"), ("finger_range", "finger flexion range (rad)", "%.2f"),
            ("finger_peak_speed", "peak finger joint speed (rad/s)", "%.1f")]
    md = ["| demonstration | " + " | ".join(k[1] for k in keys) + " |", "|---|" + "---|" * len(keys)]
    md.append("| **DexCanvas, %d human trajectories (box-like objects): median [10th–90th percentile]** | " % len(D) + " | ".join(
        (k[2] + " [" + k[2] + ", " + k[2] + "]") % (np.median([d[k[0]] for d in D]), np.percentile([d[k[0]] for d in D], 10), np.percentile([d[k[0]] for d in D], 90)) for k in keys) + " |")
    for name, m in T.items():
        md.append("| MANO teacher: %s | " % name + " | ".join(k[2] % m[k[0]] for k in keys) + " |")
    sfx = "" if a.teachers is None else "_" + Path(a.teachers).name.replace("teachers_", "")    # never overwrite the v2 files
    Path(a.md or REPO / "docs" / "crt" / f"results_humanlike{sfx}.md").write_text("\n".join(md) + "\n")
    Path(a.json or REPO / "results" / "crt" / f"humanlike{sfx}.json").write_text(json.dumps(dict(ldlj_form=LDLJ_FORM, dexcanvas=D, teachers=T), indent=1))
    print("\n".join(md))


if __name__ == "__main__":
    main()
