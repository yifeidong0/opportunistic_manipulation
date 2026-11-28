"""Phase 5.5b: assemble docs/cross_effector_wm_5_5b/RESULTS_55b.md from the analysis files (no hand-copied numbers).
  python3 scripts/v55b/res55b.py"""
import glob, json, os, time
from pathlib import Path

import numpy as np

A = Path("results/phase_5_5b/analysis"); M = Path("results/phase_5_5b/models"); f = lambda x, d=1: "–" if x is None else f"{x:.{d}f}"
J = lambda p: json.loads(Path(p).read_text()) if Path(p).exists() else None


def sec_audit_tokens():
    S = J(A / "diag_T1rec_summary.json")
    if not S:
        return "Pending.\n"
    au = S["audit"]; L = [f"Matched candidates: {S['n']} ({', '.join(f'{c} {n}' for c, n in S['counts'].items())}); T1-recovery decision groups, which no Phase 5.5 world model trained on.", "",
         f"**H1 audit (labels, frames, decoding).** Recorded group end vs the branch episode's settled end: median {f(au['audit_episode_vs_group_deg']['median'], 2)}°, max {f(au['audit_episode_vs_group_deg']['max'], 2)}° / {f(au['audit_episode_vs_group_cm']['max'], 2)} cm; trainer target encoded and decoded back: median {f(au['audit_target_roundtrip_deg']['median'], 2)}°, max {f(au['audit_target_roundtrip_deg']['max'], 2)}° / {f(au['audit_target_roundtrip_cm']['max'], 2)} cm. **H1 rejected**: targets, frames and decoding are exact.", "",
         "**H3 input variants** (same candidates and models; settled-end rotation error, median / p90). PP = planning inputs as the MPC builds them; PH = PP with history masked as in training; PR = PP with realized actions; RP = PP with realized state and tool pose; RR = realized state and actions with planning history; RH = RR with masked history; TR = the trainer's own tokens; TRp = TR with planning primitive tokens.", "",
         "| Model | Inputs | Refinement | Other motion | Face change | Flip recall / precision |", "|---|---|---|---|---|---|"]
    for k, d in S["variants"].items():
        m, v = k.split("|")
        if m in ("Bcomb2_all", "Full54") and v in ("PP", "PH", "PR", "RP", "RR", "RH", "TR", "TRp"):
            L.append(f"| {m} | {v} | {f(d['refine']['rot_med'])}° / {f(d['refine']['rot_p90'])}° | {f(d['other']['rot_med'])}° / {f(d['other']['rot_p90'])}° | {f(d['face']['rot_med'])}° / {f(d['face']['rot_p90'])}° | {100 * d['flip_recall']:.0f} % / {100 * d['flip_precision']:.0f} % |")
    L += ["", "**H4 oracle mode and symmetry** (planning inputs).", "", "| Model | Category | True-mode component, median / p90 | p(true mode), median | Best of all members x modes | Modulo block symmetries (exact / incl. 90° about the long axis) |", "|---|---|---|---|---|---|"]
    for m, o in S["oracle"].items():
        if m in ("Bcomb2_all", "Bfinal", "Full54"):
            for c in ("refine", "other", "face"):
                x = o[c]; L.append(f"| {m} | {c} | {f(x.get('oracle_mode_rot_med'))}° / {f(x.get('oracle_mode_rot_p90'))}° | {f(x.get('p_true_mode_med'), 2)} | {f(x['best_of'])}° | {f(x['sym_exact_rot_med'])}° / {f(x['sym_near_rot_med'])}° |")
    return "\n".join(L) + "\n"


