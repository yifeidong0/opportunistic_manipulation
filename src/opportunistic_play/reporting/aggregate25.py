"""Phase 2.5 aggregation -> artifacts/cross-effector-wm-2-5/data/{metrics,media}.json. Play passes: results/oplay25/play/<arm>/<seed>/<eff>/ds
with fixture-use metrics (reporting/fixture_metrics.py); evaluation cells: results/oplay25/eval*/<policy>/<eff>; frozen Phase 2.2 references."""
from __future__ import annotations

import json, sys
from pathlib import Path

from opportunistic_play.common import REPO, dump_json, git_commit
from opportunistic_play.reporting.aggregate22 import _eval_dir
from opportunistic_play.reporting.build_site import poster, render_panels, web_video
from opportunistic_play.reporting.fixture_metrics import dataset_metrics
from opportunistic_play.reporting.ranking_accuracy import analyse as ranking_analyse

RES = REPO / "results" / "oplay25"; SITE = REPO / "artifacts" / "cross-effector-wm-2-5"; DATA = SITE / "data"; VID = SITE / "assets" / "videos"
_SPLIT = json.loads((REPO / "configs" / "oplay" / "split_2_5.json").read_text())
IN_DOMAIN = _SPLIT["train"]; UNSEEN = _SPLIT["test"]; FAMILIES = _SPLIT["families"]
SHOW = ["005_tomato_soup_can", "031_spoon", "061_foam_brick", "017_orange", "044_flat_screwdriver", "065-a_cups", "008_pudding_box", "056_tennis_ball", "042_adjustable_wrench", "010_potted_meat_can", "015_peach"]
NEW = ["006_mustard_bottle", "011_banana", "014_lemon", "032_knife"]
REF23 = dict(lib_fp_match_a300=dict(k=72, n=120, ood_k=84, ood_n=150, flip=11), hyb_fp_match_a300=dict(k=73, n=120, ood_k=82, ood_n=150, flip=11))
REF22 = dict(lib1234_a300=dict(k=76, n=120, ood_k=43, ood_n=75, flip=12), lib123_a300=dict(k=66, n=120, ood_k=50, ood_n=75, flip=8),
             hyb_g2wide_a300=dict(k=62, n=120, ood_k=42, ood_n=75, flip=6), hyb_g2wide_a600=dict(k=78, n=120, ood_k=54, ood_n=75, flip=10), oracle12_a300=dict(k=83, n=120, flip=11))
BASE22 = dict(g1=["results/oplay22/play/g1/%s/ds", 16000], g4=["results/oplay22/play/g4/%s/ds", 16000], c24_p21=["results/oplay21/play/c24/%s/ds", 4000])


