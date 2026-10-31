"""Phase 2.6 aggregation -> artifacts/cross-effector-wm-2-6/data/metrics.json: grasp-variant cells (results/oplay26/eval_var/<policy>/<asset>@<variant>)
plus the default-grasp reference cells of Phase 2.5 (results/oplay25/eval_train/<policy>/<asset>) and hull data per variant mount."""
from __future__ import annotations

import json, sys
from pathlib import Path

from opportunistic_play.common import REPO, dump_json, git_commit
from opportunistic_play.reporting.aggregate22 import _eval_dir
from opportunistic_play.reporting.build_site import poster, web_video

RES = REPO / "results" / "oplay26"; SITE = REPO / "artifacts" / "cross-effector-wm-2-6"; DATA = SITE / "data"
VARIANTS = ("deep", "mid", "flip", "side")


def aggregate26(do_video=True):
    from opportunistic_play.envs.effector_library import mount_from_hull
    split = json.loads((REPO / "configs" / "oplay" / "split_2_5.json").read_text())
    M = dict(git_commit=git_commit(), families=split["families"], variants=list(VARIANTS), evals={}, ref={}, mounts={}, tools=[])
    tools = set()
    for pol in sorted((RES / "eval_var").glob("*")) if (RES / "eval_var").exists() else []:
        for ev in sorted(pol.glob("*")):
            if ev.is_dir():
                M["evals"][f"eval_var/{pol.name}/{ev.name}"] = _eval_dir(ev); tools.add(ev.name.split("@")[0])
    jf = REPO / "jobs" / "p26_eval.txt"
    if jf.exists():
        for l in jf.read_text().splitlines():
            if l.startswith("p26_var_"):
                tools.add(l.split()[0][len("p26_var_"):].rsplit("_", 1)[0])
    M["tools"] = sorted(tools)
    for a in M["tools"]:
        ref = REPO / "results" / "oplay25" / "eval_train" / "hyb_w40_a300" / a
        M["ref"][a] = _eval_dir(ref)
        M["mounts"][a] = {}
        for v in (None,) + VARIANTS:
            try:
                e = mount_from_hull(a, variant=v)
                M["mounts"][a][v or "default"] = dict(usable=bool(e.get("usable")), protrusion=e.get("protrusion"), grip_width=e.get("grip_width"), reason=e.get("reason", ""))
            except Exception as ex:
                M["mounts"][a][v or "default"] = dict(usable=False, reason=repr(ex)[:80])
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
    print("aggregated 2.6:", sum(1 for c in M["evals"].values() if c["status"] == "done"), "/", len(M["evals"]), "variant cells;", len(M["tools"]), "tools")
    return M


if __name__ == "__main__":
    aggregate26(do_video="--no-video" not in sys.argv)