def sec_predictability():
    rows = [json.loads(Path(p).read_text()) for p in glob.glob(str(A / "predictability" / "cand_*.json"))]
    if not rows:
        return "Pending.\n"
    L = [f"{len(rows)} recorded candidates re-executed from their saved decision snapshots: once with the recorded (5-decimal) parameters, and 16 times with the block nudged in the plane (≤ 1 mm, ≤ 0.5° yaw).", "",
         "| Recorded outcome | n | Replay lands on the recorded face | Replay vs record, median / p90 | Nudged spread, median / p90 | Candidates where some nudge changes the landing face | Mean fraction of nudged runs on another face |", "|---|---|---|---|---|---|---|"]
    for c in ("face", "refine", "other"):
        r = [x for x in rows if x["cat"] == c]
        if r:
            p = lambda k, q: float(np.percentile([x[k] for x in r], q))
            L.append(f"| {c} | {len(r)} | {100 * np.mean([x['exact_face'] == x['record_face'] for x in r]):.0f} % | {f(p('exact_vs_record_deg', 50))}° / {f(p('exact_vs_record_deg', 90))}° | {f(p('spread_rot_med', 50))}° / {f(p('spread_rot_med', 90))}° | {100 * np.mean([x['face_disagree'] > 0 for x in r]):.0f} % | {100 * np.mean([x['face_disagree'] for x in r]):.0f} % |")
    L += ["", "| Family | n | Nudged spread, median | Candidates with a face change under nudges |", "|---|---|---|---|"]
    for fam in sorted({x["family"] for x in rows}):
        r = [x for x in rows if x["family"] == fam]; L.append(f"| {fam} | {len(r)} | {f(float(np.median([x['spread_rot_med'] for x in r])))}° | {100 * np.mean([x['face_disagree'] > 0 for x in r]):.0f} % |")
    Cg = J(A / "ceiling.json")
    if Cg:
        L += ["", "**Physical ceiling of landing-face prediction** (scripts/v55b/ceiling55b.py). The 17 runs per candidate give an empirical landing-face distribution; a predictor that cannot resolve state differences below 1 mm / 0.5° is right at most as often as the most frequent face occurs.", "",
              "| Recorded outcome | n | Face ceiling (mean) | Face-change vs no-change ceiling (mean) | Mean P(face change) under nudges | Candidates with > 1 landing face | Recorded face = most frequent face |", "|---|---|---|---|---|---|---|"]
        for c, x in Cg["by_cat"].items():
            L.append(f"| {c} | {x['n']} | {100 * x['face_ceiling_mean']:.0f} % | {100 * x['flip_ceiling_mean']:.0f} % | {100 * x['p_flip_mean']:.0f} % | {100 * x['frac_multi_face']:.0f} % | {100 * x['frac_record_is_mode']:.0f} % |")
        L += ["", "Face ceiling of recorded face changes by primitive family: " + ", ".join(f"{k} {100 * v['face_ceiling_mean']:.0f} % (n {v['n']})" for k, v in Cg["face_by_family"].items()) + "."]
    return "\n".join(L) + "\n"


def sec_overfit():
    L = ["| Head | Training groups | Training candidates | Refinement | Other motion | Face change (median / p90) | Training top-1 recall |", "|---|---|---|---|---|---|---|"]
    for m in ("overfit_g1", "overfit_g10", "overfit_g100", "overfit_g1_term", "overfit_g10_term"):
        x = J(M / m / "metrics.json")
        if x:
            t = x["train"]; L.append(f"| {'term' if 'term' in m else 'face'} | {x['n_train_groups']} | {x['n_train']} | {f(t['refine']['rot_med'], 2)}° | {f(t['other']['rot_med'], 2)}° | {f(t['face']['rot_med'], 2)}° / {f(t['face']['rot_p90'], 2)}° | {100 * t['top1_recall']:.0f} % |")
    return "\n".join(L) + "\n"