def aggregate24(do_video=True):
    M = dict(git_commit=git_commit(), ref22=REF22, ref23=REF23, models={}, in_domain=IN_DOMAIN, unseen=UNSEEN, families=FAMILIES, split=_SPLIT, effector_lib={a: {k: e.get(k) for k in ("family", "protrusion", "hull_volume_cm3", "grip_width", "mass", "extents")} for a, e in json.loads((REPO / "configs" / "oplay" / "effector_library.json").read_text()).items() if e.get("usable")}, show=SHOW, new=NEW, play={}, play_ref={}, evals={}, taxonomy=None)
    cache = DATA / "fixture_metrics_cache.json"; fm = json.loads(cache.read_text()) if cache.exists() else {}
    def metrics_for(ds: Path):
        k = str(ds); idx = ds / "index.json"
        if not idx.exists():
            return None
        stamp = idx.stat().st_mtime
        if k not in fm or fm[k].get("_stamp") != stamp:
            try:
                r = dataset_metrics(ds); r["_stamp"] = stamp; d = json.loads(idx.read_text()); r["final"] = d.get("final", True)
                r["lib_history"] = [dict(tick=h["tick"], own=h.get("n_records"), bins=h.get("n_bins_own"), rot45=h.get("n_rot45_own"), flips=h.get("n_flips_own")) for h in d.get("stats", {}).get("lib_history", [])]
                r["start_kinds"] = d.get("stats", {}).get("start_kinds"); fm[k] = r
            except Exception as ex:
                fm[k] = dict(error=repr(ex)[:200], _stamp=stamp)
        return fm[k]
    if (RES / "play").exists():
        for arm in sorted((RES / "play").glob("*")):
            for seed in sorted(arm.glob("*")):
                for eff in sorted(seed.glob("*")):
                    r = metrics_for(eff / "ds")
                    if r:
                        M["play"].setdefault(arm.name, {}).setdefault(seed.name, {})[eff.name] = r
    for name, (pat, ticks) in BASE22.items():
        for e in []:
            r = metrics_for(REPO / (pat % e))
            if r:
                M["play_ref"].setdefault(name, {})[e] = r
    dump_json(fm, cache)
    for grp in sorted(g for g in RES.glob("eval*") if g.is_dir()):
        for pol in sorted(grp.glob("*")):
            for ev in sorted(pol.glob("*")):
                if ev.is_dir():
                    M["evals"][f"{grp.name}/{pol.name}/{ev.name}"] = _eval_dir(ev)
    # world-model selection quality (eval_rank cells: model-only planner, every decision oracle-scored on the same candidates)
    M["ranking"] = {}
    for pol in sorted((RES / "eval_rank").glob("*")) if (RES / "eval_rank").exists() else []:
        cells = [c for c in sorted(pol.glob("*")) if (c / "candidate_traces.json").exists()]
        if cells:
            r = ranking_analyse(cells)
            r["in_domain"] = ranking_analyse([c for c in cells if c.name in IN_DOMAIN]).get("all"); r["held_out"] = ranking_analyse([c for c in cells if c.name in UNSEEN]).get("all")
            M["ranking"][pol.name] = dict(cells=[c.name for c in cells], n_cells_total=len(list(pol.glob("*"))), metrics=r)
    fr = RES / "wm_flip_recall"
    M["flip_recall"] = {f.stem: json.loads(f.read_text()) for f in sorted(fr.glob("*.json"))} if fr.exists() else {}
    ref = REPO / "results" / "oplay24" / "wm" / "w768" / "metrics.json"
    if ref.exists():
        m = json.loads(ref.read_text()); M["models"]["w768 (2.4 reference, 15 effectors)"] = dict(status="done", **{k: v for k, v in m.items() if not isinstance(v, (dict, list)) or k in ("heldout", "persistence")})
    for md in sorted((RES / "wm").glob("*")) if (RES / "wm").exists() else []:
        mj = md / "metrics.json"; ts = md / "train_state.json"
        if mj.exists():
            m = json.loads(mj.read_text()); M["models"][md.name] = dict(status="done", **{k: v for k, v in m.items() if not isinstance(v, (dict, list)) or k in ("heldout", "persistence")})
        elif ts.exists():
            M["models"][md.name] = dict(status="partial", **json.loads(ts.read_text()))
    tx = RES / "flip_taxonomy_gate0.txt"
    if tx.exists():
        M["taxonomy"] = tx.read_text()
    DATA.mkdir(parents=True, exist_ok=True); dump_json(M, DATA / "metrics.json")
    mp = DATA / "media.json"; media = json.loads(mp.read_text()) if mp.exists() else dict(panel_videos={})
    if do_video:
        VID.mkdir(parents=True, exist_ok=True)
        media["showcase"] = {}
        for mp4 in sorted((RES / "showcase").glob("*.mp4")) if (RES / "showcase").exists() else []:
            w = web_video(mp4, VID / mp4.name, max_w=1760)
            if w:
                pj = poster(w, w.with_suffix(".jpg")); media["showcase"][mp4.stem] = dict(src=f"assets/videos/{w.name}", poster=f"assets/videos/{pj.name}" if pj else None)
        for key, cell in M["evals"].items():
            if cell.get("status") != "done":
                continue
            ev = RES / key; render_panels(ev, max_per_cell=2); ej = json.loads((ev / "eval.json").read_text()); clips = []
            for t in sorted(ej["trials"], key=lambda t: (not t["success30"], t["trial"]))[:6]:
                pvf = ev / "video" / f"trial{t['trial']:02d}_{t['goal_class']}_panel.mp4"
                if pvf.exists():
                    w = web_video(pvf, VID / f"panel24_{key.replace('/', '_')}_t{t['trial']:02d}.mp4", max_w=960)
                    if w:
                        pj = poster(w, w.with_suffix(".jpg")); clips.append(dict(src=f"assets/videos/{w.name}", poster=f"assets/videos/{pj.name}" if pj else None, trial=t["trial"], goal=t["goal_class"], success=bool(t["success30"]), t_success=t.get("t_success30"), best=t["th_best_deg"]))
                if len(clips) >= 2:
                    break
            if clips:
                media["panel_videos"][key] = clips
        dump_json(media, mp)
    print("aggregated play arms", {a: sum(len(s) for s in v.values()) for a, v in M["play"].items()}, "evals", sum(1 for c in M["evals"].values() if c["status"] == "done"), "/", len(M["evals"]))
    return M


if __name__ == "__main__":
    aggregate24(do_video="--no-video" not in sys.argv)
