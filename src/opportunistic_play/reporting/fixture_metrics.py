"""Gate-0 instrumentation (Phase 2.3): does play actually USE the fixture? Computed from logged play episodes (NPZ), nothing re-simulated.
Per tick we have the cube pose, the contact records (pair index: 0 robot, 1 table, 2 step; world point, normal, impulse) and pose bins.
Contact-graph state per tick: E = effector-object contact, T = object-table, F = object-fixture. Derived observed events (labels, not skills):
  fixture_onset       F becomes true
  fixture_span        consecutive ticks with F
  useful_fixture      an F-span during/after which (within 15 ticks) the object rotates >= 20 deg or changes resting face
  edge_pivot          F true and the object is tilted (tilt class >= 1) and rotating about a horizontal axis (|w_xy| > 0.5 rad/s)
  flip                resting-face change (down face changes while flat), safe if no episode reset on force
Reports per dataset: ticks, ticks near the fixture (object centre within 1.5 object sizes of the fixture box), F ticks, F spans, useful
spans, edge-pivot ticks, flips, safe flips per 1 000 ticks, contact-mode transition counts (E/T/F triples) and their diversity.
  python -m opportunistic_play.reporting.fixture_metrics results/oplay22/play/g1/013_apple/ds [more ds dirs]"""
from __future__ import annotations

import json, sys
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R


def episode_metrics(npz: Path, step_geom: dict | None, size: float = 0.057) -> dict:
    d = np.load(npz, allow_pickle=True); q = d["cube_q"]; p = d["cube_p"]; T1 = len(q); contacts = d["contacts"]; pose_bin = d["pose_bin"]; w = d["cube_w"]
    E = np.zeros(T1, bool); T = np.zeros(T1, bool); F = np.zeros(T1, bool)
    for row in contacts:                                   # [step, pair, x(3), n(3), J, v_other(3)]
        t = int(row[0]); pr = int(row[1]); J = row[8] * 500.0
        if J < 0.3 or t >= T1:
            continue
        (E, T, F)[pr][t] = True
    near = np.zeros(T1, bool)
    if step_geom is not None:
        c = np.asarray(step_geom["center"]); h = np.asarray(step_geom["half"])
        dxy = np.maximum(np.abs(p[:, :2] - c[:2]) - h[:2], 0); near = np.linalg.norm(dxy, axis=1) < 1.5 * size
    Rs = R.from_quat(np.roll(q, -1, axis=1))                # wxyz -> xyzw
    tilt = np.asarray([pb[2] for pb in pose_bin]); down = np.asarray([pb[0] for pb in pose_bin])
    # rotation over a sliding window of 15 ticks
    rot15 = np.zeros(T1)
    for t in range(T1):
        t2 = min(T1 - 1, t + 15); rot15[t] = (Rs[t2] * Rs[t].inv()).magnitude()
    flips = [t for t in range(1, T1) if tilt[t] == 0 and tilt[t - 1] == 0 and down[t] != down[t - 1]]
    # face change may pass through tilted frames: count down-face changes between consecutive flat frames
    flat = np.where(tilt == 0)[0]; flips = [int(flat[i]) for i in range(1, len(flat)) if down[flat[i]] != down[flat[i - 1]]]
    spans = []; t = 0
    while t < T1:
        if F[t]:
            s = t
            while t < T1 and F[t]:
                t += 1
            spans.append((s, t))
        else:
            t += 1
    useful = 0
    for s, e in spans:
        win = slice(s, min(T1, e + 15))
        if rot15[s:min(T1, e)].max(initial=0.0) > np.radians(20) or any(s <= f <= min(T1 - 1, e + 15) for f in flips):
            useful += 1
    wxy = np.linalg.norm(w[:, :2], axis=1); pivot = int(np.sum(F & (tilt >= 1) & (wxy > 0.5)))
    modes = [(int(E[t]), int(T[t]), int(F[t])) for t in range(T1)]
    trans = Counter((modes[t - 1], modes[t]) for t in range(1, T1) if modes[t] != modes[t - 1])
    return dict(ticks=T1 - 1, near_ticks=int(near.sum()), F_ticks=int(F.sum()), E_ticks=int(E.sum()), F_spans=len(spans), useful_spans=useful,
                pivot_ticks=pivot, flips=len(flips), flips_with_F=sum(1 for f in flips if F[max(0, f - 15):f + 1].any()), modes=Counter(modes), trans=trans)


def dataset_metrics(ds: Path) -> dict:
    idx = json.loads((ds / "index.json").read_text()); tot = Counter(); modes = Counter(); trans = Counter(); safe_resets = 0
    for ep in idx["episodes"]:
        sg = ep.get("step_geometry"); m = episode_metrics(ds / ep["file"], sg, idx["manifest"].get("object", {}).get("size_m", 0.057))
        for k in ("ticks", "near_ticks", "F_ticks", "E_ticks", "F_spans", "useful_spans", "pivot_ticks", "flips", "flips_with_F"):
            tot[k] += m[k]
        modes.update(m["modes"]); trans.update(m["trans"])
        if ep.get("reset_reason") in (None, "episode_end"):
            safe_resets += 1
    n = max(1, tot["ticks"]) / 1000.0
    return dict(dataset=str(ds), effector=idx["manifest"].get("effector"), ticks=tot["ticks"], near_frac=tot["near_ticks"] / max(1, tot["ticks"]), F_frac=tot["F_ticks"] / max(1, tot["ticks"]),
                E_frac=tot["E_ticks"] / max(1, tot["ticks"]), F_spans_per_k=tot["F_spans"] / n, useful_spans_per_k=tot["useful_spans"] / n, pivot_ticks_per_k=tot["pivot_ticks"] / n,
                flips_per_k=tot["flips"] / n, flips_with_fixture_per_k=tot["flips_with_F"] / n, n_mode_states=len(modes), n_transitions=len(trans),
                episodes=len(idx["episodes"]), safe_episode_frac=safe_resets / max(1, len(idx["episodes"])),
                mode_counts={"".join("ETF"[i] for i in range(3) if k[i]) or "free": v for k, v in modes.items()})


if __name__ == "__main__":
    rows = [dataset_metrics(Path(a)) for a in sys.argv[1:]]
    for r in rows:
        print(json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k not in ("mode_counts",)}))