def sec_obs():
    O = J(A / "observability.json"); P = J(A / "pcan_pc_face.json")
    if not O:
        return "Pending.\n"
    L = [f"Nearest-neighbour pairs among training candidates from different decisions ({O['n_pairs']} queries; distance = RMS difference of normalised planning inputs):", "", "| Input distance | Pairs | Different landing face | Settled-motion magnitude differs by > 30° | Same primitive family |", "|---|---|---|---|---|"]
    for b in O["bins"]:
        L.append(f"| {f(b['lo'], 2)}–{f(b['hi'], 2)} | {b['n']} | {100 * b['face_outcome_differs']:.0f} % | {100 * b['motion_mag_diff_gt30']:.0f} % | {100 * b['same_family']:.0f} % |")
    fq = O["flip_queries"]; L += ["", f"For the {fq['n']} training flips among the queries, the nearest neighbour lands on a different face in {100 * fq['nn_face_differs']:.0f} % of cases (median distance {f(fq['nn_dist_med'], 2)}). Held-out candidates' nearest-training distance: median {f(O['val_nn_dist_quantiles'][2], 2)} (p10 {f(O['val_nn_dist_quantiles'][0], 2)}, p90 {f(O['val_nn_dist_quantiles'][4], 2)})."]
    if P:
        L += ["", "Held-out non-flip error of the planning-consistent face model by nearest-training distance quartile: " + ", ".join(f"{f(b['lo'], 2)}–{f(b['hi'], 2)}: {f(b['rot_med_nonface'])}°" for b in P["by_nn_distance"]) + "."]
    return "\n".join(L) + "\n"


def sec_heldout():
    W = J(A / "wmoff_pcval.json")
    if not W:
        return "Pending.\n"
    L = ["Same held-out candidates for every model: Dev55 and ValPred55 decision groups (teacher and Full54 runs), never trained on.", "", "| Model | Refinement median / p90 | Other motion median / p90 | Face change median / p90 | Flip precision / recall | Regret mean / median | Top-1 recall |", "|---|---|---|---|---|---|---|"]
    for m, r in W["results"].items():
        L.append(f"| {m} | {f(r['refine']['rot_med'])}° / {f(r['refine']['rot_p90'])}° | {f(r['other']['rot_med'])}° / {f(r['other']['rot_p90'])}° | {f(r['face']['rot_med'])}° / {f(r['face']['rot_p90'])}° | {f(None if r['flip_precision'] is None else 100 * r['flip_precision'], 0)} / {f(None if r['flip_recall'] is None else 100 * r['flip_recall'], 0)} % | {f(r['regret_mean'])} / {f(r['regret_median'])} | {100 * r['top1_recall']:.0f} % |")
    for m in sorted(p.name for p in M.glob("pc_*")):
        x = J(M / m / "metrics.json")
        if x:
            v = x["val"]; L.append(f"| {m} (planning-consistent) | {f(v['refine']['rot_med'])}° / {f(v['refine']['rot_p90'])}° | {f(v['other']['rot_med'])}° / {f(v['other']['rot_p90'])}° | {f(v['face']['rot_med'])}° / {f(v['face']['rot_p90'])}° | {100 * v['flip_precision']:.0f} / {100 * v['flip_recall']:.0f} % | {f(v['regret_mean'])} / {f(v['regret_median'])} | {100 * v['top1_recall']:.0f} % |")
    Om = J(A / "ormode.json")
    if Om:
        L += ["", f"**Offline oracle mode** (scripts/v55b/ormode55b.py; same {Om['results'][next(iter(Om['results']))]['n_groups']} held-out groups, planning-consistent face head, its per-face poses scored with a one-hot TRUE landing face):", "", "| Scoring | Top-1 recall (within 5 cost units) | Regret mean / median | Face-change rotation error, median |", "|---|---|---|---|"]
        for k, r in Om["results"].items():
            L.append(f"| {k} | {100 * r['top1_recall']:.0f} % | {f(r['regret_mean'])} / {f(r['regret_median'])} | {f(r['face']['rot_med'])}° |")
    Lo = J(A / "pcloss.json")
    if Lo:
        L += ["", f"Physical-loss prediction on the same held-out set ({Lo['n_lost']} of {Lo['n']} candidates lost, {100 * Lo['observed_rate']:.1f} %): " + "; ".join(f"{m} Brier {x['brier']:.4f}, AUROC {f(x['auroc'], 2)}, mean predicted {100 * x['mean_pred']:.1f} %, median p(loss) on lost candidates {x['p_on_lost_med']:.3f}" for m, x in Lo["models"].items()) + "; Brier of the earlier models: " + ", ".join(f"{m} {r['loss_brier']:.4f}" for m, r in W["results"].items()) + "."]
    for nm, P in (("planning-consistent face model", J(A / "pcan_pc_face.json")), ("same model with the prior correction (ratio 0.103)", J(A / "pcan_pc_face_cal.json")), ("face model retrained with the added landing-face data", J(A / "pcan_pc_face_flip.json"))):
        if not P:
            continue
        fc = P["face"]; L += ["", f"Face-change candidates, {nm}: error with its own predicted landing face {f(fc['rot_med'])}° (p90 {f(fc['rot_p90'])}°); **given the true landing face {f(fc['oracle_face_rot_med'])}° (p90 {f(fc['oracle_face_rot_p90'])}°)**; predicted face correct in {100 * fc['argmax_face_right']:.0f} %; flip detection AUROC {f(P['flip_auroc'], 2)}. Reliability of the predicted flip probability: " + "; ".join(f"[{b['lo']}, {b['hi']}) n {b['n']}, observed {f(None if b['observed'] is None else 100 * b['observed'], 0)} %" for b in P["flip_reliability"]) + ".",
              "", "Held-out error by primitive family (face model, all non-lost candidates): " + ", ".join(f"{k} {f(v['rot_med'])}° (n {v['n']}, face changes {v['n_face']})" for k, v in P["family"].items()) + "."]
    return "\n".join(L) + "\n"


