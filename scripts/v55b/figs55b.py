"""Phase 5.5b figures from verified analysis files only -> results/phase_5_5b/figures/*.png and captions.json.
  python3 scripts/v55b/figs55b.py"""
import json, os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

R = Path("results/phase_5_5b"); A = R / "analysis"; M = R / "models"; F = R / "figures"; F.mkdir(parents=True, exist_ok=True); CAP = {}
J = lambda p: json.loads(Path(p).read_text()) if Path(p).exists() else None
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 150})


def save(fig, name, cap):
    p = F / name; fig.savefig(str(p) + ".tmp.png", bbox_inches="tight"); os.replace(str(p) + ".tmp.png", p); plt.close(fig); CAP[name] = cap


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return (max(0.0, c - h), min(1.0, c + h))


def fig_heldout():
    W = J(A / "wmoff_pcval.json"); P = J(A / "pcan_pc_face.json")
    if not W:
        return
    rows = [("No motion (baseline)", W["results"]["no-motion"]), ("Full54 (Phase 5.4)", W["results"]["Full54"]), ("B-combined (Phase 5.5)", W["results"]["Bcomb2_all"]), ("B-final (Phase 5.5)", W["results"]["Bfinal"])]
    for m, lab in (("pc_term", "Planning-consistent, plain head"), ("pc_face", "Planning-consistent, face head")):
        x = J(M / m / "metrics.json")
        if x:
            rows.append((lab, x["val"]))
    cats = [("refine", "Refinement\n(true motion < 2 cm, < 10°)"), ("other", "Other motion"), ("face", "Face change")]
    fig, axs = plt.subplots(1, 3, figsize=(12, 3.8)); cols = ["#9a9a9a", "#c2603a", "#d9a441", "#b8862b", "#4f8fbf", "#2f6f9f"]
    for ax, (c, lab) in zip(axs, cats):
        v = [r[c]["rot_med"] for _, r in rows]; p9 = [r[c]["rot_p90"] for _, r in rows]; y = np.arange(len(rows))
        ax.barh(y, v, color=cols[:len(rows)]); ax.scatter(p9, y, marker="|", s=120, color="k", zorder=3)
        for yy, vv in zip(y, v):
            ax.text(vv + 1, yy, f"{vv:.1f}°", va="center", fontsize=8)
        if c == "face" and P:
            ov = P["face"]["oracle_face_rot_med"]; ax.scatter([ov], [y[-1] + 0.62], marker="*", s=140, color="#1b9e5a", zorder=4, clip_on=False); ax.text(ov + 3, y[-1] + 0.62, f"{ov:.1f}°: face head given the TRUE landing face", va="center", fontsize=7.5, color="#1b9e5a")
        ax.axvline(15, color="#888", ls=":", lw=1); ax.set_ylim(len(rows) + 0.2, -0.6); ax.set_yticks(y); ax.set_yticklabels([r[0] for r in rows] if c == "refine" else []); ax.set_title(lab, fontsize=10); ax.set_xlabel("settled-end rotation error, median (deg)")
    n = {c: rows[0][1][c].get("n", "") for c, _ in cats}
    save(fig, "heldout_errors.png", f"Held-out settled-end rotation error (median bar, p90 tick) on the same Dev55 / ValPred55 decision groups for every model; dotted line = 15° gate. Planning-consistent models are trained on the inputs the MPC builds at decision time. For face changes the face head's error with its own predicted landing face is ~89°, but given the true landing face it is {P['face']['oracle_face_rot_med']:.1f}° (green star): the error is which face, not the pose." if P else "Held-out errors.")


