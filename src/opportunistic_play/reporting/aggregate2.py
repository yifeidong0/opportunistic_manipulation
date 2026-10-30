"""Phase 2 aggregation: results/oplay2 -> artifacts/cross-effector-wm/data/metrics.json (+ media.json). Only measured runs; missing = not_run."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from opportunistic_play.common import REPO, dump_json, git_commit
from opportunistic_play.reporting.aggregate import eval_metrics, play_metrics, wm_metrics
from opportunistic_play.reporting.build_site import poster, render_panels, web_video

OUT = REPO / "results" / "oplay2"; SITE = REPO / "artifacts" / "cross-effector-wm"


def per_effector_coverage(ds_dir: Path) -> dict:
    """Coverage attributable to THIS effector's run (the shared archive it started from contains other effectors' bins)."""
    a = json.loads((ds_dir / "archive.json").read_text()) if (ds_dir / "archive.json").exists() else None
    idx = json.loads((ds_dir / "index.json").read_text()) if (ds_dir / "index.json").exists() else None
    if not a or not idx:
        return {}
    eff = idx["manifest"]["effector"]; n_faces = (a.get("object") or {}).get("n_faces", 6)
    pb = a.get("pose_by_eff", {}).get(eff, {}); flat = {k for k in pb if k.endswith("|0")}
    fl = a.get("flips_by_eff", {}).get(eff, {}); cov = a.get("cov_by_eff", {}).get(eff, {})
    return dict(so3_eff=len(flat) / (n_faces * 24), pose_bins_eff=len(pb), flip_transitions_eff=len(fl), flips_eff=sum(fl.values()), contact_bins_eff=len(cov),
                step_events_eff=sum(v for k, v in cov.items() if k.split("|")[1] == "step"))


def aggregate2(do_video=True):
    split = json.loads((REPO / "configs/oplay/effector_split.json").read_text()); lib = json.loads((REPO / "configs/oplay/effector_library.json").read_text())
    M = dict(git_commit=git_commit(), split=split, library={a: {k: e[k] for k in ("usable", "reason", "family", "grip_width", "protrusion", "mass", "hull_volume_cm3") if k in e} for a, e in lib.items()},
             sequence=[], ablations={}, ood={}, status="not_run")
    media = dict(play_videos={}, eval_videos={}, panel_videos={}, renders={}, figures={})
    VID = SITE / "assets" / "videos"; VID.mkdir(parents=True, exist_ok=True)
    for i, e in enumerate(split["sequence"]):
        d = OUT / "seq" / f"{i:02d}_{e}"
        cell = dict(index=i, effector=e, family=lib.get(e, {}).get("family"), play=play_metrics(d / "ds") if (d / "ds" / "index.json").exists() else dict(status="not_run"), own=per_effector_coverage(d / "ds"),
                    eval=eval_metrics(d / "eval_full") if (d / "eval_full" / "eval.json").exists() else dict(status="not_run"))
        wmm = OUT / "shared" / "wm" / "metrics.json"
        cell["wm_after"] = dict(status="not_run")
        M["sequence"].append(cell)
        for v in sorted((d / "ds" / "video").glob("*.mp4"))[-1:] if do_video else []:
            w = web_video(v, VID / f"play_{i:02d}_{e}.mp4")
            if w:
                p = poster(w, w.with_suffix(".jpg")); media["play_videos"][e] = dict(src=f"assets/videos/{w.name}", poster=f"assets/videos/{p.name}" if p else None, caption=f"goal-free knowledge-guided play, {e} (position {i + 1} in the sequence), step scene, real physics")
        for ev in [d / "eval_full"]:
            if (ev / "eval.json").exists() and do_video:
                render_panels(ev); ej = json.loads((ev / "eval.json").read_text()); clips = []
                for t in ej["trials"]:
                    pv = ev / "video" / f"trial{t['trial']:02d}_{t['goal_class']}_panel.mp4"
                    if pv.exists():
                        w = web_video(pv, VID / f"panel_{i:02d}_{e}_t{t['trial']:02d}.mp4")
                        if w:
                            clips.append(dict(src=f"assets/videos/{w.name}", success=t["success30"], goal=t["goal_class"], th0=t["th0_deg"], th_final=t["th_final_deg"], caption=f"{e}: {t['goal_class']}, {t['th0_deg']:.0f} -> {t['th_final_deg']:.0f} deg ({'success' if t['success30'] else 'failure'}), play-proposal MPC over the shared model, real physics"))
                media["panel_videos"][e] = clips
    if (OUT / "shared" / "wm" / "metrics.json").exists():
        M["shared_wm"] = wm_metrics(OUT / "shared" / "wm")
    for d in sorted((OUT / "abl").glob("*/*")) if (OUT / "abl").exists() else []:
        key = f"{d.parent.name}/{d.name}"
        M["ablations"][key] = dict(play=play_metrics(d / "ds") if (d / "ds" / "index.json").exists() else dict(status="not_run"), own=per_effector_coverage(d / "ds"), wm=wm_metrics(d / "wm") if (d / "wm").exists() else dict(status="not_run"),
                                   eval=eval_metrics(d / "eval") if (d / "eval" / "eval.json").exists() else dict(status="not_run"))
    for d in sorted((OUT / "ood").glob("*")) if (OUT / "ood").exists() else []:
        M["ood"][d.name] = dict(play=play_metrics(d / "ds") if (d / "ds" / "index.json").exists() else dict(status="not_run"), eval=eval_metrics(d / "eval") if (d / "eval" / "eval.json").exists() else dict(status="not_run"),
                                 wm_test=json.loads((d / "wm_test.json").read_text()) if (d / "wm_test.json").exists() else dict(status="not_run"))
        if (d / "eval" / "eval.json").exists() and do_video:
            render_panels(d / "eval"); ej = json.loads((d / "eval" / "eval.json").read_text()); clips = []
            for t in ej["trials"]:
                pv = d / "eval" / "video" / f"trial{t['trial']:02d}_{t['goal_class']}_panel.mp4"
                if pv.exists():
                    w = web_video(pv, VID / f"panel_ood_{d.name}_t{t['trial']:02d}.mp4")
                    if w:
                        clips.append(dict(src=f"assets/videos/{w.name}", success=t["success30"], goal=t["goal_class"], th0=t["th0_deg"], th_final=t["th_final_deg"], caption=f"UNSEEN effector {d.name} (zero-shot, never in training): {t['goal_class']}, {t['th0_deg']:.0f} -> {t['th_final_deg']:.0f} deg ({'success' if t['success30'] else 'failure'}), play-proposal MPC over the shared model, real physics"))
            media["panel_videos"][f"unseen {d.name}"] = clips
    for d in sorted((OUT / "idref").glob("*")) if (OUT / "idref").exists() else []:
        M.setdefault("idref", {})[d.name] = json.loads((d / "wm_test.json").read_text()) if (d / "wm_test.json").exists() else dict(status="not_run")
    for f in sorted((OUT / "g0").glob("*.png")):
        (SITE / "assets" / "renders").mkdir(parents=True, exist_ok=True); shutil.copy(f, SITE / "assets" / "renders" / f.name); media["renders"][f.stem] = f"assets/renders/{f.name}"
    M["status"] = "running" if any(c["play"].get("status") != "not_run" for c in M["sequence"]) else "not_run"
    (SITE / "data").mkdir(parents=True, exist_ok=True); dump_json(M, SITE / "data" / "metrics.json"); dump_json(media, SITE / "data" / "media.json")
    print("phase2 metrics:", M["status"], "sequence cells with play:", sum(c["play"].get("status") != "not_run" for c in M["sequence"]))
    return M


if __name__ == "__main__":
    aggregate2()