def sec_closed_loop():
    T = J(A / "dev55_55b.json")
    if not T:
        return "Pending.\n"
    S = T["summary"]; L = ["Dev55 (24 roots × 3 tasks; same roots, goals, full pool, executor and 24-decision protocol for every learned MPC arm; development panel, not sealed).", "", "| Arm | Reorientation | Reposition | Repose | Total | Physical losses |", "|---|---|---|---|---|---|"]
    NM = {"Full54": "Full54 — Phase 5.4 dynamics", "Bcomb2_all": "B-combined — Phase 5.5 dynamics", "Bfinal": "B-final — Phase 5.5 dynamics + aggregation", "PC_term": "Planning-consistent, plain head (PC_term)", "PC_face": "Planning-consistent, face head (PC_face)",
          "PC_face_cal": "Face head, prior-corrected (PC_face_cal)", "PC_face_flip": "Face head + flip data (PC_face_flip)", "OF_face": "Oracle face (privileged): simulated landing face, learned pose and p(loss) (OF_face)", "OM_face": "Oracle mode (privileged): simulated landing face and loss flag, learned pose (OM_face)", "T1a": "T1 simulator teacher (privileged; partial: 42 of 72 trials)"}
    for t in ("Full54", "Bcomb2_all", "Bfinal", "PC_term", "PC_face", "PC_face_cal", "PC_face_flip", "OF_face", "OM_face", "T1a"):
        if t in S:
            c = lambda k: f"{S[t][k]['success']}/{S[t][k]['n']}" if k in S[t] else "–"; L.append(f"| {NM[t]} | {c('reorient')} | {c('reposition')} | {c('repose')} | {c('all')} | {S[t]['all']['lost']} |")
    L += ["", "| Pair (A vs B) | Common | A | B | A only / B only | Sign test p | Difference, 95 % root bootstrap |", "|---|---|---|---|---|---|---|"]
    for k, x in T["paired"].items():
        if x:
            L.append(f"| {k.replace(':', ' vs ')} | {x['n']} | {x['a']} | {x['b']} | {x['a_only']} / {x['b_only']} | {x['sign_p']:.3f} | {x['diff_pp']:+.1f} pp [{x['ci95_pp'][0]:+.1f}, {x['ci95_pp'][1]:+.1f}] |")
    return "\n".join(L) + "\n" + sec_pool()


