"""Phase 2.2 aggregation: measured play / model / evaluation results under results/oplay22 -> artifacts/cross-effector-wm-2-2/data/{metrics,media}.json.
Cells that have not finished are reported as not_run / partial; nothing is estimated."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from opportunistic_play.common import REPO, dump_json, git_commit
from opportunistic_play.reporting.build_site import poster, render_panels, web_video

RES = REPO / "results" / "oplay22"; SITE = REPO / "artifacts" / "cross-effector-wm-2-2"; DATA = SITE / "data"; VID = SITE / "assets" / "videos"
IN_DOMAIN = ["004_sugar_box", "013_apple", "040_large_marker", "030_fork"]
UNSEEN = ["009_gelatin_box", "057_racquetball", "043_phillips_screwdriver", "007_tuna_fish_can", "037_scissors"]
# Phase 2.1 reference cells (measured, same starts / goals / success rule; docs/cross_effector_wm_2_1/RESULTS.md)
BASELINES = dict(a120=dict(hyb_big=(21, 120), skill_big=(23, 120), template=(19, 120), random=(6, 120), oracle=(36, 120)),
                 a200=dict(hyb_big=(19, 60), template=(14, 60), oracle=(31, 60)),
                 ood120=dict(hyb_bigc=(20, 75), skill_bigc=(19, 75), template=(17, 75), oracle=(15, 75)))


def _play_dir(ds: Path) -> dict:
    idx = ds / "index.json"
    if not idx.exists():
        return dict(status="not_run")
    d = json.loads(idx.read_text()); st = d.get("stats", {}); lib = d.get("effect_library") or {}
    hist = st.get("lib_history", [])
    if hist and lib:                                             # seeded passes: report THIS effector's own records, not the pooled library
        h = hist[-1]; own_total = h.get("n_records", 0)
        if own_total and own_total < lib.get("n_records", 0):
            lib = dict(lib, n_records=own_total, n_bins=h.get("n_bins_own"), n_rot45=h.get("n_rot45_own"), n_flips=h.get("n_flips_own"), pooled=True,
                       n_moved=None, n_env=None)
    out = dict(status="done" if d.get("final", True) else "partial", ticks=st.get("ticks", 0), wall_s=st.get("wall_s", 0), flips=st.get("flips", 0), step_flips=st.get("step_flips", 0),
               intents=st.get("intents", {}), effects_by_source=st.get("effects", {}), contact_frac=(st.get("contact_ticks", 0) / max(1, st.get("ticks", 1))),
               lib=lib, lib_history=hist, n_episodes=len(d.get("episodes", [])), resets={})
    for r in st.get("resets", []):
        out["resets"][r] = out["resets"].get(r, 0) + 1
    return out


def _eval_dir(ev: Path) -> dict:
    ej = ev / "eval.json"
    if not ej.exists():
        n_log = 0
        return dict(status="not_run")
    e = json.loads(ej.read_text()); s = e["summary"]; tr = e["trials"]
    fam = {}; src = {}
    for t in tr:
        pass
    ct = ev / "candidate_traces.json"
    if ct.exists():
        try:
            for trace in json.loads(ct.read_text()):
                for d in trace.get("decisions", []):
                    c = d["candidates"][d["k"]] if "k" in d else None
                    if c:
                        src[c.get("source") or c.get("family")] = src.get(c.get("source") or c.get("family"), 0) + 1
        except Exception:
            pass
    return dict(status="done", n=s["overall"]["n"], k30=s["overall"]["k30"], k15=s["overall"]["k15"], by_goal={g: (v["k30"], v["n"]) for g, v in s["by_goal"].items()},
                median_best=s["overall"]["median_best_deg"], median_final=s["overall"]["median_final_deg"], n_aborts=sum(t.get("n_aborts", 0) for t in tr),
                n_decisions=sum(t.get("n_decisions", 0) for t in tr), safety=s["overall"].get("safety_failures", 0), plan_ms=s["overall"].get("mean_plan_ms"),
                t_success=[t["t_success30"] for t in tr if t.get("t_success30") is not None], sources=src, wall_s=e.get("wall_s"), label=e.get("manifest", {}).get("label"))


def aggregate22(do_video=True):
    M = dict(git_commit=git_commit(), baselines=BASELINES, in_domain=IN_DOMAIN, unseen=UNSEEN, play={}, evals={}, models={}, flip_recall={})
    for pas in sorted((RES / "play").glob("*")) if (RES / "play").exists() else []:
        M["play"][pas.name] = {e.name: _play_dir(e / "ds") for e in sorted(pas.glob("*"))}
    for grp in sorted(g for g in RES.glob("eval*") if g.name != "eval_dup"):
        for pol in sorted(grp.glob("*")):
            for ev in sorted(pol.glob("*")):
                if ev.is_dir():
                    M["evals"][f"{grp.name}/{pol.name}/{ev.name}"] = _eval_dir(ev)
    for md in sorted((RES / "wm").glob("*")) if (RES / "wm").exists() else []:
        mj = md / "metrics.json"; ts = md / "train_state.json"
        if mj.exists():
            m = json.loads(mj.read_text()); M["models"][md.name] = dict(status="done", **{k: v for k, v in m.items() if not isinstance(v, (dict, list)) or k in ("heldout",)})
        elif ts.exists():
            M["models"][md.name] = dict(status="partial", **json.loads(ts.read_text()))
        else:
            M["models"][md.name] = dict(status="partial")
        fr = md / "flip_recall_b23.json"
        if fr.exists():
            M["flip_recall"][md.name] = json.loads(fr.read_text())
    DATA.mkdir(parents=True, exist_ok=True); dump_json(M, DATA / "metrics.json")
    # media: PlayPolicy-style panels for evaluation cells (successes first), play clips with flips
    mp = DATA / "media.json"
    media = json.loads(mp.read_text()) if mp.exists() else dict(panel_videos={}, play_videos=[])
    if do_video:
        VID.mkdir(parents=True, exist_ok=True)
        for key, cell in M["evals"].items():
            if cell.get("status") != "done":
                continue
            ev = RES / key
            render_panels(ev, max_per_cell=2); ej = json.loads((ev / "eval.json").read_text()); clips = []
            for t in sorted(ej["trials"], key=lambda t: (not t["success30"], t["trial"]))[:6]:
                pvf = ev / "video" / f"trial{t['trial']:02d}_{t['goal_class']}_panel.mp4"
                if pvf.exists():
                    w = web_video(pvf, VID / f"panel22_{key.replace('/', '_')}_t{t['trial']:02d}.mp4", max_w=960)
                    if w:
                        pj = poster(w, w.with_suffix(".jpg")); clips.append(dict(src=f"assets/videos/{w.name}", poster=f"assets/videos/{pj.name}" if pj else None, trial=t["trial"], goal=t["goal_class"], success=bool(t["success30"]), t_success=t.get("t_success30"), best=t["th_best_deg"]))
                if len(clips) >= 2:
                    break
            if clips:
                media["panel_videos"][key] = clips
        pv = []
        for pas in ("g1",):
            for e in IN_DOMAIN + ["017_orange", "061_foam_brick"]:
                d = RES / "play" / pas / e / "ds"; idx = d / "index.json"
                if not idx.exists():
                    continue
                eps = json.loads(idx.read_text())["episodes"]
                vids = {v.stem: v for v in (d / "video").glob("play_ep*.mp4")} if (d / "video").exists() else {}
                best = sorted([ep for ep in eps if f"play_ep{ep['file'][3:7]}" in vids], key=lambda ep: -ep.get("flips", 0))[:1]
                for ep in best:
                    v = vids[f"play_ep{ep['file'][3:7]}"]; w = web_video(v, VID / f"play22_{pas}_{e}_{v.stem}.mp4")
                    if w:
                        pj = poster(w, w.with_suffix(".jpg")); pv.append(dict(src=f"assets/videos/{w.name}", poster=f"assets/videos/{pj.name}" if pj else None, effector=e, flips=ep.get("flips", 0), caption=f"generic play, {e.replace('_', ' ')}, episode {ep['file'][3:7]}: {ep.get('flips', 0)} resting-face changes (real physics, no task)"))
        if pv:
            media["play_videos"] = pv
        dump_json(media, mp)
    print("aggregated:", {k: len(v) for k, v in M["play"].items()}, "evals", sum(1 for c in M["evals"].values() if c["status"] == "done"), "/", len(M["evals"]), "models", {k: v["status"] for k, v in M["models"].items()})
    return M


if __name__ == "__main__":
    aggregate22(do_video="--no-video" not in sys.argv)