def fig_variants():
    S = J(A / "diag_T1rec_summary.json")
    if not S:
        return
    lab = dict(PP="planning\ninputs\n(as MPC queries)", PH="planning,\nhistory masked\n(as in training)", PR="planning,\nrealized\nactions", RP="planning,\nrealized state\n& tool pose", RR="realized\nstate & actions", RH="realized,\nhistory masked", TR="trainer's\nown tokens")
    vs = [v for v in ("PP", "PH", "PR", "RP", "RR", "RH", "TR") if f"Bcomb2_all|{v}" in S["variants"]]
    fig, ax = plt.subplots(figsize=(10, 3.6)); x = np.arange(len(vs)); w = 0.38
    for k, (c, col, nm) in enumerate((("refine", "#2f6f9f", "refinement"), ("other", "#d9a441", "other motion"))):
        v = [S["variants"][f"Bcomb2_all|{t}"][c]["rot_med"] for t in vs]; ax.bar(x + (k - 0.5) * w, v, w, color=col, label=nm)
        for xx, vv in zip(x, v):
            ax.text(xx + (k - 0.5) * w, vv + 0.2, f"{vv:.1f}", ha="center", fontsize=7)
    ax.set_xticks(x); ax.set_xticklabels([lab[t] for t in vs], fontsize=8); ax.set_ylabel("rotation error, median (deg)"); ax.legend(frameon=False, fontsize=8)
    save(fig, "input_variants.png", f"Same {S['n']} held-out candidates and the same B-combined model, queried with different input blocks: the planning-time inputs the MPC builds (left) versus the realized-trajectory inputs it was trained on (right). Swapping history masking, realized actions and realized state each removes part of the small-motion error.")


def fig_face():
    P = J(A / "pcan_pc_face.json"); Fc = J(A / "flipclf.json"); C = J(A / "ceiling.json")
    if not (P and Fc and C):
        return
    hr = next(r for r in Fc["results"] if "direction_right_given_flip" in r); flat = [r for r in Fc["results"] if r["name"] == "HGB, body-face label"][0]
    rows = [("MLP face head: landing face right\n(held-out face changes)", P["face"]["argmax_face_right"], "#2f6f9f"), ("Trees, flat 6-class", flat["flip_face_right"], "#7fa7c9"), ("Trees, P(change) x P(face | change)", hr["flip_face_right"], "#7fa7c9"),
            ("Trees trained on face changes only:\nlanding face right GIVEN a change", Fc["body_direction_right_given_flip"], "#1b9e5a"), ("Always the most frequent direction\n(given a change)", Fc["rel_majority_direction_given_flip"], "#9a9a9a"),
            ("Physical ceiling under <= 1 mm nudges\n(most frequent face of 17 runs)", C["by_cat"]["face"]["face_ceiling_mean"], "#555555")]
    fig, ax = plt.subplots(figsize=(8, 3.6)); y = np.arange(len(rows))
    ax.barh(y, [100 * r[1] for r in rows], color=[r[2] for r in rows])
    for yy, r in zip(y, rows):
        ax.text(100 * r[1] + 1, yy, f"{100 * r[1]:.0f} %", va="center", fontsize=8)
    ax.set_yticks(y); ax.set_yticklabels([r[0] for r in rows], fontsize=8); ax.invert_yaxis(); ax.set_xlim(0, 105); ax.set_xlabel("% of face-change candidates")
    save(fig, "face_change.png", f"Landing-face prediction on {Fc['n_val_flip']} held-out face changes. The learned models rarely put the landing face first (top three bars), although the face is predictable once a change is known to happen (green) and nearly determined physically (grey, 40 recorded face changes re-executed 17 times). The weak link is predicting WHETHER the block tips over.")


