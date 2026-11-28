"""Phase 5 video specs from the logged video panel (results/phase_5/5.29/B_goal_vid/<arm>/root_<r>.json + _log.npz; every trial counted).
Specs (-> results/phase_5/videos/spec_*.json, rendered by scripts/v5/vid5.py grid / concat):
  concat_<arm>   one column, every DONE trial of the arm: successes first (root order), then failures (root order) — the success-first
                 ordering of the standing mosaic convention, stated on the page; curated order, never an unbiased metric; every trial of the
                 panel is included, so the counts on the page are the panel's.
  same_<style>   2 x 2 same-trial grid per root (random | ensemble / DiT | privileged simulator), synchronised ticks (slot_ticks = the longest
                 of the four logs), clean ("slim") and contact-annotated ("slimforce"); roots in the order: DiT successes, then DiT failures.
Also writes results/phase_5/videos/panel_outcomes.json (per arm: success / lost counts, per root outcome, match with results/phase_5/5.29/B_goal).
  python3 scripts/v5/vidspec5.py [--panel results/phase_5/5.29/B_goal_vid] [--ref results/phase_5/5.29/B_goal]"""
import argparse, json
from pathlib import Path

import numpy as np

ARMS = ("random", "ens5", "dit5", "sim"); LABEL = dict(random="random choice", ens5="ensemble-MPC", dit5="DiT-MPC (ours)", sim="privileged simulator selector")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--panel", default="results/phase_5/5.29/B_goal_vid"); ap.add_argument("--ref", default="results/phase_5/5.29/B_goal"); ap.add_argument("--out", default="results/phase_5/videos"); ap.add_argument("--same-n", type=int, nargs=2, default=(8, 6), help="roots in the same-trial grids: clean, annotated (DiT successes first, then failures; the artifact size budget limits the count)"); a = ap.parse_args()
    P = Path(a.panel); out = Path(a.out); out.mkdir(parents=True, exist_ok=True); T = {}; outcomes = {}
    for arm in ARMS:
        T[arm] = {}
        for f in sorted((P / arm).glob("root_*.json")):
            t = json.loads(f.read_text())
            if t.get("status") == "DONE" and t.get("log") and (f.parent / t["log"]).exists():
                t["_rec"] = str(f); t["_n"] = int(t["log_ticks"]); T[arm][t["root"]] = t
        ref = {json.loads(f.read_text())["root"]: json.loads(f.read_text()) for f in sorted((Path(a.ref) / arm).glob("root_*.json"))}
        rows = []
        for r, t in sorted(T[arm].items()):
            rr = ref.get(r); rows.append(dict(root=r, success=bool(t["success"]), lost=bool(t["lost"]), final=t["final"], decisions=t["n_decisions"], ticks=t["ticks"], ref_success=(None if rr is None else bool(rr["success"])), ref_final=(None if rr is None else rr["final"]), same_as_ref=(None if rr is None else bool(abs(float(t["final"]["J"]) - float(rr["final"]["J"])) < 0.05))))
        outcomes[arm] = dict(n=len(rows), success=sum(x["success"] for x in rows), lost=sum(x["lost"] for x in rows), same_as_ref=sum(bool(x["same_as_ref"]) for x in rows), ref_known=sum(x["ref_success"] is not None for x in rows), roots=rows)
    (out / "panel_outcomes.json").write_text(json.dumps(outcomes, indent=1))
    def label(arm, t):
        fin = t["final"]; o = "SUCCESS" if t["success"] else ("LOST" if t["lost"] else "FAILURE"); e = "" if t["lost"] else f" · final {fin['rot']:.0f}° / {fin['pos_cm']:.1f} cm"
        return f"root {t['root']} · {o}{e} · {t['n_decisions']} decisions"
    for arm in ARMS:
        ts = list(T[arm].values()); order = sorted([t for t in ts if t["success"]], key=lambda t: t["root"]) + sorted([t for t in ts if not t["success"]], key=lambda t: t["root"])
        spec = dict(cols=1, cap=600, slots=[[dict(rec=t["_rec"], style="slimforce", label=label(arm, t))] for t in order], slot_ticks=[t["_n"] for t in order], arm=arm, order="successes first, then failures (root order); all counted trials of the video panel")
        (out / f"spec_concat_{arm}.json").write_text(json.dumps(spec, indent=1)); print("concat", arm, len(order), "trials", sum(t["_n"] for t in order) / 10, "s")
    common = sorted(set.intersection(*[set(T[arm]) for arm in ARMS])) if all(T[arm] for arm in ARMS) else []
    order = sorted([r for r in common if T["dit5"][r]["success"]]) + sorted([r for r in common if not T["dit5"][r]["success"]])
    for style, n_same in zip(("slim", "slimforce"), a.same_n):
        succ = [r for r in order if T["dit5"][r]["success"]]; fail = [r for r in order if not T["dit5"][r]["success"]]; k_s = min(len(succ), max(1, round(2 * n_same / 3))); sub = succ[:k_s] + fail[:max(0, n_same - k_s)]
        slots = [[dict(rec=T[arm][r]["_rec"], style=style, label=label(arm, T[arm][r])) for arm in ARMS] for r in sub]; ticks = [max(T[arm][r]["_n"] for arm in ARMS) for r in sub]
        (out / f"spec_same_{style}.json").write_text(json.dumps(dict(cols=2, cap=600, slots=slots, slot_ticks=ticks, roots=sub, arms=list(ARMS), order=f"first {k_s} DiT successes then {len(sub) - k_s} DiT failures (root order) of the {len(order)} common roots; subset for the artifact size budget"), indent=1)); print("same", style, len(sub), "roots", sum(ticks) / 10, "s")


if __name__ == "__main__":
    main()