def sec_pool():
    rows = []
    for tag, nm in (("PC_face", "Face head, standard pool"), ("PC_face_rm", "Face head + multi-scale refinement candidates"), ("OM_face", "Oracle mode, standard pool"), ("OM_face_rm", "Oracle mode + multi-scale refinement candidates"), ("T1a", "T1 teacher (privileged; refinement candidates + hinge cost)")):
        rs = [json.loads(Path(f).read_text()) for f in sorted(glob.glob(f"results/phase_5_5/eval/dev55/repose/{tag}/root_*.json")) if Path(f).stem.split("_")[-1].isdigit()]
        if not rs:
            continue
        fl = [r for r in rs if not r["success"] and not r["lost"]]; pos = [((r.get("final") or {}).get("pos_cm")) for r in fl]; pos = [x for x in pos if x is not None]
        rows.append(f"| {nm} ({tag}) | {sum(r['success'] for r in rs)}/{len(rs)} | {sum(r['lost'] for r in rs)} | {sum(bool(r.get('goal_face_reached')) for r in rs)} | {len(fl)} | {f(float(np.median(pos)) if pos else None)} cm |")
    if not rows:
        return ""
    return "\n".join(["", "**Repose: candidate pool vs prediction** (Dev55 repose, 24 roots; same protocol; `--refine-multi` adds the T1 teacher's multi-scale refinement slides and finer yaw arcs).", "", "| Arm | Success | Physical losses | Goal face reached | Non-lost failures | Their final position error, median |", "|---|---|---|---|---|---|"] + rows) + "\n"


def sec_flipclf():
    F = J(A / "flipclf.json")
    if not F:
        return "Pending.\n"
    L = [f"scripts/v55b/flipclf55b.py: gradient-boosted trees (class-balanced) on the same planning-consistent inputs; {F['n_train']} training candidates ({F['n_train_flip']} face changes), {F['n_val']} held-out ({F['n_val_flip']} face changes). Body label = landing face in the block frame (what the face head predicts); relative label = stays down / top goes down / the lateral face pointing forward, left, back or right of the candidate frame at decision time (one-to-one with body faces). Held-out relative-class counts (stay, top, +x, +y, −x, −y): {F['rel_counts_val']}.", "",
         "| Classifier | Held-out face changes: landing face right | Median P(true face) | Face-change AUROC | Non-changes predicted to stay |", "|---|---|---|---|---|"]
    P = J(A / "pcan_pc_face.json")
    if P:
        L.append(f"| MLP face head (pc_face) | {100 * P['face']['argmax_face_right']:.0f} % | {f(P['face']['p_true_face_med'], 3)} | {f(P['flip_auroc'], 2)} | – |")
    for r in F["results"]:
        L.append(f"| {r['name']} | {100 * r['flip_face_right']:.0f} % | {f(r['flip_p_true_med'], 3)} | {f(r['flip_auroc'], 2)} | {100 * r['nonflip_face_right']:.0f} % |")
    if "body_direction_right_given_flip" in F:
        hr = [r for r in F["results"] if "direction_right_given_flip" in r]
        L += ["", f"Given that a face change happens (classifiers trained on face changes only): landing face right {100 * F['body_direction_right_given_flip']:.0f} % with the body label, {100 * hr[0]['direction_right_given_flip']:.0f} % with the relative label; always predicting the most frequent relative direction: {100 * F['rel_majority_direction_given_flip']:.0f} %." if hr else ""]
    return "\n".join(L) + "\n"


