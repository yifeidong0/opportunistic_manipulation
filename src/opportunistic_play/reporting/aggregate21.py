"""Phase 2.1 aggregation: results/oplay21 (+ Phase 2 baselines) -> artifacts/cross-effector-wm-2-1/data/{metrics,media}.json.
Only measured runs; anything missing is reported as not_run. Media: web clips + PlayPolicy-style panels of skill-MPC trials."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from opportunistic_play.common import REPO, dump_json, git_commit
from opportunistic_play.reporting.aggregate import eval_metrics, play_metrics, wm_metrics
from opportunistic_play.reporting.aggregate2 import per_effector_coverage
from opportunistic_play.reporting.build_site import poster, render_panels, web_video

OUT = REPO / "results" / "oplay21"; P2 = REPO / "results" / "oplay2"; SITE = REPO / "artifacts" / "cross-effector-wm-2-1"
EVAL_EFFS = ["004_sugar_box", "013_apple", "040_large_marker", "030_fork"]
POLICIES = ["skill_random", "skill_template", "skill_oracle", "skill_p2wm", "skill_mid", "skill_big", "skill_bigc", "hyb_p2wm", "hyb_mid", "hyb_big", "hyb_bigc", "pa_mean", "pa_nopess_noU", "pa_hyb_w05", "pa_hyb_w2", "pa_hyb_mean"]


def _load(p: Path):
    return json.loads(p.read_text()) if p.exists() else None


def play_brief(ds: Path) -> dict:
    idx = _load(ds / "index.json")
    if idx is None:
        return dict(status="not_run")
    st = idx["stats"]; il = idx.get("intent_log", [])
    fam_int = {}
    for f, k, t, fl in il:
        d = fam_int.setdefault(f, dict(started=0, completed=0, flips=0)); d["started"] += 1; d["completed"] += int(k == "completed"); d["flips"] += int(fl)
    return dict(status="done" if idx.get("final", True) else "partial", ticks=st["ticks"], wall_s=round(st.get("wall_s", 0)), flips=st.get("flips", 0), step_flips=st.get("step_flips"),
                flips_by_family=st.get("flips_by_family", {}), intents_by_family=fam_int, contact_frac=round(st["contact_ticks"] / max(1, st["ticks"]), 3),
                episodes=len(idx["episodes"]), own=per_effector_coverage(ds), archive={k: v for k, v in (idx.get("archive_summary") or {}).items() if not isinstance(v, (list, dict))})


def eval_brief(ev: Path) -> dict:
    m = eval_metrics(ev)
    if m["status"] != "done":
        return m
    tr = m["trials"]; m["n_aborts"] = sum(t.get("n_aborts", 0) for t in tr); m["n_decisions"] = sum(t.get("n_decisions", 0) for t in tr)
    m["trials"] = [{k: v for k, v in t.items() if k not in ("q_hist", "p_hist", "tcp_hist", "th_hist", "th_pred", "disagreement", "q_goal")} for t in tr]   # histories stay in results/
    m["families"] = {}
    ct = _load(ev / "candidate_traces.json") or []
    for t in ct:
        for d in t.get("decisions", []):
            f = d["chosen"]["family"]; m["families"][f] = m["families"].get(f, 0) + 1
    return m


def aggregate21(do_video=True):
    split = json.loads((REPO / "configs/oplay/effector_split.json").read_text()); seq = split["sequence"]; lib = json.loads((REPO / "configs/oplay/effector_library.json").read_text())
    M = dict(git_commit=git_commit(), split=split, status="running", library={a: {k: e.get(k) for k in ("family", "grip_width", "protrusion", "mass")} for a, e in lib.items()})
    # ---- data volume
    data = dict(phase2={}, a={}, b22={}, b23={})
    for e in seq:
        i = seq.index(e)
        data["phase2"][e] = play_brief(P2 / "seq" / f"{i:02d}_{e}" / "ds")
        for tag in ("a", "b22", "b23"):
            data[tag][e] = play_brief(OUT / "play" / tag / e / "ds")
    M["data"] = data
    M["transitions"] = {tag: int(sum(v.get("ticks", 0) for v in d.values())) for tag, d in data.items()}
    # ---- models
    M["models"] = dict(p2=wm_metrics(P2 / "shared" / "wm"), big=wm_metrics(OUT / "wm" / "big"), mid=wm_metrics(OUT / "wm" / "mid"), bigc=wm_metrics(OUT / "wm" / "bigc"))
    for k in ("big", "mid", "bigc"):
        ts = _load(OUT / "wm" / k / "train_state.json")
        if ts and not ts.get("finished"):
            M["models"][k] = dict(status="partial", it=ts.get("it"), steps=ts.get("steps"))
    # ---- event-level diagnostics
    M["flip_recall"] = dict(p2_val=_load(OUT / "diag" / "flip_recall_p2wm.json"), p2_passA=_load(OUT / "diag" / "flip_recall_p2wm_passA.json"),
                            test={k: _load(OUT / "test" / f"flip_recall_{k}.json") for k in ("p2", "big", "mid", "bigc")},
                            wm_test_sugar={k: _load(OUT / "test" / f"wm_test_{k}_sugar.json") for k in ("p2", "big", "mid", "bigc")})
    ood = {}
    for o in split["ood_familiar"] + split["ood_novel"]:
        ood[o] = {k: dict(wm_test=_load(OUT / "test" / f"ood_{k}_{o}.json"), flip_recall=_load(OUT / "test" / f"ood_fr_{k}_{o}.json")) for k in ("p2", "big", "mid", "bigc")}
        ood[o]["p2_phase2"] = _load(P2 / "ood" / o / "wm_test.json")
    M["ood"] = ood
    # ---- primitive tests
    M["primitive_tests"] = {p.stem: _load(p) for p in sorted((OUT / "diag").glob("prim_*.json"))}
    # ---- evaluations (2.1 policies) + Phase 2 baselines
    ev = {pol: {e: eval_brief(OUT / "eval" / pol / e) for e in EVAL_EFFS} for pol in POLICIES}
    base = {}
    for e in EVAL_EFFS:
        i = seq.index(e); cands = [P2 / "seq" / f"{i:02d}_{e}" / "eval_full", P2 / "idref" / e / "eval"]
        base[e] = next((eval_brief(c) for c in cands if (c / "eval.json").exists()), dict(status="not_run"))
    ev["phase2_play_mpc"] = base
    M["evals"] = ev
    M["evals_v0"] = {pol: {e: eval_brief(OUT / "eval_v0" / pol / e) for e in EVAL_EFFS} for pol in ("skill_random", "skill_template", "skill_p2wm", "skill_oracle")}
    M["evals10"] = {pol: {e: eval_brief(OUT / "eval10" / pol / e) for e in EVAL_EFFS} for pol in ("skill_random", "skill_template", "skill_big", "hyb_big", "skill_oracle")}
    M["evals200"] = {pol: {e: eval_brief(OUT / "eval200" / pol / e) for e in EVAL_EFFS} for pol in ("skill_template", "hyb_big", "skill_oracle")}
    OODE = split["ood_familiar"] + split["ood_novel"]
    M["evals_ood"] = {pol: {e: eval_brief(OUT / "eval_ood" / pol / e) for e in OODE} for pol in ("skill_template", "skill_bigc", "hyb_bigc", "skill_oracle")}
    M["evals_v1"] = {pol: {e: eval_brief(OUT / "eval_v1" / pol / e) for e in EVAL_EFFS} for pol in ("skill_random", "skill_template", "skill_p2wm", "skill_oracle", "hyb_p2wm")}
    # ---- transfer arms (2.1) and Phase 2 arms at the same positions
    tr = {}
    for pos in (6, 14):
        e = seq[pos]; key = f"{pos:02d}_{e}"; tr[key] = dict(effector=e, position=pos + 1, arms={})
        for arm in ("independent", "guided_v2"):
            d = OUT / "abl" / key / arm
            tr[key]["arms"][f"2.1 {arm}"] = dict(play=play_brief(d / "ds"), wm=wm_metrics(d / "wm"), eval=eval_brief(d / "eval"))
        for arm in ("independent", "wm_guided", "archive_guided"):
            d = P2 / "abl" / key / arm
            tr[key]["arms"][f"P2 {arm}"] = dict(play=play_brief(d / "ds"), wm=wm_metrics(d / "wm"), eval=eval_brief(d / "eval"))
        d = P2 / "seq" / key
        tr[key]["arms"]["P2 full (sequence)"] = dict(play=play_brief(d / "ds"), wm=dict(status="n/a"), eval=eval_brief(d / "eval_full"))
    M["transfer"] = tr
    # ---- media
    media = dict(play_videos=[], panel_videos={}, primitive_videos=[], figures={})
    VID = SITE / "assets" / "videos"; VID.mkdir(parents=True, exist_ok=True)
    if do_video:
        # play clips: for each training effector the pass-B episode with the most flips (step contact preferred)
        for e in seq:
            best = None
            for tag in ("b23", "b22", "a"):
                idx = _load(OUT / "play" / tag / e / "ds" / "index.json")
                if not idx:
                    continue
                for ep in idx["episodes"]:
                    vf = OUT / "play" / tag / e / "ds" / "video" / f"play_ep{int(ep['file'][3:7]):04d}.mp4"
                    if vf.exists() and (best is None or ep.get("flips", 0) > best[0]):
                        best = (ep.get("flips", 0), vf, tag, ep)
            if best:
                w = web_video(best[1], VID / f"play21_{e}.mp4")
                if w:
                    p = poster(w, w.with_suffix(".jpg"))
                    media["play_videos"].append(dict(effector=e, src=f"assets/videos/{w.name}", poster=f"assets/videos/{p.name}" if p else None, flips=best[0],
                                                     caption=f"{e}: goal-free play (Phase 2.1 generator, pass {best[2]}), {best[0]} flips in this episode, real physics"))
        # step-assisted flips: clips cut around measured flips that happened while the object touched the step (found by scanning the logs)
        import subprocess
        saf = _load(OUT / "diag" / "step_assisted_flips.json") or []
        media["step_flip_videos"] = []; seen = set()
        for rec in saf:
            if rec["effector"] in seen or len(media["step_flip_videos"]) >= 8:
                continue
            t = rec["ticks"][0]; src = Path(rec["video"]); dst = VID / f"stepflip_{rec['effector']}.mp4"
            if not dst.exists():
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0, t - 45) / 10:.1f}", "-i", str(src), "-t", "7", "-vf", "scale='min(640,iw)':-2", "-c:v", "libx264", "-crf", "30", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", str(dst)], check=False)
            if dst.exists():
                seen.add(rec["effector"]); media["step_flip_videos"].append(dict(src=f"assets/videos/{dst.name}", caption=f"{rec['effector']}: flip while the cube touches the step (goal-free play, pass {rec['pass_']}, tick {t}), real physics"))
        M["step_assisted_flips"] = dict(n_episodes_with_video=len(saf), by_pass={tag: int(sum(v.get("step_flips") or 0 for v in d.values())) for tag, d in data.items()}, total_flips_by_pass={tag: int(sum(v.get("flips") or 0 for v in d.values())) for tag, d in data.items()})
        for pv in sorted((OUT / "diag").glob("prim_*.mp4")):
            w = web_video(pv, VID / pv.name)
            if w:
                media["primitive_videos"].append(dict(src=f"assets/videos/{w.name}", caption=f"primitive unit test {pv.stem.replace('prim_', '').replace('_', ' ')}: closed-loop execution from starts near the step, real physics"))
        for pol in POLICIES + ["transfer"] + [f"f10:{p}" for p in ("skill_random", "skill_template", "skill_big", "hyb_big", "skill_oracle")] + [f"ood:{p}" for p in ("hyb_bigc", "skill_bigc", "skill_template", "skill_oracle")]:
            if pol.startswith("ood:"):
                cells = [(e, OUT / "eval_ood" / pol[4:] / e) for e in split["ood_familiar"] + split["ood_novel"]]
            elif pol.startswith("f10:"):
                cells = [(e, OUT / "eval10" / pol[4:] / e) for e in EVAL_EFFS]
            else:
                cells = [(e, (OUT / "eval" / pol / e) if (OUT / "eval" / pol / e / "eval.json").exists() else (OUT / "eval_v1" / pol / e)) for e in EVAL_EFFS] if pol != "transfer" else [(f"{k}/{a}", OUT / "abl" / k / a.split(" ", 1)[1] / "eval") for k, v in tr.items() for a in v["arms"] if a.startswith("2.1")]
            for e, evd in cells:
                if not (evd / "eval.json").exists():
                    continue
                render_panels(evd, max_per_cell=3); ej = json.loads((evd / "eval.json").read_text()); clips = []
                for t in ej["trials"]:
                    pvf = evd / "video" / f"trial{t['trial']:02d}_{t['goal_class']}_panel.mp4"
                    if pvf.exists():
                        w = web_video(pvf, VID / f"panel21_{pol.replace(':', '_')}_{e.replace('/', '_').replace(' ', '_')}_t{t['trial']:02d}.mp4")
                        if w:
                            clips.append(dict(src=f"assets/videos/{w.name}", success=t["success30"], goal=t["goal_class"], th0=t["th0_deg"], th_final=t["th_final_deg"],
                                              caption=f"{('UNSEEN effector, zero-shot · ' + pol[4:]) if pol.startswith('ood:') else ('30-trial cell · ' + pol[4:]) if pol.startswith('f10:') else pol} · {e}: {t['goal_class']}, {t['th0_deg']:.0f} -> {t['th_final_deg']:.0f} deg ({'success' if t['success30'] else 'failure'}), real physics"))
                media["panel_videos"][f"{pol}/{e}"] = clips
    (SITE / "data").mkdir(parents=True, exist_ok=True)
    dump_json(M, SITE / "data" / "metrics.json")
    if do_video or not (SITE / "data" / "media.json").exists():
        dump_json(media, SITE / "data" / "media.json")
    print("aggregated:", {k: v for k, v in M["transitions"].items()}, "models", {k: v.get("status") for k, v in M["models"].items()},
          "evals", {p: sum(1 for e in c.values() if e.get("status") == "done") for p, c in ev.items()})
    return M


if __name__ == "__main__":
    import sys
    aggregate21(do_video="--no-video" not in sys.argv)