def fig_closed():
    T = J(A / "dev55_55b.json")
    if not T:
        return
    S = T["summary"]; names = {"Full54": "Full54 (Phase 5.4)", "Bcomb2_all": "B-combined (Phase 5.5)", "Bfinal": "B-final (Phase 5.5)", "PC_term": "Planning-consistent, plain", "PC_face": "Planning-consistent, face head", "PC_face_cal": "Face head, prior-corrected", "OF_face": "Oracle face (privileged):\nsim. face, learned pose + p(loss)", "OM_face": "Oracle mode (privileged):\nsim. face + loss, learned pose", "T1a": "T1 teacher (privileged;\npartial: 42 of 72 trials)"}
    tags = [t for t in names if t in S]; fig, ax = plt.subplots(figsize=(9, 0.5 * len(tags) + 1)); y = np.arange(len(tags))
    k = [S[t]["all"]["success"] for t in tags]; n = [S[t]["all"]["n"] for t in tags]; p = [100 * a / b for a, b in zip(k, n)]; lo = [100 * wilson(a, b)[0] for a, b in zip(k, n)]; hi = [100 * wilson(a, b)[1] for a, b in zip(k, n)]
    cols = ["#7a7a7a" if ("OM" in t or "OF" in t or t.startswith("T1")) else ("#2f6f9f" if t.startswith("PC") else "#d9a441") for t in tags]
    ax.barh(y, p, color=cols, xerr=[np.array(p) - lo, np.array(hi) - p], error_kw=dict(lw=1, capsize=3))
    for yy, a, b, pp in zip(y, k, n, hi):
        ax.text(pp + 1.5, yy, f"{a}/{b}", va="center", fontsize=8)
    ax.set_yticks(y); ax.set_yticklabels([names[t] for t in tags], fontsize=8); ax.invert_yaxis(); ax.set_xlim(0, 105); ax.set_xlabel("Dev55 success, % (Wilson 95 % interval, descriptive)")
    save(fig, "dev55_closed_loop.png", "Closed-loop success on the Dev55 development panel (same 72 roots and goals, full candidate pool, 24-decision protocol). Grey = privileged diagnostics that use the simulator. B-combined and B-final were developed on this panel in Phase 5.5, so they are not untouched baselines here.")


def fig_scaling():
    pts = []
    for nm, lab in (("pcan_curve_g415", "25 %"), ("pcan_curve_g830", "50 %"), ("pcan_pc_face", "100 %"), ("pcan_pc_face_flip", "100 % + flip data")):
        P = J(A / f"{nm}.json"); mm = {"pcan_curve_g415": "curve_g415", "pcan_curve_g830": "curve_g830", "pcan_pc_face": "pc_face", "pcan_pc_face_flip": "pc_face_flip"}[nm]; X = J(M / mm / "metrics.json")
        if P and X:
            pts.append((lab, X.get("n_train_flips") or X.get("n_flip_train"), P))
    if len(pts) < 2:
        return
    fig, axs = plt.subplots(1, 3, figsize=(11, 3.2)); x = np.arange(len(pts))
    for ax, (key, yl) in zip(axs, ((lambda P: P["flip_auroc"], "face-change AUROC"), (lambda P: P.get("flip_ap"), "face-change average precision"), (lambda P: 100 * P["face"]["argmax_face_right"], "landing face right (%)"))):
        v = [key(p[2]) for p in pts]; ax.plot(x, v, "o-", color="#2f6f9f")
        for xx, vv in zip(x, v):
            ax.text(xx, vv, f" {vv:.2f}" if vv is not None and vv < 2 else f" {vv:.0f}", fontsize=8)
        ax.set_xticks(x); ax.set_xticklabels([p[0] for p in pts], fontsize=8); ax.set_ylabel(yl)
    save(fig, "flip_scaling.png", "Held-out landing-face prediction of the planning-consistent face head versus training data: hash-random 25 % and 50 % of the training decision groups, all groups, and all groups plus the new face-change-rich groups (same held-out set).")


