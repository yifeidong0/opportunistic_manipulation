"""Build teacher records for both cuboids and exercise the human-video importer on a SYNTHETIC stand-in clip.

For each cuboid: synthetic teacher record (T0) -> contact tracks + overlay video; synthetic overhead clip with a ruler
rendered from the same record; a noisy keyframe annotation JSON written in the T1 schema (as a human annotator would
produce, with +-6 px jitter and 6 keyframes); importer -> record, tracks, overlay, diagnostics; phase inference for
both records; sensitivity of the inferred phases to annotation noise. Everything is labelled synthetic.
Outputs: results/contact_redistribution/teacher/<name>/...
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from bdex.contact_redistribution.phase_inference import infer_phases, summarize
from bdex.contact_redistribution.teacher_import import (export_tracks, human_video_record, render_overlay, synthetic_teacher)
from bdex.envs.cube_contact_transfer import load_config
from bdex.geometry import quat_to_mat

OUT = Path("results/contact_redistribution/teacher")
PPM, ORIGIN, FLIP = 1800.0, (320, 240), -1.0        # stand-in camera: 1800 px/m, origin at the image centre


def standin_frame(rec, i):
    """Overhead stand-in frame: table, ruler (10 cm), cuboid top face with marker, fingertip discs (no hand mesh)."""
    im = Image.new("RGB", (640, 480), (236, 232, 224))
    d = ImageDraw.Draw(im)
    d.rectangle([40, 440, 40 + 0.10 * PPM, 448], fill=(30, 30, 30)); d.text((40, 450), "10 cm ruler (synthetic)", fill=(30, 30, 30))
    L, W, H = rec.object_dims
    x, y, z, *q = rec.pose[i]
    R = quat_to_mat(np.array(q))
    px = lambda v: (ORIGIN[0] + v[0] * PPM, ORIGIN[1] + FLIP * v[1] * PPM)
    poly = [px(R @ np.array([sx * L / 2, sy * W / 2, 0]) + np.array([x, y, 0])) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    d.polygon(poly, fill=(205, 160, 90), outline=(90, 60, 20))
    mk = px(R @ np.array([0.55 * L / 2, 0, 0]) + np.array([x, y, 0]))
    d.rectangle([mk[0] - 5, mk[1] - 5, mk[0] + 5, mk[1] + 5], fill=(20, 20, 20))
    for c in rec.contacts:
        if abs(c["t"] - rec.t[i]) < 1e-6 and c["active"] and c["contact_id"] != "palm":
            pw = R @ np.array(c["p_obj"]) + np.array([x, y, 0])
            p = px(pw)
            d.ellipse([p[0] - 9, p[1] - 9, p[0] + 9, p[1] + 9], fill=(235, 190, 170), outline=(150, 90, 70))
    d.text((8, 8), "SYNTHETIC stand-in overhead clip (no real video available)", fill=(120, 20, 20))
    return np.asarray(im)


def write_clip(rec, path):
    from bdex.contact_redistribution.video import write_mp4
    frames = [standin_frame(rec, i) for i in range(len(rec.t))]
    write_mp4(path, frames, fps=int(round(1 / rec.dt)))
    return frames


def annotation_from(rec, name, noise_px=6.0, n_key=6, seed=0):
    """What a careful human annotator would write for the stand-in clip: keyframes at contact events + extremes."""
    rng = np.random.default_rng(seed)
    L, W, H = rec.object_dims
    ts = np.asarray(rec.t)
    key_t = sorted(set([0.0, 0.3, 0.6, 1.5, 2.4, 2.8, float(ts[-1])]))[:max(n_key, 2)] if n_key <= 7 else list(np.linspace(0, ts[-1], n_key))
    kfs = []
    for t in key_t:
        i = int(np.argmin(np.abs(ts - t)))
        x, y, z, *q = rec.pose[i]
        R = quat_to_mat(np.array(q))
        yaw = np.degrees(np.arctan2(R[1, 0], R[0, 0])) + rng.normal(0, 2.0)
        cpx = [ORIGIN[0] + x * PPM + rng.normal(0, noise_px), ORIGIN[1] + FLIP * y * PPM + rng.normal(0, noise_px)]
        cs = []
        for c in rec.contacts:
            if abs(c["t"] - ts[i]) < 1e-6:
                pw = R @ np.array(c["p_obj"]) + np.array([x, y, 0])
                p = [ORIGIN[0] + pw[0] * PPM + rng.normal(0, noise_px), ORIGIN[1] + FLIP * pw[1] * PPM + rng.normal(0, noise_px)]
                cs.append(dict(id=c["contact_id"], px=[round(v, 1) for v in p], active=bool(c["active"]), occluded=c["contact_id"] == "palm"))
        kfs.append(dict(t=float(ts[i]), cube=dict(center_px=[round(v, 1) for v in cpx], yaw_deg=round(float(yaw), 1)), contacts=cs))
    return dict(video=dict(name=name, path=f"{name}_standin.mp4", fps=int(round(1 / rec.dt)), width=640, height=480),
                calibration=dict(method="ruler", reference_px=[[40, 444], [40 + 0.10 * PPM, 444]], reference_length_m=0.10,
                                 origin_px=list(ORIGIN), image_y_down=True),
                cuboid=dict(dims_m=[round(L + rng.normal(0, 0.003), 4), round(W + rng.normal(0, 0.003), 4), round(H, 3)],
                            dims_sigma_m=[0.004, 0.004, 0.02], dims_method="L, W from top-face edges (synthetic clip); H not observable from the top view"),
                keyframes=kfs, notes=f"SYNTHETIC stand-in annotation of {name}; keyframe jitter {noise_px} px, yaw jitter 2 deg.")


def main():
    cfg = load_config()
    summary = {}
    for vid, cid in (("video_01", "cuboid_01"), ("video_02", "cuboid_02")):
        cub = cfg["cuboids"][cid]
        rec = synthetic_teacher((cub["L"], cub["W"], cub["H"]), cub["mass"], np.deg2rad(cfg["task"]["goal_yaw_deg"]), name=f"synthetic_{cid}")
        d0 = export_tracks(rec, OUT / f"synthetic_{cid}")
        render_overlay(rec, lambda i: None, d0 / "overlay.mp4", PPM, ORIGIN, FLIP, title=f"T0 SYNTHETIC teacher {cid} (LP forces)")
        ph0 = infer_phases(rec)
        (d0 / "phases.json").write_text(json.dumps([p.to_dict() for p in ph0], indent=1))
        (d0 / "phases.txt").write_text(summarize(ph0))
        # stand-in clip + annotation + import
        dv = OUT / f"{vid}_standin"; dv.mkdir(parents=True, exist_ok=True)
        frames = write_clip(rec, dv / f"{vid}_standin.mp4")
        ann = annotation_from(rec, vid)
        (dv / "annotation.json").write_text(json.dumps(ann, indent=1))
        hrec, diag = human_video_record(ann)
        export_tracks(hrec, dv)
        render_overlay(hrec, lambda i: frames[min(i, len(frames) - 1)], dv / "overlay.mp4", PPM, ORIGIN, FLIP,
                       title=f"T1 importer on SYNTHETIC stand-in {vid} ({cid}); hollow = interpolated")
        ph1 = infer_phases(hrec)
        (dv / "phases.json").write_text(json.dumps([p.to_dict() for p in ph1], indent=1))
        (dv / "phases.txt").write_text(summarize(ph1))
        # sensitivity: noisier annotations
        sens = []
        for npx in (0.0, 6.0, 15.0, 30.0):
            a2 = annotation_from(rec, vid, noise_px=npx, seed=1)
            r2, dg2 = human_video_record(a2)
            p2 = infer_phases(r2)
            rot = [p for p in p2 if p.objective["type"] == "yaw"]
            sens.append(dict(noise_px=npx, n_phases=len(p2), n_rotation_phases=len(rot),
                             rotation_dyaw_deg=[round(float(np.degrees(p.objective["delta_rad"])), 1) for p in rot],
                             reproj_mean_m=dg2["reprojection_face_distance_m"]["mean"], dims_m=a2["cuboid"]["dims_m"]))
        diag["sensitivity"] = sens
        diag["true_dims_m"] = rec.object_dims
        diag["phases_T0"] = summarize(ph0)
        diag["phases_T1"] = summarize(ph1)
        (dv / "diagnostics.json").write_text(json.dumps(diag, indent=1))
        summary[vid] = dict(cuboid=cid, dims_true=rec.object_dims, dims_annotated=ann["cuboid"]["dims_m"], reproj=diag["reprojection_face_distance_m"],
                            n_phases_T0=len(ph0), n_phases_T1=len(ph1), sensitivity=sens)
        print(vid, json.dumps(summary[vid], indent=1))
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
