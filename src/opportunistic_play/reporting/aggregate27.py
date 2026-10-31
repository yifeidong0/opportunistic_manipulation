"""Phase 2.7 aggregation -> artifacts/cross-effector-wm-2-7/data/metrics.json: object play (results/oplay27/play/<arm>/<object>/<effector>/ds),
evaluation cells nested by object (results/oplay27/eval_*/<policy>/<object>/<effector>), models (results/oplay27/wm/*), object set."""
from __future__ import annotations

import json, sys
from pathlib import Path

from opportunistic_play.common import REPO, dump_json, git_commit
from opportunistic_play.reporting.aggregate22 import _eval_dir
from opportunistic_play.reporting.build_site import poster, web_video

RES = REPO / "results" / "oplay27"; SITE = REPO / "artifacts" / "cross-effector-wm-2-7"; DATA = SITE / "data"


def aggregate27(do_video=True):
    objs = json.loads((REPO / "configs" / "oplay" / "objects_2_7.json").read_text())["objects"]
    M = dict(git_commit=git_commit(), objects=objs, effectors=["013_apple", "004_sugar_box", "040_large_marker", "030_fork"], play={}, evals={}, models={}, split=None)
    sp = REPO / "configs" / "oplay" / "objects_split_2_7.json"
    if sp.exists():
        M["split"] = json.loads(sp.read_text())
    for arm in sorted((RES / "play").glob("*")) if (RES / "play").exists() else []:
        for o in sorted(arm.glob("*")):
            for e in sorted(o.glob("*")):
                idx = e / "ds" / "index.json"
                if idx.exists():
                    d = json.loads(idx.read_text()); st = d.get("stats", {}); lib = d.get("effect_library", {})
                    M["play"].setdefault(arm.name, {}).setdefault(o.name, {})[e.name] = dict(final=d.get("final", False), ticks=st.get("ticks"), flips=st.get("flips"), step_flips=st.get("step_flips"),
                                                                                           n_records=lib.get("n_records"), n_bins=lib.get("n_bins"), n_flips=lib.get("n_flips"), contact_ticks=st.get("contact_ticks"))
    for grp in sorted(g for g in RES.glob("eval*") if g.is_dir()):
        for pol in sorted(grp.glob("*")):
            for o in sorted(pol.glob("*")):
                for e in sorted(o.glob("*")):
                    if e.is_dir():
                        M["evals"][f"{grp.name}/{pol.name}/{o.name}/{e.name}"] = _eval_dir(e)
    for md in sorted((RES / "wm").glob("*")) if (RES / "wm").exists() else []:
        mj = md / "metrics.json"; ts = md / "train_state.json"
        if mj.exists():
            m = json.loads(mj.read_text()); M["models"][md.name] = dict(status="done", **{k: v for k, v in m.items() if not isinstance(v, (dict, list)) or k in ("heldout", "heldout_by_object", "persistence")})
        elif ts.exists():
            M["models"][md.name] = dict(status="partial", **json.loads(ts.read_text()))
    DATA.mkdir(parents=True, exist_ok=True); dump_json(M, DATA / "metrics.json")
    if do_video:
        from opportunistic_play.reporting.gallery import build_gallery, play_clips
        VID = SITE / "assets" / "videos"; VID.mkdir(parents=True, exist_ok=True)
        cells = {k: RES / k for k, c in M["evals"].items() if c.get("status") == "done"}
        extra = dict(showcase={})
        for mp4 in sorted((RES / "showcase").glob("*.mp4")) if (RES / "showcase").exists() else []:
            w = web_video(mp4, VID / mp4.name, max_w=1760)
            if w:
                pj = poster(w, w.with_suffix(".jpg")); extra["showcase"][mp4.stem] = dict(src=f"assets/videos/{w.name}", poster=f"assets/videos/{pj.name}" if pj else None)
        pc = {}
        for ds in sorted((RES / "play_demo").glob("*/ds")) if (RES / "play_demo").exists() else []:
            cl = play_clips(ds, VID, "play_" + ds.parent.name)
            if cl:
                pc[ds.parent.name] = cl
        extra["play_clips"] = pc
        build_gallery(cells, VID, DATA / "media.json", n_success=2, n_fail=1, extra=extra)
    print("aggregated 2.7: play", {a: sum(len(v) for v in d.values()) for a, d in M["play"].items()}, "evals", sum(1 for c in M["evals"].values() if c["status"] == "done"), "/", len(M["evals"]), "models", list(M["models"]))
    return M


if __name__ == "__main__":
    aggregate27(do_video="--no-video" not in sys.argv)