def sec_grid():
    Pool = J(A / "grid_pool.json"); cells = sorted([J(p) for p in glob.glob("results/phase_5_5b/models/grid/*/metrics.json")], key=lambda x: (x["args"]["n"], x["f"], x["g"], x.get("seed", 0)))
    if not cells:
        return "Pending (data collection and training; plan: PLAN_55b_DATA.md).\n"
    L = []
    if Pool:
        pl = Pool["pool"]; L += [f"Training pool (training-range decision groups only): {pl['n']} candidates in {pl['groups']} groups — face change {pl['face']}, refinement {pl['refine']}, other {pl['other']}. By source: " + "; ".join(f"{k} {v['n']} (face change {v['face']}, refinement {v['refine']})" for k, v in pl["by_source"].items()) + "."]
        for k in ("edge_val", "refine_val"):
            if k in Pool:
                L.append(f"Held-out {k}: {Pool[k]['n']} candidates in {Pool[k]['groups']} groups (face change {Pool[k]['face']}, refinement {Pool[k]['refine']}).")
        L.append("")
    L += ["Each cell: N candidates drawn without replacement at the listed shares, planning-consistent face head (ensemble of 3, 6 000 steps), uniform sampling; one seed. Natural = Dev55 / ValPred55 held-out groups (4.4 % face changes); edge = held-out edge-state groups; refine = held-out refinement-state groups.", "",
          "| Face change / refinement / other | N | Natural: face-change AP / AUROC | Natural: recall / precision | Natural: landing face right | Natural: refinement / other / face-change error (median) | Natural: top-1 / regret | Edge: AP / recall / face right | Refine set: refinement / other error |", "|---|---|---|---|---|---|---|---|---|"]
    for c in cells:
        nat = c["natural"]; d = nat["detect"]; e = (c.get("edge_val") or {}).get("detect") or {}; rv = c.get("refine_val") or {}; pc = lambda x: "–" if x is None else f"{100 * x:.0f} %"
        sh = f" (short: {c['shortfall']})" if c.get("shortfall") else ""
        L.append(f"| {100 * c['f']:.0f} / {100 * c['g']:.0f} / {100 * (1 - c['f'] - c['g']):.0f} %{sh} | {c['n']} | {f(d['ap'], 2)} / {f(d['auroc'], 2)} | {pc(d['recall'])} / {pc(d['precision'])} | {pc(d['face_right'])} | {f(nat['refine']['rot_med'])}° / {f(nat['other']['rot_med'])}° / {f(nat['face']['rot_med'])}° | {100 * nat['top1_recall']:.0f} % / {f(nat['regret_mean'])} | {f(e.get('ap'), 2)} / {pc(e.get('recall'))} / {pc(e.get('face_right'))} | {f((rv.get('refine') or {}).get('rot_med'))}° / {f((rv.get('other') or {}).get('rot_med'))}° |")
    return "\n".join(L) + "\n"


def md_body(p):
    """A generated analysis table without its own top-level title (or 'Pending.')."""
    if not Path(p).exists():
        return "Pending.\n"
    return "\n".join(l for l in Path(p).read_text().splitlines() if not l.startswith("# ")).strip("\n").replace("\n## ", "\n### ") + "\n"


def main():
    now = time.strftime("%Y-%m-%d %H:%M %Z"); head = Path("results/phase_5_5b/analysis/summary_head.md").read_text() if Path("results/phase_5_5b/analysis/summary_head.md").exists() else "Status: running."
    doc = f"""# Phase 5.5b results: why world-model predictions are large

Updated: {now}. {head}

Generated by scripts/v55b/res55b.py from results/phase_5_5b/analysis and results/phase_5_5b/models.

## 1. Labels, frames and train / planning input consistency (H1, H3, H4)

{sec_audit_tokens()}
## 2. Physical predictability (H2)

{sec_predictability()}
## 3. Progressive overfit (H5)

Planning-consistent models (scripts/v55b/pc55b.py) trained on the first N training decision groups; errors on the TRAINING candidates.

{sec_overfit()}
## 4. Observability and distribution shift (H6, H7)

{sec_obs()}
## 5. Planning-consistent outcome models: held-out prediction

{sec_heldout()}
## 6. Closed loop (Dev55)

{sec_closed_loop()}
## 7. Landing-face classification: label representation and learner

{sec_flipclf()}
## 8. Landing-face data scaling

{Path('results/phase_5_5b/analysis/flipscale.md').read_text() if Path('results/phase_5_5b/analysis/flipscale.md').exists() else 'Pending.'}
## 9. Training-data composition: face-change share × refinement share

{sec_grid()}
## 10. Face-change share sweep at N = 20 000: offline and closed loop (DECISIONS E20)

{md_body(A / "sweep20k.md")}
## 11. Attribution controls for the sweep (DECISIONS E23)

{md_body(A / "ctl55b.md")}
"""
    p = Path("docs/cross_effector_wm_5_5b/RESULTS_55b.md"); Path(str(p) + ".tmp").write_text(doc + "\n"); os.replace(str(p) + ".tmp", p); print(p, len(doc))


if __name__ == "__main__":
    main()