def fig_grid():
    import glob as _g
    cells = [J(p) for p in _g.glob(str(M / "grid" / "*" / "metrics.json"))]; cells = [c for c in cells if c and not c.get("seed") and c["args"]["n"] == 10000]
    if len(cells) < 2:
        return
    fs = sorted({c["f"] for c in cells}); gs = sorted({c["g"] for c in cells}); get = {(c["f"], c["g"]): c for c in cells}
    panels = [("natural face-change AP", lambda c: c["natural"]["detect"]["ap"], "{:.2f}", "viridis"), ("natural landing face right (%)", lambda c: 100 * (c["natural"]["detect"]["face_right"] or 0), "{:.0f}", "viridis"),
              ("edge-state face-change AP", lambda c: (c.get("edge_val") or {}).get("detect", {}).get("ap"), "{:.2f}", "viridis"), ("natural refinement error, median (deg)", lambda c: c["natural"]["refine"]["rot_med"], "{:.1f}", "viridis_r"),
              ("refine-set refinement error, median (deg)", lambda c: (c.get("refine_val") or {}).get("refine", {}).get("rot_med"), "{:.1f}", "viridis_r"), ("natural same-root top-1 recall (%)", lambda c: 100 * c["natural"]["top1_recall"], "{:.0f}", "viridis")]
    fig, axs = plt.subplots(2, 3, figsize=(13, 7))
    for ax, (title, fn, fmt, cm) in zip(axs.ravel(), panels):
        Z = np.full((len(gs), len(fs)), np.nan)
        for i, g in enumerate(gs):
            for j, f_ in enumerate(fs):
                c = get.get((f_, g)); v = fn(c) if c else None; Z[i, j] = np.nan if v is None else v
        im = ax.imshow(Z, cmap=cm, origin="lower", aspect="auto")
        for i in range(len(gs)):
            for j in range(len(fs)):
                if np.isfinite(Z[i, j]):
                    ax.text(j, i, fmt.format(Z[i, j]), ha="center", va="center", color="w" if (Z[i, j] - np.nanmin(Z)) < 0.5 * (np.nanmax(Z) - np.nanmin(Z) + 1e-9) else "k", fontsize=9)
        ax.set_xticks(range(len(fs))); ax.set_xticklabels([f"{100 * x:.0f} %" for x in fs]); ax.set_yticks(range(len(gs))); ax.set_yticklabels([f"{100 * x:.0f} %" for x in gs]); ax.set_xlabel("face-change share"); ax.set_ylabel("refinement share"); ax.set_title(title, fontsize=10)
    fig.tight_layout(); save(fig, "grid.png", f"Training-data composition grid: every cell is the same face head trained on {cells[0]['n']} candidates drawn at the given face-change and refinement shares (the rest: other primitives and losses), uniform sampling, one seed. Natural = Dev55 / ValPred55 held-out groups; edge = held-out edge-state groups; refine set = held-out refinement-state groups on all six faces.")


SWEEP = [("f00", 0), ("f03", 3), ("f10", 10), ("f25", 25), ("f50", 50)]
C_BLUE, C_ORANGE, C_GREEN, C_GREY = "#2f6f9f", "#c8691c", "#1b9e5a", "#8a8a8a"


