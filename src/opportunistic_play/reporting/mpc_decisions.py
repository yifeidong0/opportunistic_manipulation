"""Compact per-decision MPC records for the proposal/selection plots on the Phase 2.1 page.

Reads results/oplay21/mpc_plots/<policy>/<effector>/{candidate_traces.json, eval.json} (recorded skill-MPC runs) and writes
artifacts/<page>/data/mpc_decisions.json: realised error-to-goal per tick, and for every decision the predicted error curve
of every proposal (model members' mean, or the closed-loop simulated outcome for the oracle), its cost, and the executed window.
Nothing is estimated: trials without recorded decisions are skipped."""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "results/oplay21/mpc_plots_v"
VID = ROOT / "artifacts/cross-effector-wm-2-1/assets/videos"
OUT = ROOT / "artifacts/cross-effector-wm-2-1/data/mpc_decisions.json"
LABEL = dict(skill_big="skill-MPC, big model", hyb_big="hybrid (model + template), big model", skill_oracle="oracle selector (closed-loop simulation)")


def main(out=OUT, video=True):
    cells = []
    for pol_dir in sorted(SRC.glob("*")):
        for eff_dir in sorted(pol_dir.glob("*")):
            ct, ev = eff_dir / "candidate_traces.json", eff_dir / "eval.json"
            if not ct.exists() or not ev.exists():
                continue
            traces = json.load(open(ct)); evj = json.load(open(ev)); by_trial = {t["trial"]: t for t in evj["trials"]}
            trials = []
            for tr in traces:
                e = by_trial.get(tr["trial"], {})
                decs = []
                for d in tr["decisions"]:
                    if "tick" not in d:
                        continue
                    cands = [dict(J=round(c["J"], 3), fam=c["family"], exp=c["expected"], nav=c.get("n_nav", 0),
                                  th=(c["th_pred"] if c.get("th_pred") is not None else None)) for c in d["candidates"]]
                    decs.append(dict(tick=d["tick"], tick_end=d.get("tick_end"), end=d.get("end"), k=d["k"], th_now=round(d["th_now"], 1), th_end=(round(d["th_end"], 1) if d.get("th_end") is not None else None),
                                     ticks=d.get("ticks"), core_ticks=d.get("core_ticks"), cands=cands))
                if decs:
                    rec = dict(trial=tr["trial"], goal=tr["goal_class"], th=[round(v, 1) for v in tr["th_hist"]], success=bool(e.get("success30")),
                               t_success=e.get("t_success30"), reason=e.get("reason"), n_aborts=e.get("n_aborts", 0), decisions=decs)
                    if video and e.get("video") and Path(e["video"]).exists():
                        from opportunistic_play.reporting.build_site import poster, web_video
                        from opportunistic_play.reporting.mpc_video import render
                        src = eff_dir / "video" / f"trial{tr['trial']:02d}_{tr['goal_class']}_mpc.mp4"
                        if not src.exists():
                            render(eff_dir, tr["trial"], src, policy=pol_dir.name)
                        w = web_video(src, VID / f"mpc_{pol_dir.name}_{eff_dir.name}_t{tr['trial']:02d}.mp4", max_w=1408)
                        if w:
                            rec["video"] = f"assets/videos/{w.name}"; pj = poster(w, w.with_suffix(".jpg"), t=0.4); rec["poster"] = f"assets/videos/{pj.name}" if pj else None
                    trials.append(rec)
            if trials:
                cells.append(dict(policy=pol_dir.name, label=LABEL.get(pol_dir.name, pol_dir.name), effector=eff_dir.name, n=len(by_trial),
                                  k30=sum(1 for t in by_trial.values() if t.get("success30")), trials=trials,
                                  oracle=(pol_dir.name == "skill_oracle"), horizon=max((len(c["th"]) for t in trials for d in t["decisions"] for c in d["cands"] if c["th"]), default=0)))
    # chosen-proposal prediction vs realised error at the end of the executed window (model cells only; oracle curves are simulated outcomes)
    import numpy as np
    summary = []
    for c in cells:
        pred, real, now = [], [], []
        for t in c["trials"]:
            for d in t["decisions"]:
                ch = d["cands"][d["k"]]
                if d.get("th_end") is None or not d.get("core_ticks") or ch["th"] is None:
                    continue
                pred.append(ch["th"][min(d["core_ticks"], len(ch["th"])) - 1]); real.append(d["th_end"]); now.append(d["th_now"])
        if pred:
            pred, real, now = map(np.asarray, (pred, real, now)); imp = pred < now - 3.0
            summary.append(dict(policy=c["policy"], effector=c["effector"], n_dec=int(len(pred)), mae_deg=float(np.median(np.abs(pred - real))),
                                n_pred_improve=int(imp.sum()), frac_real_improve_given_pred=float(np.mean(real[imp] < now[imp] - 3.0)) if imp.any() else None,
                                bias_deg=float(np.median(real - pred))))
    for r in summary:
        print(r)
    out.parent.mkdir(parents=True, exist_ok=True)
    json.dump(dict(dt_s=0.1, cells=cells, summary=summary), open(out, "w"), separators=(",", ":"))
    print(f"{out} {out.stat().st_size/1e6:.2f} MB; cells:", [(c["policy"], c["effector"], len(c["trials"]), c["k30"], c["n"]) for c in cells])


if __name__ == "__main__":
    main(OUT, video="--no-video" not in sys.argv)
