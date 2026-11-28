"""Phase 3.12 paired failure diagnosis of DiT-MPC against the Anchor records on the quarter (or final) panel: where does a different local
predictor change the closed-loop outcome, and when it fails, is the failure in proposal (no contact / no feasible intent), ranking (the chosen
intent's predicted goal error vs the realised one), contact execution (object lost, no progress during an executed intent) or latency?
Both arms share the evaluator, scenes, seeds, candidate generator, route step and cost; only the predictor behind the local planner differs.
  python3 scripts/v312/diag312.py --panel quarter [--arm ditmpc312]   -> results/phase_3_12/analysis/diag_<panel>.{json,md}"""
import argparse, json, os, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "scripts/v312")
import anal312 as AN

DEG_PER_M = 600.0           # skill_mpc._goal_err: planner goal error = rotation (deg) + 600 * position error (m)


def err_track(r):
    """Planner-side goal error per tick (deg + 600 * m), from the record's per-tick log."""
    L = r["log"]; eR = np.asarray(L["eR"], float); ep = np.asarray(L["ep"], float); return eR + DEG_PER_M * ep


def failure_class(r):
    if not AN.valid(r):
        return "invalid_start"
    if r["success"]:
        return "success"
    reason = r.get("reason") or ""
    if reason.startswith("lost") or reason == "cube_lost" or r.get("drop_tick") is not None:
        return "object_lost"
    if reason and reason not in ("timeout", "cap"):
        return "safety:" + reason
    if r.get("first_contact") is None:
        return "no_contact"
    if r.get("n_actions", 0) >= r.get("cap_ticks", 10 ** 9):
        return "timeout_contact"
    return "other:" + (reason or "none")


def decisions(r):
    """Per new-intent decision: tick, executor (36 = local planner's intent, 38 = route primitive), predicted goal error of the local intent
    (e36 = min over the horizon of the predictor's goal error) and the realised best goal error inside the executed window."""
    dec = [x for x in r["log"].get("dec", []) if isinstance(x[2], str) and (x[2].startswith("mpc36") or x[2].startswith("route"))]
    tr = {t["tick"]: t for t in r["planner"].get("trace", [])}; E = err_track(r); out = []
    for k, x in enumerate(dec):
        t0 = int(x[0]); t1 = int(dec[k + 1][0]) if k + 1 < len(dec) else len(E) - 1; t = tr.get(t0, {})
        e36 = t.get("e36"); e38 = t.get("e38"); now = float(E[min(t0, len(E) - 1)]); best = float(E[t0:max(t1, t0 + 1)].min()) if len(E) > t0 else now
        out.append(dict(tick=t0, t_end=t1, exec=int(x[1]), src=x[2], e_now=now, e36=e36, e38=e38, realised_best=best, progress=now - best, optimism=(best - e36) if e36 is not None else None, use38=t.get("use38")))
    return out


def summarize(R, ids, arm):
    V = {i: R[i] for i in ids if i in R and AN.valid(R[i])}; cls = {}
    for r in V.values():
        cls[failure_class(r)] = cls.get(failure_class(r), 0) + 1
    D = {i: decisions(r) for i, r in V.items()}
    loc = [d for ds in D.values() for d in ds if d["exec"] == 36 and d["e36"] is not None]; rou = [d for ds in D.values() for d in ds if d["exec"] == 38]
    opt = np.array([d["optimism"] for d in loc]); prog = np.array([d["progress"] for d in loc]); prog_r = np.array([d["progress"] for d in rou])
    out = dict(arm=arm, valid=len(V), classes=cls, decisions_per_scene=float(np.mean([len(d) for d in D.values()])) if D else None,
               local_intents=len(loc), route_chunks=len(rou), route_share=round(len(rou) / max(1, len(loc) + len(rou)), 3),
               local_optimism_deg=dict(mean=float(opt.mean()), median=float(np.median(opt)), p90=float(np.percentile(opt, 90)), frac_pos=float((opt > 0).mean()), frac_10=float((opt > 10).mean()), frac_zero=float((np.abs(opt) < 1).mean()), n=int(len(opt))) if len(opt) else None,
               local_progress_deg=dict(mean=float(prog.mean()), median=float(np.median(prog)), frac_none=float((prog < 1.0).mean())) if len(prog) else None,
               route_progress_deg=dict(mean=float(prog_r.mean()), median=float(np.median(prog_r)), frac_none=float((prog_r < 1.0).mean())) if len(prog_r) else None,
               ticks_mean=float(np.mean([r["n_actions"] for r in V.values()])) if V else None, first_contact_none=sum(1 for r in V.values() if r.get("first_contact") is None),
               contact_ticks_mean=float(np.mean([r.get("contact_ticks", 0) for r in V.values()])) if V else None, wall_s_mean=float(np.mean([r.get("wall_s", 0) for r in V.values()])) if V else None,
               plan_ms_mean=float(np.mean([r.get("plan_ms", 0) for r in V.values()])) if V else None)
    if any(r.get("dit") for r in V.values()):
        out["dit_rollout_calls_mean"] = float(np.mean([r["dit"]["rollout_calls"] for r in V.values() if r.get("dit")])); out["dit_rollout_s_mean"] = float(np.mean([r["dit"]["rollout_ms_mean"] for r in V.values() if r.get("dit") and r["dit"].get("rollout_ms_mean")]) / 1000)
    return out, D