def fig_sweep():
    """N = 20 000 face-share sweep: offline detection, non-face error and Dev55 closed loop against the face head + T1flip reference."""
    S = J(A / "sweep20k.json"); R = J(A / "pcan_pc_face_flip.json")
    if not S or len(S.get("offline", {})) < 5:
        return
    off = [S["offline"][f"{k}_gnat_n20k"] for k, _ in SWEEP]; x = np.arange(len(SWEEP)); xl = [f"{v} %" for _, v in SWEEP]
    fig, axs = plt.subplots(1, 3, figsize=(13.5, 3.9))
    ax = axs[0]
    ax.plot(x, [o["face_ap"] for o in off], "-o", color=C_BLUE, lw=2, ms=7, label="natural held-out set (4.4 % face changes)")
    ax.plot(x, [o["edge_val"]["face_ap"] for o in off], "-s", color=C_ORANGE, lw=2, ms=7, label="held-out edge-state set (15 % face changes)")
    if R:
        ax.axhline(R["flip_ap"], color=C_BLUE, ls="--", lw=1, label="reference: face head + T1flip data, natural set")
    ax.set_xticks(x); ax.set_xticklabels(xl); ax.set_xlabel("face-change share of the 20 000 training candidates"); ax.set_ylabel("face-change average precision"); ax.set_ylim(0, 0.5); ax.legend(frameon=False, fontsize=7, loc="upper left"); ax.set_title("(a) Detecting a face change", fontsize=10)
    ax = axs[1]
    ax.plot(x, [o["refine_rot_med"] for o in off], "-o", color=C_BLUE, lw=2, ms=7, label="refinement pushes / yaw arcs")
    ax.plot(x, [o["other_rot_med"] for o in off], "-s", color=C_ORANGE, lw=2, ms=7, label="other motions without face change")
    if R:
        ax.axhline(R["refine"]["rot_med"], color=C_BLUE, ls="--", lw=1, label="reference (face head + T1flip): refinement")
        ax.axhline(R["other"]["rot_med"], color=C_ORANGE, ls="--", lw=1, label="reference (face head + T1flip): other")
    ax.set_xticks(x); ax.set_xticklabels(xl); ax.set_xlabel("face-change share"); ax.set_ylabel("settled rotation error, median (deg)"); ax.set_ylim(0, 12); ax.legend(frameon=False, fontsize=7, loc="lower right"); ax.set_title("(b) Error on motions that keep the face (natural set)", fontsize=10)
    ax = axs[2]; d = S["dev55"]
    k = [d[f"S20_{c}"]["success"] for c, _ in SWEEP]; n = [d[f"S20_{c}"]["n"] for c, _ in SWEEP]; lo_hi = [wilson(a, b) for a, b in zip(k, n)]
    p = [100 * a / b for a, b in zip(k, n)]
    ax.errorbar(x, p, yerr=[[pp - 100 * l for pp, (l, h) in zip(p, lo_hi)], [100 * h - pp for pp, (l, h) in zip(p, lo_hi)]], fmt="-o", color=C_BLUE, lw=2, ms=7, capsize=3)
    for xx, a, b in zip(x, k, n):
        ax.text(xx + 0.08, 100 * a / b + 1.5, f"{a}/{b}", fontsize=7, color="#222")
    for (tag, lab), ls in zip((("PC_face_flip", "face head + T1flip data"), ("Bcomb2_all", "B-combined (Phase 5.5)"), ("PC_face", "face head, planning inputs")), ("--", "-.", ":")):
        if tag in d:
            v = 100 * d[tag]["success"] / d[tag]["n"]; ax.axhline(v, color=C_GREY, ls=ls, lw=1.2, label=f"reference: {lab} {d[tag]['success']}/{d[tag]['n']}")
    ax.legend(frameon=False, fontsize=7, loc="upper left")
    ax.set_xticks(x); ax.set_xticklabels(xl); ax.set_xlabel("face-change share"); ax.set_ylabel("Dev55 success (%), 95 % Wilson interval"); ax.set_ylim(0, 85); ax.set_title("(c) Closed-loop task success (72 trials each)", fontsize=10)
    fig.tight_layout()
    save(fig, "sweep20k.png", "Face-change share sweep at a fixed training size of 20 000 candidates (same face head, ensemble of 3, uniform sampling, one seed per cell). (a) Held-out face-change detection rises from 0 to 10 % and then levels off. (b) Error on motions that keep the support face grows slowly with the share. (c) Dev55 closed-loop success (24 reorientation, 24 reposition, 24 repose trials, same roots and goals for every arm) shows no trend with the share and stays below the face head trained on all 37 299 planning-distribution candidates with 25 % face-change batches (dashed). Dashed and dotted lines are reference models evaluated on the same sets.")


