"""Matplotlib figures from metrics.json (real logged runs only). Writes PNG + SVG into artifacts/opportunistic-play/assets/figures."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from opportunistic_play.contacts.extract import MODES, PAIRS

C = dict(jaw="#2a6f97", box="#c0392b", apple="#2e8b57", neutral="#6c757d", teacher="#8e44ad", random="#b0b0b0", step="#d35400")
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 130})


def _save(fig, out: Path, name: str):
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / f"{name}.png", bbox_inches="tight"); fig.savefig(out / f"{name}.svg", bbox_inches="tight"); plt.close(fig)
    return f"assets/figures/{name}.png"


def fig_occupancy(M, out):
    """Archive occupancy curves (distinct coverage bins vs play ticks) for every collected condition + the random-walk baseline."""
    fig, ax = plt.subplots(1, 3, figsize=(12, 3.2))
    for stage, S in M["stages"].items():
        if S.get("status") != "done":
            continue
        for name, pm in S["play"].items():
            if pm.get("status") not in ("done", "partial") or "occupancy_curve" not in pm:
                continue
            h = np.array(pm["occupancy_curve"]); eff = name.split("_")[0]
            ls = "--" if "step" in name and "no_step" not in name else "-"
            col = C["teacher"] if "teacher" in name else C.get(eff, C["neutral"])
            lab = f"{stage} {name}"
            ax[0].plot(h[:, 0], h[:, 1], ls, color=col, label=lab, lw=1.3)
            ax[1].plot(h[:, 0], h[:, 2], ls, color=col, lw=1.3)
            if h.shape[1] >= 5:
                ax[2].plot(h[:, 0], h[:, 4], ls, color=col, lw=1.3)
    rw = M.get("ablations", {}).get("A0_random_walk_jaw")
    if rw and "occupancy_curve" in rw:
        h = np.array(rw["occupancy_curve"]); ax[0].plot(h[:, 0], h[:, 1], ":", color=C["random"], label="A0 TCP random walk", lw=2); ax[1].plot(h[:, 0], h[:, 2], ":", color=C["random"], lw=2)
        if h.shape[1] >= 5:
            ax[2].plot(h[:, 0], h[:, 4], ":", color=C["random"], lw=2)
    ax[0].set_xlabel("play ticks (0.1 s)"); ax[0].set_ylabel("distinct (patch, pair, mode) bins"); ax[1].set_xlabel("play ticks"); ax[1].set_ylabel("distinct mode transitions")
    ax[2].set_xlabel("play ticks"); ax[2].set_ylabel("distinct cube orientation bins"); ax[2].set_title("object pose coverage")
    ax[0].legend(fontsize=6, ncol=2); ax[0].set_title("contact coverage"); ax[1].set_title("transition coverage")
    return _save(fig, out, "occupancy")


def fig_mode_transitions(M, out):
    """Robot-pair mode transition matrices for the Stage 2 effectors (inferred labels)."""
    S = M["stages"].get("s2", {}); S1 = M["stages"].get("s1", {})
    conds = []
    if S1.get("status") == "done" and "jaw_no_step" in S1.get("play", {}):
        conds.append(("jaw", S1["play"]["jaw_no_step"]))
    for e in ("box", "apple"):
        if S.get("status") == "done" and f"{e}_no_step" in S.get("play", {}):
            conds.append((e, S["play"][f"{e}_no_step"]))
    if not conds:
        return None
    fig, axs = plt.subplots(1, len(conds), figsize=(3.3 * len(conds), 3.2), squeeze=False)
    for ax, (e, pm) in zip(axs[0], conds):
        T = np.zeros((8, 8))
        for k, v in pm.get("transitions", {}).items():
            pr, m0, m1 = k.split("|")
            if pr == "robot":
                T[MODES.index(m0), MODES.index(m1)] += v
        ax.imshow(np.log1p(T), cmap="Blues"); ax.set_xticks(range(8)); ax.set_yticks(range(8)); ax.set_xticklabels(MODES, rotation=90, fontsize=7); ax.set_yticklabels(MODES, fontsize=7)
        ax.set_title(f"{e}: robot–cube mode transitions\n(log count, inferred labels)", fontsize=8)
    return _save(fig, out, "mode_transitions")


def fig_patch_coverage(M, out):
    """Cube-surface patch coverage (robot contacts) per effector as 6 unfolded faces."""
    rows = []
    for stage in ("s1", "s2"):
        S = M["stages"].get(stage, {})
        for name, pm in S.get("play", {}).items() if S.get("status") == "done" else []:
            if "patch_pair_counts" in pm and name in ("jaw_no_step", "box_no_step", "apple_no_step"):
                rows.append((name.split("_")[0], pm))
    if not rows:
        return None
    rows = rows[:3]
    fig, axs = plt.subplots(1, len(rows), figsize=(3.4 * len(rows), 2.6), squeeze=False)
    faces = ["+x red", "-x orange", "+y blue", "-y green", "+z white", "-z yellow"]
    for ax, (e, pm) in zip(axs[0], rows):
        cnt = np.zeros(54)
        for k, v in pm["patch_pair_counts"].items():
            p, pr = k.split("|")
            if pr == "robot":
                cnt[int(p)] += v
        img = np.zeros((3, 18))
        for f in range(6):
            img[:, 3 * f:3 * f + 3] = cnt[9 * f:9 * f + 9].reshape(3, 3)
        ax.imshow(np.log1p(img), cmap="Oranges", aspect="equal"); ax.set_yticks([]); ax.set_xticks([3 * f + 1 for f in range(6)]); ax.set_xticklabels(faces, fontsize=6, rotation=30)
        for f in range(1, 6):
            ax.axvline(3 * f - 0.5, color="k", lw=0.6)
        ax.set_title(f"{e}: robot-contact events per patch (log)", fontsize=8)
    return _save(fig, out, "patch_coverage")


def fig_wm_errors(M, out):
    """Held-out rollout rotation error vs horizon for every trained model (vs persistence)."""
    fig, ax = plt.subplots(figsize=(5.2, 3.2)); any_ = False
    for stage, S in M["stages"].items():
        if S.get("status") != "done":
            continue
        for name, wm in S["wm"].items():
            if wm.get("status") != "done" or not wm.get("heldout"):
                continue
            o = wm["heldout"]["overall"]; hs = sorted({int(k.split("h")[1]) for k in o if k.startswith("rot_deg")})
            ax.plot(hs, [o[f"rot_deg_h{h}"]["mean"] for h in hs], "o-", label=f"{stage}/{name}", lw=1.2, ms=3); any_ = True
            if wm.get("persistence"):
                ax.plot(hs, [wm["persistence"][f"rot_deg_h{h}"] for h in hs], ":", color=C["random"], lw=1)
    if not any_:
        plt.close(fig); return None
    ax.plot([], [], ":", color=C["random"], label="persistence (no motion)")
    ax.set_xlabel("open-loop horizon (ticks of 0.1 s)"); ax.set_ylabel("mean rotation error (deg)"); ax.legend(fontsize=6); ax.set_title("world-model error on held-out real trajectories")
    return _save(fig, out, "wm_errors")


def fig_success(M, out):
    """SR@30 with Wilson 95 % CI per evaluated condition, grouped by goal class."""
    rows = []
    for stage, S in M["stages"].items():
        if S.get("status") != "done":
            continue
        for name, ev in S["eval"].items():
            if ev.get("status") == "done":
                rows.append((f"{stage}/{name}", ev["summary"]))
    if not rows:
        return None
    fig, ax = plt.subplots(figsize=(max(5, 0.55 * len(rows) + 2), 3.4))
    x = np.arange(len(rows)); w = 0.2
    for j, gc in enumerate(["yaw90", "yaw180", "flip90"]):
        p = [r[1]["by_goal"][gc]["sr30"] for r in rows]; lo = [r[1]["by_goal"][gc]["sr30_ci"][0] for r in rows]; hi = [r[1]["by_goal"][gc]["sr30_ci"][1] for r in rows]
        ax.bar(x + (j - 1) * w, p, w, yerr=[np.array(p) - lo, np.array(hi) - p], capsize=2, label=gc, color=["#2a6f97", "#5fa8d3", "#c0392b"][j])
    ax.set_xticks(x); ax.set_xticklabels([r[0] for r in rows], rotation=35, ha="right", fontsize=7); ax.set_ylabel("SR@30° (Wilson 95 % CI)"); ax.set_ylim(0, 1.05); ax.legend(fontsize=7)
    ax.set_title("closed-loop success in the real simulator (n per bar = trials of that goal class)")
    return _save(fig, out, "success")


def fig_transfer(M, out):
    T = M.get("transfer", {}).get("tr")
    if not T:
        return None
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.2))
    arms = {}
    for name, cell in T.items():
        arm, n, s = name.rsplit("_", 2); n = int(n[1:])
        ev = cell["eval"]
        if ev.get("status") != "done":
            continue
        arms.setdefault(arm, []).append((n, ev["summary"]["overall"]["sr30"], ev["summary"]["overall"]["sr30_ci"], cell["wm"].get("heldout", {}).get("overall", {}).get("rot_deg_h5", {}).get("mean") if cell["wm"].get("status") == "done" else None))
    for arm, pts in arms.items():
        pts.sort(); n = [p[0] for p in pts]; sr = [p[1] for p in pts]; lo = [p[2][0] for p in pts]; hi = [p[2][1] for p in pts]
        ax[0].errorbar(n, sr, yerr=[np.array(sr) - lo, np.array(hi) - sr], fmt="o-", label=arm, capsize=2)
        e5 = [(p[0], p[3]) for p in pts if p[3] is not None]
        if e5:
            ax[1].plot([e[0] for e in e5], [e[1] for e in e5], "o-", label=arm)
    ax[0].set_xlabel("apple play ticks (new-effector interactions); source jaw = 10 000 ticks extra for pretrained arms"); ax[0].set_ylabel("apple SR@30° (30 trials)"); ax[0].legend(fontsize=7)
    ax[1].set_xlabel("apple play ticks"); ax[1].set_ylabel("held-out 5-step rotation error (deg)"); ax[1].legend(fontsize=7)
    ax[0].set_title("jaw → apple transfer: MPC success"); ax[1].set_title("jaw → apple transfer: world-model error")
    return _save(fig, out, "transfer")


def fig_error_traces(M, out):
    """Orientation error vs time for the Stage 1 jaw CEM trials (successes green, failures red)."""
    S = M["stages"].get("s1", {})
    ev = S.get("eval", {}).get("jaw_no_step_cem") if S.get("status") == "done" else None
    if not ev or ev.get("status") != "done":
        return None
    fig, axs = plt.subplots(1, 3, figsize=(9.5, 2.8), sharey=True)
    for ax, gc in zip(axs, ["yaw90", "yaw180", "flip90"]):
        for t in ev["trials"]:
            if t["goal_class"] == gc:
                ax.plot(np.arange(len(t["th_hist"])) * 0.1, t["th_hist"], color="#2e8b57" if t["success30"] else "#c0392b", alpha=0.7, lw=1)
        ax.axhline(30, color="k", ls=":", lw=0.8); ax.set_title(gc); ax.set_xlabel("time (s)")
    axs[0].set_ylabel("orientation error (deg)")
    return _save(fig, out, "error_traces_s1")


def fig_teacher_density(M, out):
    """Where the five DexCanvas human cube demonstrations touched the cube (kernel density per patch, unfolded faces) and, beside it,
    where the jaw actually touched it in teacher-guided vs plain play (robot-contact events per patch)."""
    try:
        from opportunistic_play.contacts.teacher_prior import TeacherPrior, import_dexcanvas
        tp = TeacherPrior(import_dexcanvas()); d = tp.patch_density(0.057)
    except Exception:
        return None
    S1 = M["stages"].get("s1", {}); panels = [("DexCanvas human contacts (density)", d, "Purples")]
    for name, lab in (("jaw_no_step", "jaw play, no teacher"), ("jaw_no_step_teacher", "jaw play, teacher prior")):
        pm = S1.get("play", {}).get(name) if S1.get("status") == "done" else None
        if pm and "patch_pair_counts" in pm:
            cnt = np.zeros(54)
            for k, v in pm["patch_pair_counts"].items():
                p_, pr = k.split("|")
                if pr == "robot":
                    cnt[int(p_)] += v
            panels.append((lab + " (robot-contact events, log)", np.log1p(cnt), "Oranges"))
    fig, axs = plt.subplots(1, len(panels), figsize=(3.6 * len(panels), 2.6), squeeze=False)
    faces = ["+x red", "-x orange", "+y blue", "-y green", "+z white", "-z yellow"]
    for ax, (title, vals, cmap) in zip(axs[0], panels):
        img = np.zeros((3, 18))
        for f in range(6):
            img[:, 3 * f:3 * f + 3] = vals[9 * f:9 * f + 9].reshape(3, 3)
        ax.imshow(img, cmap=cmap, aspect="equal"); ax.set_yticks([]); ax.set_xticks([3 * f + 1 for f in range(6)]); ax.set_xticklabels(faces, fontsize=6, rotation=30)
        for f in range(1, 6):
            ax.axvline(3 * f - 0.5, color="k", lw=0.6)
        ax.set_title(title, fontsize=8)
    return _save(fig, out, "teacher_density")


def fig_pose_coverage(M, out):
    """Object-pose coverage per condition: visited flat orientation bins (6 down faces x 24 yaw bins) and resting-state transitions (flips)."""
    rows = []
    for stage in ("s1", "s2", "s3"):
        S = M["stages"].get(stage, {})
        if S.get("status") != "done":
            continue
        for name, pm in S["play"].items():
            if pm.get("status") in ("done", "partial") and "pose_bins" in pm:
                rows.append((f"{stage} {name}", pm))
    a0 = M.get("ablations", {}).get("A0_random_walk_jaw")
    if a0 and "pose_bins" in a0:
        rows.append(("A0 random walk", a0))
    v1 = M.get("ablations", {}).get("v1_s1_jaw_no_step")
    if v1 and "pose_bins" in v1:
        rows.append(("v1 objective (contact bins only), jaw", v1))
    if not rows:
        return None
    rows = rows[:9]
    fig, axs = plt.subplots(len(rows), 2, figsize=(9, 1.5 * len(rows) + 0.6), squeeze=False, gridspec_kw=dict(width_ratios=[3, 1]))
    faces = ["+x red", "-x orange", "+y blue", "-y green", "+z white", "-z yellow"]
    for (lab, pm), (ax, ax2) in zip(rows, axs):
        img = np.zeros((6, 24)); fl = np.zeros((6, 6))
        for k, v in pm["pose_bins"].items():
            d, y, t = map(int, k.split("|"))
            if t == 0:
                img[d, y] += v
        for k, v in pm.get("flip_transitions", {}).items():
            a, b = map(int, k.split("|")); fl[a, b] += v
        ax.imshow(np.log1p(img), cmap="Greens", aspect="auto"); ax.set_yticks(range(6)); ax.set_yticklabels([f.split()[1] for f in faces], fontsize=7)
        ax.set_xticks([0, 6, 12, 18, 23]); ax.set_xticklabels(["-180", "-90", "0", "90", "180"], fontsize=7)
        cov = (img > 0).mean(); ax.set_title(f"{lab}: {100 * cov:.0f} % of 144 flat orientation bins visited, {pm.get('flips', 0)} flips", fontsize=8, loc="left")
        ax2.imshow(np.log1p(fl), cmap="Reds"); ax2.set_xticks(range(6)); ax2.set_yticks(range(6)); ax2.set_xticklabels([f.split()[0] for f in faces], fontsize=6, rotation=90)
        ax2.set_yticklabels([f.split()[0] for f in faces], fontsize=6); ax2.set_title("down face: from -> to (log)", fontsize=7)
    axs[-1][0].set_xlabel("yaw of the resting cube (deg); rows: face that is down"); fig.tight_layout()
    return _save(fig, out, "pose_coverage")


def fig_pred_vs_real(M, out):
    """Model exploitation check: per replanning step, the planner's predicted minimum orientation error over its horizon versus the real
    error reached within that horizon, pooled over all CEM trials of the Stage 1/2 cells that logged predictions."""
    import json as _json
    from opportunistic_play.common import RESULTS
    pts = {}
    for stage in ("s1", "s2", "s3"):
        S = M["stages"].get(stage, {})
        for name, ev in S.get("eval", {}).items() if S.get("status") == "done" else []:
            if ev.get("status") != "done" or "cem" not in name and "shared" not in name and "sep" not in name:
                continue
            f = RESULTS / stage / f"eval_{name}" / "eval.json"
            if not f.exists():
                continue
            e = _json.loads(f.read_text()); eff = name.split("_")[0]
            for t in e["trials"]:
                th, pr = np.asarray(t["th_hist"], float), np.asarray(t.get("th_pred", []), float)
                for k in range(0, min(len(pr), len(th) - 1), 2):
                    if np.isnan(pr[k]):
                        continue
                    real = th[k + 1:k + 16].min() if k + 1 < len(th) else th[-1]
                    pts.setdefault(eff, []).append((pr[k], real))
    if not pts:
        return None
    fig, ax = plt.subplots(figsize=(4.6, 4.2))
    for eff, v in pts.items():
        v = np.array(v); ax.scatter(v[:, 0], v[:, 1], s=6, alpha=0.35, color=C.get(eff, C["neutral"]), label=f"{eff} (n={len(v)})")
    ax.plot([0, 180], [0, 180], "k:", lw=1); ax.set_xlabel("predicted min orientation error over the 1.5 s horizon (deg)"); ax.set_ylabel("real min error reached in the next 1.5 s (deg)")
    ax.set_title("predicted vs real: points above the diagonal = optimistic model", fontsize=9); ax.legend(fontsize=7); ax.set_xlim(0, 185); ax.set_ylim(0, 185)
    return _save(fig, out, "pred_vs_real")


def make_all(metrics_path: Path, out: Path) -> dict:
    M = json.loads(Path(metrics_path).read_text()); made = {}
    for fn in (fig_occupancy, fig_mode_transitions, fig_patch_coverage, fig_wm_errors, fig_success, fig_transfer, fig_error_traces, fig_teacher_density, fig_pose_coverage, fig_pred_vs_real):
        try:
            r = fn(M, out)
            if r:
                made[fn.__name__[4:]] = r
        except Exception as ex:
            print("figure failed", fn.__name__, repr(ex)[:200])
    return made