def lost_context(r, D):
    """For an object-lost failure: was the object lost during a local (36) intent or a route chunk (38)?"""
    if failure_class(r) != "object_lost" or not D:
        return None
    t = r.get("drop_tick") or r["n_actions"]; last = [d for d in D if d["tick"] <= t]; return (last[-1]["src"].split(":")[0] if last else None)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--panel", default="quarter"); ap.add_argument("--arm", default="ditmpc312"); a = ap.parse_args()
    ids = [l.strip() for l in open(AN.PANELS[a.panel]) if l.strip()]
    A = AN.load(AN.ANCHOR, ids); B = AN.load(f"results/phase_3_12/eval/{a.panel}/{a.arm}", ids)
    common = [i for i in ids if i in A and i in B and AN.valid(A[i]) and AN.valid(B[i])]
    sa, DA = summarize(A, common, "anchor311"); sb, DB = summarize(B, common, a.arm)
    pair = dict(n=len(common), both_success=sum(1 for i in common if A[i]["success"] and B[i]["success"]), both_fail=sum(1 for i in common if not A[i]["success"] and not B[i]["success"]),
                anchor_only=sum(1 for i in common if A[i]["success"] and not B[i]["success"]), arm_only=sum(1 for i in common if B[i]["success"] and not A[i]["success"]))
    # discordant scenes with their failure classes and decision accounting
    rows = []
    for i in common:
        ra, rb = A[i], B[i]; m = AN.MAN[i]
        rows.append(dict(id=i, stratum=m["stratum311"], family=m["family"], face="transition" in m["task_class"], n_fix=rb.get("n_fix"), anchor=("S" if ra["success"] else failure_class(ra)), arm=("S" if rb["success"] else failure_class(rb)),
                         ticks=[ra["n_actions"], rb["n_actions"]], local36=[sum(1 for d in DA[i] if d["exec"] == 36), sum(1 for d in DB[i] if d["exec"] == 36)], route38=[sum(1 for d in DA[i] if d["exec"] == 38), sum(1 for d in DB[i] if d["exec"] == 38)],
                         lost_during=[lost_context(ra, DA[i]), lost_context(rb, DB[i])], rollout_s=(round(rb["dit"]["rollout_ms_mean"] / 1000, 1) if rb.get("dit") and rb["dit"].get("rollout_ms_mean") else None)))
    # transitions between the arms' failure classes
    trans = {}
    for r in rows:
        k = f"{r['anchor']} -> {r['arm']}"; trans[k] = trans.get(k, 0) + 1
    # strata of the discordant pairs
    disc = {}
    for key in ("stratum", "family", "face", "n_fix"):
        disc[key] = {}
        for r in rows:
            v = str(r[key]); d = disc[key].setdefault(v, [0, 0, 0]); d[2] += 1
            if r["anchor"] == "S" and r["arm"] != "S": d[0] += 1
            if r["arm"] == "S" and r["anchor"] != "S": d[1] += 1
    # lost-object accounting
    lost = {arm: {} for arm in ("anchor", "arm")}
    for r in rows:
        for j, arm in enumerate(("anchor", "arm")):
            if r[arm] == "object_lost":
                k = r["lost_during"][j] or "unknown"; lost[arm][k] = lost[arm].get(k, 0) + 1
    out = dict(panel=a.panel, arm=a.arm, n_panel=len(ids), anchor_records=len(A), arm_records=len(B), paired_valid=len(common), complete=len(B) >= len(ids), pair=pair, transitions=trans, discordant_by=disc, lost_during=lost, anchor=sa, arm_summary=sb, rows=rows)
    od = Path("results/phase_3_12/analysis"); od.mkdir(parents=True, exist_ok=True); f = od / f"diag_{a.panel}.json"; tmp = f.with_suffix(".tmp"); tmp.write_text(json.dumps(out, indent=1)); os.replace(tmp, f)
    # markdown
    L = [f"# Paired failure diagnosis — {AN.LAB.get(a.arm, a.arm)} vs {AN.LAB['anchor311']} on the {a.panel} panel", "",
         f"Scenes: {len(ids)} in the panel, {len(B)} {a.arm} records so far ({'complete' if out['complete'] else 'PARTIAL'}), {len(common)} valid pairs. Same evaluator, seeds, candidate generator, route step and cost; only the local planner's predictor differs (5-member ensemble vs DiT samples).", "",
         "## Paired outcomes", "", "| both succeed | both fail | Anchor only | " + a.arm + " only |", "|---|---|---|---|", f"| {pair['both_success']} | {pair['both_fail']} | {pair['anchor_only']} | {pair['arm_only']} |", "",
         "## Failure classes (valid paired scenes)", "", "| class | Anchor | " + a.arm + " |", "|---|---|---|"]
    for k in sorted(set(sa["classes"]) | set(sb["classes"])):
        L.append(f"| {k} | {sa['classes'].get(k, 0)} | {sb['classes'].get(k, 0)} |")
    L += ["", "Transitions (Anchor class → " + a.arm + " class): " + ", ".join(f"{k}: {v}" for k, v in sorted(trans.items(), key=lambda kv: -kv[1])), "",
          "## Decision accounting", "", "| quantity | Anchor | " + a.arm + " |", "|---|---|---|"]
    def g(s, k, sub=None, fmt="{:.2f}"):
        v = s.get(k); v = v.get(sub) if (sub and isinstance(v, dict)) else v; return fmt.format(v) if isinstance(v, (int, float)) else "–"
    for lab, k, sub, fmt in (("new-intent decisions per scene", "decisions_per_scene", None, "{:.1f}"), ("local (predictor-chosen) intents, total", "local_intents", None, "{}"), ("route chunks, total", "route_chunks", None, "{}"), ("share of decisions taken by the route step", "route_share", None, "{:.2f}"),
                             ("optimism of the chosen local intent: realised best − predicted (deg-equivalent), mean", "local_optimism_deg", "mean", "{:.1f}"), ("… median", "local_optimism_deg", "median", "{:.1f}"), ("… 90th percentile", "local_optimism_deg", "p90", "{:.1f}"), ("… fraction of intents that under-delivered (> 0)", "local_optimism_deg", "frac_pos", "{:.2f}"), ("… fraction that under-delivered by > 10", "local_optimism_deg", "frac_10", "{:.2f}"), ("… fraction predicted and realised as no progress (|optimism| < 1)", "local_optimism_deg", "frac_zero", "{:.2f}"), ("… intents with a recorded prediction", "local_optimism_deg", "n", "{}"),
                             ("progress of local intents (error now − best in window), mean", "local_progress_deg", "mean", "{:.1f}"), ("… fraction with no progress (< 1)", "local_progress_deg", "frac_none", "{:.2f}"), ("progress of route chunks, mean", "route_progress_deg", "mean", "{:.1f}"), ("… fraction with no progress", "route_progress_deg", "frac_none", "{:.2f}"),
                             ("ticks per scene", "ticks_mean", None, "{:.0f}"), ("scenes without any tool contact", "first_contact_none", None, "{}"), ("contact ticks per scene", "contact_ticks_mean", None, "{:.0f}"), ("planner time per decision, ms", "plan_ms_mean", None, "{:.0f}"), ("wall per scene, s", "wall_s_mean", None, "{:.0f}"),
                             ("DiT rollout calls per scene", "dit_rollout_calls_mean", None, "{:.1f}"), ("DiT rollout time per call, s", "dit_rollout_s_mean", None, "{:.1f}")):
        L.append(f"| {lab} | {g(sa, k, sub, fmt)} | {g(sb, k, sub, fmt)} |")
    L += ["", "Object lost during: Anchor " + json.dumps(lost["anchor"]) + "; " + a.arm + " " + json.dumps(lost["arm"]), "", "## Discordant pairs by stratum / family / support change / fixture (Anchor-only wins, " + a.arm + "-only wins, n)", ""]
    for key, d in disc.items():
        L.append(f"- {key}: " + ", ".join(f"{v}: {x[0]} / {x[1]} / {x[2]}" for v, x in sorted(d.items())))
    L += ["", "## Per-scene table (discordant first)", "", "| scene | stratum | family | fix | Anchor | " + a.arm + " | ticks A/D | local intents A/D | route chunks A/D | lost during A/D | DiT s/call |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: (r["anchor"] == r["arm"], r["id"])):
        L.append(f"| {r['id']} | {r['stratum']} | {r['family']}{' (face)' if r['face'] else ''} | {r['n_fix']} | {r['anchor']} | {r['arm']} | {r['ticks'][0]}/{r['ticks'][1]} | {r['local36'][0]}/{r['local36'][1]} | {r['route38'][0]}/{r['route38'][1]} | {r['lost_during'][0] or '–'}/{r['lost_during'][1] or '–'} | {r['rollout_s'] or '–'} |")
    f = od / f"diag_{a.panel}.md"; tmp = f.with_suffix(".tmp"); tmp.write_text("\n".join(L) + "\n"); os.replace(tmp, f); print("\n".join(L[:40]))


if __name__ == "__main__":
    main()
