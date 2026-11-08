"""Phase 3.1 report builder: docs/cross_effector_wm_3_1/RESULTS_31.md from the records on disk (grasp funnel / bank, play statistics, world-model
metrics, paired physical-vs-frozen evaluation with ID / OOD accounting, videos). Numbers only from files; pending sections say so.
  python scripts/v31/page31.py "<status line>" """
import glob, json, subprocess, sys, time
from math import comb
from pathlib import Path

import numpy as np

D = Path("docs/cross_effector_wm_3_1"); RES = Path("results/phase_3_1"); STATUS = sys.argv[1] if len(sys.argv) > 1 else "PARTIAL"; NOW = time.strftime("%Y-%m-%d %H:%M CET"); COMMIT = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
BANK = json.load(open(D / "GRASP_SPLIT_31.json")) if (D / "GRASP_SPLIT_31.json").exists() else None; MAN = json.load(open(D / "MANIFEST_31.json")) if (D / "MANIFEST_31.json").exists() else None


def load(p):
    return json.loads(Path(p).read_text()) if Path(p).exists() else None


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return (max(0.0, c - h), min(1.0, c + h))


def mcnemar(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c); return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def funnel_table():
    if not BANK:
        return "_Not available yet._\n"
    rows = ["| tool | proposed | geometry feasible | screened | acquired | hold ok | stable (transport ≤ 5 mm / 10°, ≥ 1 N) | clusters | affordance ok | chosen | train / dev / test | stable by family |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for t, F in BANK["funnel"].items():
        G = [g for g in BANK["grasps"].values() if g["tool"] == t]; sp = {s: sum(1 for g in G if g["split"] == s) for s in ("train", "dev", "test")}
        rows.append(f"| {t.split(':')[1]} | {F.get('n_proposed')} | {F.get('n_geometry_feasible')} | {F.get('n_screened')} | {F.get('n_acquired')} | {F.get('n_hold_ok')} | {F.get('n_stable')} | {F.get('n_clusters')} | {F.get('n_affordance_ok')} | {len(G)} | {sp['train']} / {sp['dev']} / {sp['test']} | {F.get('by_family_stable')} |")
    rows2 = ["| grasp | family | station (m) | roll (°) | depth (m) | split | load ≥ (N) | torque ≥ (N·m) | exposed working | nearest training grasp (station frac / roll °) | separated |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for gid, g in BANK["grasps"].items():
        nt = g.get("nearest_train") or {}; rows2.append(f"| {gid} | {g['family']} | {g['station']:+.3f} | {np.degrees(g['roll']):+.0f} | {g['depth']:.3f} | {g['split']} | {g['load_cap_N']} | {g['torque_cap_Nm']} | {g['exposed_working']:.2f} | {nt.get('station_frac', '—')} / {nt.get('roll_deg', '—')} | {nt.get('separated', '—')} |")
    return "\n".join(rows) + "\n\n" + "\n".join(rows2) + "\n"


def reacquire_table():
    v2 = load(RES / "grasps/reacquire_v2.json"); v3 = load(RES / "grasps/reacquire_v3_halfspeed.json")
    if not v2 and not v3:
        return "_Not available yet._\n"
    rows = ["| grasp | split | family | full-speed transport (01:50): acquired / retained / slip lift->ready (mm / °) | half-speed transport (final): acquired / retained / slip (mm / °) | realized vs requested after lift (mm / °) |", "|---|---|---|---|---|---|"]
    def cell(r):
        if r is None:
            return "pending"
        if not r["ok"]:
            return f"no ({r['reason']})"
        sl = r.get("slip_lift_to_ready_mm_deg") or [0, 0]; return f"yes / {'yes' if r.get('retained_after_settle') else 'NO'} / {sl[0]:.1f} / {sl[1]:.1f}"
    for gid in sorted(set(v2 or {}) | set(v3 or {})):
        r2 = (v2 or {}).get(gid); r3 = (v3 or {}).get(gid); rr = r3 or r2; rv = (rr.get("realized_vs_requested_mm_deg") if rr and rr["ok"] else None)
        rows.append(f"| {gid} | {rr['split']} | {rr['family']} | {cell(r2)} | {cell(r3)} | {f'{rv[0]:.1f} / {rv[1]:.1f}' if rv else '—'} |")
    n3 = sum(1 for r in (v3 or {}).values() if r["ok"] and r.get("retained_after_settle")); return f"Every bank grasp re-acquired from the nest without an object (`scripts/v31/reacquire31.py`), under the corrected servo: {sum(1 for r in (v2 or {}).values() if r['ok'] and r.get('retained_after_settle'))}/{len(v2 or {})} held through full-speed transport, {n3}/{len(v3 or {})} through the final half-speed transport.\n\n" + "\n".join(rows) + "\n"


def summary():
    """Key findings from the records on disk (numbers only where they exist)."""
    P = recs("w31", "physical"); F = recs("w31", "frozen"); L = []
    def valid(Rr):
        return {k: r for k, r in Rr.items() if not r.get("acquisition_failed") and not r.get("invalid_start")}
    if P or F:
        L.append(f"- Main matrix (W31 + MPC, same trials, two attachment conditions): {len(P)} physical and {len(F)} frozen records of 432 requested each; acquisition failures {sum(1 for r in P.values() if r.get('acquisition_failed'))} (physical) / {sum(1 for r in F.values() if r.get('acquisition_failed'))} (frozen), invalid starts {sum(1 for r in P.values() if r.get('invalid_start'))} / {sum(1 for r in F.values() if r.get('invalid_start'))}.")
        for sp, lab in (("seen", "ID (seen grasps)"), ("held_out", "OOD (held-out grasp families)"), (None, "all")):
            ids = [i for i in P if i in F and (sp is None or P[i].get("grasp_split") == sp) and not P[i].get("acquisition_failed") and not P[i].get("invalid_start") and not F[i].get("invalid_start")]
            if ids:
                kp = sum(P[i]["success"] for i in ids); kf = sum(F[i]["success"] for i in ids); b = sum(1 for i in ids if P[i]["success"] and not F[i]["success"]); c = sum(1 for i in ids if F[i]["success"] and not P[i]["success"]); lo, hi = wilson(kp, len(ids)); lo2, hi2 = wilson(kf, len(ids))
                L.append(f"- {lab}: physical {kp}/{len(ids)} = {100 * kp / len(ids):.1f} % [{100 * lo:.1f}, {100 * hi:.1f}] vs frozen {kf}/{len(ids)} = {100 * kf / len(ids):.1f} % [{100 * lo2:.1f}, {100 * hi2:.1f}] on the same {len(ids)} valid pairs; paired Δ = {100 * (kp - kf) / len(ids):+.1f} pp, discordant {b} / {c}, McNemar p = {mcnemar(b, c):.3f}; physical drops {sum(1 for i in ids if P[i].get('drop_tick') is not None)}.")
        V = valid(P)
        if V:
            L.append(f"- Physical condition, retention: {sum(1 for r in V.values() if r.get('drop_tick') is not None)}/{len(V)} valid trials dropped the tool; slip > 5 mm or > 10° in {sum(1 for r in V.values() if (r.get('slip_max_mm') or 0) > 5 or (r.get('slip_max_deg') or 0) > 10)}/{len(V)}; task-only SR {sum(1 for r in V.values() if r.get('success_task'))}/{len(V)} vs manipulation SR (task AND retained) {sum(1 for r in V.values() if r['success'])}/{len(V)}.")
    m = load(RES / "wm/w31/metrics.json"); ms = load(RES / "wm/w31/metrics_slip.json")
    if m:
        c10 = m["contact"]["h10"]; L.append(f"- W31 (held-out windows, h10, contact): object {c10['rot_deg']:.1f}° / {c10['pos_cm']:.2f} cm; tool-in-hand {c10['rel_pos_mm']:.2f} mm / {c10['rel_rot_deg']:.2f}° vs constant-relative baseline {c10['rel_pos_const_mm']:.2f} mm / {c10['rel_rot_const_deg']:.2f}°" + (f"; on slip windows ({100 * ms['slip_fraction']:.0f} % of windows) {ms['slip']['h10']['rel_pos_mm']:.2f} mm / {ms['slip']['h10']['rel_rot_deg']:.2f}° vs {ms['slip']['h10']['rel_pos_const_mm']:.2f} mm / {ms['slip']['h10']['rel_rot_const_deg']:.2f}°: the learned tool-in-hand increment does not beat 'the tool stays put'." if ms else "."))
    for ctrl, lab in (("w31_random", "random proposals"), ("w31_frozenrel", "constant-relative inference ablation")):
        C = recs(ctrl, "physical")
        if C:
            ids = [i for i in C if i in P and not C[i].get("acquisition_failed") and not C[i].get("invalid_start") and not P[i].get("acquisition_failed") and not P[i].get("invalid_start")]; VC = valid(C)
            L.append(f"- Control {ctrl} ({lab}, physical, preregistered quarter): {sum(r['success'] for r in VC.values())}/{len(VC)} valid = {100 * np.mean([r['success'] for r in VC.values()]) if VC else 0:.1f} %" + (f"; paired vs W31 on {len(ids)} common valid trials: Δ(W31 − control) = {100 * (np.mean([P[i]['success'] for i in ids]) - np.mean([C[i]['success'] for i in ids])):+.1f} pp." if ids else "."))
    return "\n".join(L) + "\n" if L else "_No evaluation records yet._\n"


def sametool_table():
    rows = ["| mode | direction | grasp | split | family | outcome | object moved (cm) | max slip (mm / °) | drop tick | stages reached (residual mm / °) |", "|---|---|---|---|---|---|---|---|---|---|"]; n = 0
    for f in sorted(glob.glob("results/phase_3_1/sametool/probe/*.json")):
        r = load(Path(f)); o = r.get("outcome") or {}; n += 1
        rows.append(f"| probe | {r.get('direction', '')} | {r['grasp_id']} | {r['grasp_split']} | {BANK['grasps'][r['grasp_id']]['family']} | {'pushed' if r['success'] else ('DROP' if r.get('reason') == 'drop' else 'no push')} | {r.get('object_moved_cm', 0):.1f} | {r.get('slip_max_mm', 0):.0f} / {r.get('slip_max_deg', 0):.0f} | {r.get('drop_tick') or '—'} | " + ", ".join(f"{k}:{'ok' if v['reached'] else 'x'} ({v['residual_mm']:.0f} / {v['residual_deg']:.0f})" for k, v in o.items()) + " |")
    for f in sorted(glob.glob("results/phase_3_1/sametool/mpc/physical/*.json")):
        r = load(Path(f)); n += 1
        rows.append(f"| MPC (W31) | — | {r['grasp_id']} | {r['grasp_split']} | {BANK['grasps'][r['grasp_id']]['family']} | {'SUCCESS' if r['success'] else ('acquisition failed' if r.get('acquisition_failed') else ('DROP' if r.get('drop_tick') is not None else 'failure'))} | — | {r.get('slip_max_mm', 0):.0f} / {r.get('slip_max_deg', 0):.0f} | {r.get('drop_tick') or '—'} | {r.get('n_actions', 0)} actions, eR {r.get('eR_final', 0):.0f}°, ep {100 * r.get('ep_final', 0):.1f} cm |")
    return ("One tool (spoon), one object and start (trial g31_031_spoon-015_061_foam_bri_none_rot_00), six grasps declared in advance. Probe: identical commanded TOOL path for every grasp (stages lift / above / descend / push; 'reached' = servo within 6 mm / 6°; outcome 'pushed' = object displaced > 3 cm while retained). MPC: the same closed-loop controller and goal from the same start.\n\n" + "\n".join(rows) + "\n") if n else "_Not available yet._\n"


def play_table():
    rows = ["| tool | object | status | charged ticks | acquisition ticks | scenes | acquisitions ok / attempts | decisions | labelled branches | drops | scenes with 0 decisions |", "|---|---|---|---|---|---|---|---|---|---|---|"]; tot = dict(ticks=0, acq=0, sc=0, dec=0, rec=0, drops=0, a_ok=0, a_n=0)
    for f in sorted(glob.glob("results/phase_3_1/play/*/*/train/index.json")):
        I = json.loads(Path(f).read_text()); d = Path(f).parent; S = I["scenes"]; a_ok = sum(s["stat"].get("acq_ok", 0) for s in S); a_n = sum(s["stat"].get("acq_attempts", 0) for s in S); dec = sum(s["stat"]["decisions"] for s in S); drops = sum(s["stat"]["drops"] for s in S); zero = sum(1 for s in S if s["stat"]["decisions"] == 0)
        rows.append(f"| {d.parent.parent.name} | {d.parent.name} | {I['status']} | {I['ticks']:,} | {I.get('acq_ticks', 0):,} | {len(S)} | {a_ok} / {a_n} | {dec} | {sum(s['n_rec'] for s in S)} | {drops} | {zero} |")
        for k, v in (("ticks", I["ticks"]), ("acq", I.get("acq_ticks", 0)), ("sc", len(S)), ("dec", dec), ("rec", sum(s["n_rec"] for s in S)), ("drops", drops), ("a_ok", a_ok), ("a_n", a_n)):
            tot[k] += v
    rows.append(f"| **all** | | | {tot['ticks']:,} | {tot['acq']:,} | {tot['sc']} | {tot['a_ok']} / {tot['a_n']} | {tot['dec']} | {tot['rec']} | {tot['drops']} | |")
    return "\n".join(rows) + "\n" if len(rows) > 3 else "_Not available yet._\n"


def wm_table():
    m = load(RES / "wm/w31/metrics.json")
    if not m:
        return "_Not available yet._\n"
    rows = ["| regime | horizon | target rotation (°) | target position (cm) | relative tool pose (mm / °) | constant-relative baseline (mm / °) | n |", "|---|---|---|---|---|---|---|"]
    for reg in ("all", "contact", "all_frozen_rel", "contact_frozen_rel"):
        for h, x in (m.get(reg) or {}).items():
            rows.append(f"| {reg} | {h} | {x['rot_deg']:.2f} | {x['pos_cm']:.2f} | {x['rel_pos_mm']:.2f} / {x['rel_rot_deg']:.2f} | {x['rel_pos_const_mm']:.2f} / {x['rel_rot_const_deg']:.2f} | {x['n']} |")
    ms = load(RES / "wm/w31/metrics_slip.json"); extra = ""
    if ms:
        for reg in ("slip", "slip_frozen_rel", "noslip"):
            for h, x in (ms.get(reg) or {}).items():
                rows.append(f"| {reg} | {h} | {x['rot_deg']:.2f} | {x['pos_cm']:.2f} | {x['rel_pos_mm']:.2f} / {x['rel_rot_deg']:.2f} | {x['rel_pos_const_mm']:.2f} / {x['rel_rot_const_deg']:.2f} | {x['n']} |")
        extra = f" Slip-conditioned regimes (`scripts/v31/wmslip31.py`): windows whose TRUE tool-in-hand pose changes by > 2 mm or > 3° over 10 ticks ({ms['n_slip_windows']:,} of {ms['n_val_windows']:,} validation windows = {100 * ms['slip_fraction']:.1f} %; median true change {ms['true_change_mm_median']:.2f} mm, 90th percentile {ms['true_change_mm_p90']:.1f} mm / {ms['true_change_deg_p90']:.1f}°), `noslip` = the rest."
    return f"Training data: {m.get('ticks'):,} ticks, {m.get('episodes')} episodes, tools {m.get('tools')}, objects {m.get('objects')}; wall {m.get('wall_s', 0) / 60:.0f} min. Regimes `*_frozen_rel` = the same checkpoint with the tool-relative increment clamped (inference ablation).{extra}\n\n" + "\n".join(rows) + "\n"


def recs(ctrl, att):
    return {Path(f).stem: json.loads(Path(f).read_text()) for f in glob.glob(f"results/phase_3_1/eval/{ctrl}/{att}/*.json")}


def sr_row(label, R):
    n_req = len(R); acq_fail = sum(1 for r in R.values() if r.get("acquisition_failed")); V = {k: r for k, r in R.items() if not r.get("acquisition_failed") and not r.get("invalid_start")}; inv = sum(1 for r in R.values() if r.get("invalid_start"))
    k = sum(1 for r in V.values() if r["success"]); kt = sum(1 for r in V.values() if r.get("success_task")); lo, hi = wilson(k, len(V)); ke = sum(1 for r in R.values() if r.get("success")); lo2, hi2 = wilson(ke, n_req)
    return f"| {label} | {n_req} | {acq_fail} | {inv} | {k}/{len(V)} = {100 * k / max(len(V), 1):.1f} % [{100 * lo:.1f}, {100 * hi:.1f}] | {kt}/{len(V)} = {100 * kt / max(len(V), 1):.1f} % | {ke}/{n_req} = {100 * ke / max(n_req, 1):.1f} % [{100 * lo2:.1f}, {100 * hi2:.1f}] |"


def eval_tables(ctrl="w31"):
    P = recs(ctrl, "physical"); F = recs(ctrl, "frozen")
    if not P and not F:
        return "_Not available yet._\n"
    out = []; hdr = ["| condition × split | requested | acquisition failed | invalid start | manipulation SR (valid, retained) [95 % Wilson] | task-only SR (valid) | end-to-end SR over requested [95 %] |", "|---|---|---|---|---|---|---|"]
    rows = list(hdr); csv = ["controller,condition,split,requested,acquisition_failed,invalid_start,valid,success,success_task,sr_valid,wilson_lo,wilson_hi,sr_end_to_end"]
    for att, Rr in (("physical", P), ("frozen", F)):
        for sp in ("seen", "held_out", "all"):
            S = {k: r for k, r in Rr.items() if sp == "all" or r.get("grasp_split") == sp}
            if S:
                rows.append(sr_row(f"{att} · {'ID (seen grasps)' if sp == 'seen' else ('OOD (held-out grasp families)' if sp == 'held_out' else 'all')}", S))
                V = {k: r for k, r in S.items() if not r.get("acquisition_failed") and not r.get("invalid_start")}; k = sum(1 for r in V.values() if r["success"]); lo, hi = wilson(k, len(V))
                csv.append(f"{ctrl},{att},{sp},{len(S)},{sum(1 for r in S.values() if r.get('acquisition_failed'))},{sum(1 for r in S.values() if r.get('invalid_start'))},{len(V)},{k},{sum(1 for r in V.values() if r.get('success_task'))},{k / max(len(V), 1):.4f},{lo:.4f},{hi:.4f},{sum(1 for r in S.values() if r.get('success')) / max(len(S), 1):.4f}")
    out.append("\n".join(rows))
    pr = ["| paired difference physical − frozen | n pairs (both valid) | Δ SR (pp) | discordant (physical only / frozen only) | McNemar p | rates physical / frozen |", "|---|---|---|---|---|---|"]
    for sp, lab in (("seen", "ID"), ("held_out", "OOD"), (None, "all")):
        ids = [i for i in P if i in F and (sp is None or P[i].get("grasp_split") == sp) and not P[i].get("acquisition_failed") and not P[i].get("invalid_start") and not F[i].get("invalid_start")]
        if not ids:
            continue
        b = sum(1 for i in ids if P[i]["success"] and not F[i]["success"]); c = sum(1 for i in ids if F[i]["success"] and not P[i]["success"]); rp = np.mean([P[i]["success"] for i in ids]); rf = np.mean([F[i]["success"] for i in ids])
        pr.append(f"| {lab} | {len(ids)} | {100 * (rp - rf):+.1f} | {b} / {c} | {mcnemar(b, c):.3f} | {100 * rp:.1f} / {100 * rf:.1f} |")
        csv.append(f"{ctrl},paired physical-frozen,{sp or 'all'},{len(ids)},,,{len(ids)},,,{rp - rf:+.4f} delta,{b} physical only,{c} frozen only,{mcnemar(b, c):.4f} mcnemar_p")
    out.append("\n".join(pr))
    for dst in (Path("results/phase_3_1/attachment_ablation_sr.csv"), Path("docs/cross_effector_wm_3_1/attachment_ablation_sr.csv")):
        tmp = dst.with_suffix(".tmp"); tmp.write_text("\n".join(csv) + "\n"); tmp.rename(dst)
    br = ["| stratum | condition | valid | SR | drops | slip events (> 5 mm or > 10°) | mean peak force (N) |", "|---|---|---|---|---|---|---|"]
    for key, f in (("family", lambda r: r["family"]), ("tool", lambda r: r["tool"].split(":")[1]), ("object", lambda r: r["asset"][:14]), ("fixture", lambda r: "fixture" if r["n_fix"] else "none"), ("grasp", lambda r: r["grasp_id"])):
        vals = sorted({f(r) for r in list(P.values()) + list(F.values())})
        for vv in vals:
            for att, Rr in (("physical", P), ("frozen", F)):
                S = [r for r in Rr.values() if f(r) == vv and not r.get("acquisition_failed") and not r.get("invalid_start")]
                if S:
                    br.append(f"| {key} = {vv} | {att} | {len(S)} | {sum(r['success'] for r in S)}/{len(S)} = {100 * np.mean([r['success'] for r in S]):.0f} % | {sum(1 for r in S if r.get('drop_tick') is not None)} | {sum(1 for r in S if (r.get('slip_max_mm') or 0) > 5 or (r.get('slip_max_deg') or 0) > 10)} | {np.mean([r.get('peak_force', 0) for r in S]):.0f} |")
    out.append("\n".join(br))
    return "\n\n".join(out) + "\n"


def controls_table():
    P = recs("w31", "physical"); rows = ["| controller (physical execution, preregistered quarter) | n valid | SR | task-only SR | drops | paired Δ vs W31 on the same trials (pp, n) |", "|---|---|---|---|---|---|"]
    for c in ("w31_frozenrel", "w31_random"):
        Rr = recs(c, "physical")
        if not Rr:
            continue
        V = {k: r for k, r in Rr.items() if not r.get("acquisition_failed") and not r.get("invalid_start")}; ids = [i for i in V if i in P and not P[i].get("acquisition_failed") and not P[i].get("invalid_start")]
        d = (np.mean([P[i]["success"] for i in ids]) - np.mean([V[i]["success"] for i in ids])) if ids else float("nan")
        rows.append(f"| {c} | {len(V)} | {sum(r['success'] for r in V.values())}/{len(V)} = {100 * np.mean([r['success'] for r in V.values()]):.1f} % | {100 * np.mean([r.get('success_task', False) for r in V.values()]):.1f} % | {sum(1 for r in V.values() if r.get('drop_tick') is not None)} | {100 * d:+.1f} ({len(ids)}) |")
    return "\n".join(rows) + "\n" if len(rows) > 2 else "_Not available yet._\n"


def videos():
    out = []
    for f in sorted(glob.glob("results/phase_3_1/videos/*.mp4")):
        if "_web" in f or "/test_" in f:
            continue
        out.append(f"- `{f}`")
    return "\n".join(out) + "\n" if out else "_No final videos yet._\n"


md = f"""# Phase 3.1 results — physically grasped tools for play, world models and MPC

Updated {NOW}. **Status: {STATUS}.** Built by `scripts/v31/page31.py` from the records on disk (commit {COMMIT}; grasp bank sha {(BANK or {}).get('sha256', '')[:12]}; manifest sha {(MAN or {}).get('sha256', '')[:12]}). Plan: `PHASE_3_1_CLAUDE_EXECUTION_12H.md`; method: `METHOD_31.md`; decisions / run log: `RUN_LOG_31.md`; failures: `FAILURES_31.md`; handoff: `HANDOFF_31.md`.

## 0. Key findings so far (verified numbers; see the sections for denominators)
{summary()}
## 1. Physical module and integrity gate
Dynamic tool actor retained by finger contact only (no weld, no attachment drive, no pose following in the physical condition); the scene's only drives are the gripper's two loop closures; open-and-drop, two-finger retention, transport, snapshot-restore (first replay within 0.36 mm, later replays exact) and substep force accounting are in `METHOD_31.md` / `RUN_LOG_31.md`; the integrity video is `results/phase_3_1/smoke/040_large_marker_transverse_0.030_0.00_physical.mp4` (close → lift → tilt / travel → 2 N tip load → push the cube 11 cm → open → fall).

## 2. Grasp bank (category-conditioned synthesis, physically certified)
{funnel_table()}

### Acquisition of every bank grasp under the corrected servo (no object)
{reacquire_table()}
## 3. Physical play
{play_table()}

## 4. World model W31 (dynamic tool)
{wm_table()}

## 5. Closed-loop evaluation: physical grasp vs frozen tool × ID / OOD (same W31 checkpoint, same MPC, same seeds)
Manipulation SR requires the task criterion (30° / 3 cm, 3 settled ticks) and, in the physical condition, the tool still retained; task-only SR drops the retention requirement. ID = training grasp families on fresh starts / seeds; OOD = untouched held-out grasp families of the same tools (held-out configurations; see the separation column of the bank table). Acquisition failures are counted in the requested denominator and the end-to-end rate, never excluded silently. The frozen condition's retention is structurally guaranteed.

{eval_tables()}

### Model controls (preregistered quarter, physical execution)
{controls_table()}

### Same tool, six grasps: matched probe and closed-loop MPC
{sametool_table()}

## 6. Videos
{videos()}
"""
(D / "RESULTS_31.md").write_text(md); print("wrote", D / "RESULTS_31.md")