def fig_ctl():
    """Attribution controls (E23): Dev55 and placement-panel success with Wilson intervals for references, sweep cells and controls."""
    C = J(A / "ctl55b.json"); S = J(A / "sweep20k.json")
    if not C or not S:
        return
    pick = C.get("grid_pick")
    rows = [("B-combined (Phase 5.5 dynamics)", "Bcomb2_all", "PL_Bcomb2_all", C_GREY, "D"), ("Face head, planning inputs (PC_face)", "PC_face", "PL_pc_face", C_GREY, "D"),
            ("Face head + teacher face-change data (PC_face_flip)", "PC_face_flip", "PL_pc_face_flip", C_GREY, "D")]
    rows += [(f"Sweep N = 20 000, {v} % face changes (S20_{c})", f"S20_{c}", f"PL_S20_{c}", C_BLUE, "o") for c, v in SWEEP]
    rows += [("Reference recipe retrained, seed 1 (C_plan_s1)", "C_plan_s1", "PL_C_plan_s1", C_GREEN, "s"), ("Reference data, uniform batches (C_plan_u)", "C_plan_u", "PL_C_plan_u", C_GREEN, "s"),
             ("N = 20 000, 25 % face changes, planning remainder (S20p_f25)", "S20p_f25", "PL_S20p_f25", C_GREEN, "s"), ("All collected data, 90 206 candidates (C_all)", "C_all", "PL_C_all", C_GREEN, "s")]
    if pick:
        rows.append((f"Grid N = 10 000, chosen cell ({pick})", f"G10_{pick}", f"PL_G10_{pick}", C_GREEN, "^"))
    get = lambda key, tag: (C[key].get(tag) or S[key].get(tag))
    rows = [r for r in rows if get("dev55", r[1]) and get("dev55", r[1])["complete"]]
    if len(rows) < 6:
        return
    fig, axs = plt.subplots(1, 2, figsize=(12, 0.42 * len(rows) + 1.4), sharey=True); y = np.arange(len(rows))
    for ax, key, col, title in ((axs[0], "dev55", 1, "Dev55 (72 trials: reorientation, reposition, repose)"), (axs[1], "panel", 2, "Placement panel (48 same-face position + yaw goals)")):
        for yy, r in zip(y, rows):
            e = get(key, r[col])
            if not e or not e["complete"]:
                continue
            k, n = e["success"], e["n"]; l, h = wilson(k, n); p = 100 * k / n
            ax.errorbar([p], [yy], xerr=[[p - 100 * l], [100 * h - p]], fmt=r[4], color=r[3], ms=7, capsize=3, lw=1.5); ax.text(100 * h + 1.5, yy, f"{k}/{n}", fontsize=7, va="center", color="#222")
        ax.set_xlim(0, 85); ax.set_xlabel("success (%), 95 % Wilson interval"); ax.set_title(title, fontsize=10); ax.grid(axis="x", color="#e5e5e5", lw=0.6)
    axs[0].set_yticks(y); axs[0].set_yticklabels([r[0] for r in rows], fontsize=8); axs[0].invert_yaxis()
    fig.tight_layout()
    save(fig, "controls.png", "Closed-loop success of every face-head variant on the same trials: grey = references, blue = face-share sweep at N = 20 000, green = attribution controls (DECISIONS E23). Each model is one training seed (ensemble of 3); the seed-1 retrain of the PC_face_flip recipe shows how much retraining alone moves the result. Intervals are per-arm Wilson intervals; paired sign tests on matched trials are in RESULTS_55b.md, Section 11.")


if __name__ == "__main__":
    for f in (fig_heldout, fig_variants, fig_face, fig_closed, fig_scaling, fig_grid, fig_sweep, fig_ctl):
        f()
    p = F / "captions.json"; old = J(p) or {}; old.update(CAP); Path(str(p) + ".tmp").write_text(json.dumps(old, indent=1)); os.replace(str(p) + ".tmp", p); print(sorted(CAP))
