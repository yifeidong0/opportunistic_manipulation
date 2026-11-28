"""Phase 5.4 quantitative figures (CLAUDE_INSTRUCTIONS_54 §16.5) from the measured records only -> results/phase_5_4/figures/*.png (+ captions.json).
  ablation      paired success / physical-loss differences vs Base54 on the 72 development trials (bootstrap 95 % interval; seeds pooled where run)
  waterfall     oracle-gap categories per controller (eval/waterfall54.json)
  flip          on-policy flip recall and AUROC per model (frozen on-policy set)
  calibration   reliability diagram of the predicted loss probability + risk-coverage curve (frozen on-policy set)
  predreal      predicted vs realised stage cost of every candidate (frozen on-policy set)
  confusion     settled support-face confusion on true face-change candidates (frozen on-policy set)
  coverage      2-D PCA of the state descriptor (reduced rotation vector + planar position) for play, DAgger and development decision states
  datasize      offline / on-policy error, regret and closed-loop success against training episodes (when the data-size models exist)
  python scripts/v54/figs54.py"""
import json
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path("results/phase_5_4/figures"); OUT.mkdir(parents=True, exist_ok=True); EV = Path("results/phase_5_4/eval"); PANEL = Path("results/phase_5_4/mpc/dev24c"); CAP = {}
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 150})
NAMES = {"Base54": "Base54 (5.2 recipe, balanced play)", "A2_term": "A2 settled-end head", "A2_term_win": "A2 head, scored at window", "A3_prim": "A3 primitive tokens", "A3_hybrid": "A3 hybrid tokens", "A3_hybrid_term": "A3 hybrid + settled head",
         "A4_full": "A4 contact geometry", "A5_shared": "A5 shared decoder", "A5_mix": "A5 mixture decoder", "A5_mix_cal": "A5 mixture + calibrated loss", "A5_dit": "A5 x0-DiT", "Base54_risk_spread": "A6 spread penalty", "Base54_risk_cvar": "A6 CVaR",
         "Base54_risk_mean": "A6 mean only", "Base54_risk_guard": "A6 guard", "A1_r1": "A1 DAgger round 1", "A1_r2": "A1 DAgger rounds 1-2", "A1_selected": "A1 selected only", "A1_random": "A1 selected + random", "A1_matchedcount": "A1 matched count",
         "Uniform54": "data: uniform play", "Graph54": "data: graph continuation", "F_mix_A1": "on-policy + mixture", "F_mix_hybrid_A1": "on-policy + mixture + hybrid", "F_hybrid_term_A1": "on-policy + hybrid + settled", "Full54": "Full54 (frozen stack)", "random": "random selection", "sim": "simulator selector (privileged)"}


def load(tag):
    out = {}
    for f in PANEL.glob(f"*/{tag}/root_*.json"):
        r = json.loads(f.read_text())
        if r.get("status") == "DONE":
            out[(r["task"], r["root"])] = r
    return out


def paired(tags, base, key):
    B = [load(t) for t in base]; d = []
    for i, t in enumerate(tags):
        A = load(t); b = B[min(i, len(B) - 1)]
        d += [(k, int(bool(A[k].get(key))) - int(bool(b[k].get(key)))) for k in set(A) & set(b)]
    if not d:
        return None
    keys = sorted({k for k, _ in d}); by = {k: [x for kk, x in d if kk == k] for k in keys}; rng = np.random.default_rng(0); bs = [np.mean([x for j in rng.choice(len(keys), len(keys)) for x in by[keys[j]]]) for _ in range(2000)]
    return 100 * np.mean([x for _, x in d]), 100 * np.percentile(bs, 2.5), 100 * np.percentile(bs, 97.5), len(d)


def fig_ablation():
    rows = [("A2_term", ["A2_term", "A2_term_s1", "A2_term_s2"]), ("A2_term_win", ["A2_term_win"]), ("A3_prim", ["A3_prim"]), ("A3_hybrid", ["A3_hybrid", "A3_hybrid_s1", "A3_hybrid_s2"]), ("A3_hybrid_term", ["A3_hybrid_term", "A3_hybrid_term_s1", "A3_hybrid_term_s2"]), ("A4_full", ["A4_full"]),
            ("A5_shared", ["A5_shared"]), ("A5_mix", ["A5_mix", "A5_mix_s1", "A5_mix_s2"]), ("A5_mix_cal", ["A5_mix_cal"]), ("A5_dit", ["A5_dit"]), ("Base54_risk_spread", ["Base54_risk_spread"]), ("Base54_risk_cvar", ["Base54_risk_cvar"]), ("A1_r2", ["A1_r2"]), ("A1_selected", ["A1_selected"]),
            ("A1_matchedcount", ["A1_matchedcount"]), ("Uniform54", ["Uniform54"]), ("Graph54", ["Graph54"]), ("F_mix_A1", ["F_mix_A1", "F_mix_A1_s1", "F_mix_A1_s2"]), ("F_hybrid_term_A1", ["F_hybrid_term_A1", "F_hybrid_term_A1_s1", "F_hybrid_term_A1_s2"])]
    base = ["Base54", "Base54_s1", "Base54_s2"]; R = []
    for name, tags in rows:
        tags = [t for t in tags if len(load(t)) == 72]                                         # complete panels only
        if tags:
            R.append((name, len(tags), paired(tags, base, "success"), paired(tags, base, "lost")))
    if not R:
        return
    fig, ax = plt.subplots(1, 2, figsize=(10, 0.36 * len(R) + 1.6), sharey=True); y = np.arange(len(R))[::-1]
    for k, (col, title) in enumerate(((2, "Δ task success vs Base54 (pp)"), (3, "Δ physical-loss rate vs Base54 (pp)"))):
        for yi, r in zip(y, R):
            m, lo, hi, n = r[col]; c = "#2b7bba" if k == 0 else "#c0392b"; ax[k].plot([lo, hi], [yi, yi], color=c, lw=2); ax[k].plot(m, yi, "o", color=c, ms=5)
        ax[k].axvline(0, color="0.4", lw=0.8); ax[k].set_title(title, fontsize=10)
    ax[0].set_yticks(y); ax[0].set_yticklabels([f"{NAMES.get(r[0], r[0])} ({r[1]} seed{'s' if r[1] > 1 else ''})" for r in R]); fig.tight_layout(); fig.savefig(OUT / "ablation.png"); plt.close(fig)
    CAP["ablation.png"] = "Paired effect of each component against Base54 on the 72 development trials (24 roots × 3 tasks). Dot: mean paired difference; bar: 95 % cluster-bootstrap interval over (task, root); seeds pooled where three training seeds were run (variant seed i vs Base54 seed i)."


def fig_waterfall():
    for fname, out, what in (("waterfall54.json", "waterfall.png", "72 development trials (one training seed)"), ("waterfall54_confirm.json", "waterfall_confirm.png", "288 sealed confirmation trials (96 roots × 3 tasks)")):
        f = EV / fname
        if f.exists():
            _waterfall(json.loads(f.read_text()), out, what)


def _waterfall(W, out, what):
    cats = [("success", "success", "#2e8b57"), ("ranking gap: refinement (goal face reached, error above threshold)", "precision miss", "#f0ad4e"), ("ranking gap: physical loss", "physical loss", "#c0392b"), ("ranking gap: goal face not reached", "wrong face", "#8e44ad"), ("beyond fixed pool: full-pool simulator selector succeeds", "fixed-pool coverage", "#7f8c8d"), ("beyond the one-step simulator selector (both pools fail)", "beyond one-step selector", "#34495e")]
    tags = list(W); fig, ax = plt.subplots(figsize=(8, 0.45 * len(tags) + 1.4)); left = np.zeros(len(tags))
    for key, lab, col in cats:
        v = np.array([W[t]["all"].get(key, 0) for t in tags]); ax.barh(range(len(tags)), v, left=left, color=col, label=lab); left += v
    ax.set_yticks(range(len(tags))); ax.set_yticklabels([NAMES.get(t, t) for t in tags]); ax.invert_yaxis(); ax.set_xlabel("trials"); ax.legend(ncol=3, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.18)); fig.tight_layout(); fig.savefig(OUT / out); plt.close(fig)
    CAP[out] = f"Oracle-gap waterfall on the {what}: each learned-controller trial (fixed pool) is classified against the privileged simulator selectors on the same trial (counts)."


def onpol(tag):
    f = EV / f"onpol_base54__{tag}_rows.npz"
    return json.loads(str(np.load(f)["rows"])) if f.exists() else None


def fig_flip():
    tags = ["Base54", "A2_term", "A3_hybrid_term", "A4_full", "A5_shared", "A5_mix", "A1_r2", "F_hybrid_term_A1", "F_mix_A1"]; R = []
    for t in tags:
        f = EV / f"onpol_base54__{t}.json"
        if f.exists():
            fl = json.loads(f.read_text()).get("flip") or {}; R.append((t, fl.get("recall") or 0, fl.get("auroc") or 0.5, fl.get("n_true")))
    if not R:
        return
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.6)); x = np.arange(len(R))
    ax[0].bar(x, [r[1] for r in R], color="#2b7bba"); ax[0].set_ylabel("flip recall"); ax[1].bar(x, [r[2] for r in R], color="#16a085"); ax[1].axhline(0.5, color="0.5", lw=0.8); ax[1].set_ylabel("flip AUROC"); ax[1].set_ylim(0.4, 1.0)
    for a in ax:
        a.set_xticks(x); a.set_xticklabels([NAMES.get(r[0], r[0]) for r in R], rotation=40, ha="right", fontsize=8)
    fig.tight_layout(); fig.savefig(OUT / "flip.png"); plt.close(fig)
    CAP["flip.png"] = f"On-policy flip detection on the frozen development candidate sets ({R[0][3]} face-change candidates among 4,321 candidates in 460 decisions; one training seed per model). Left: fraction of true settled face changes the model predicts; right: AUROC of the model's face-change score."


def fig_calibration():
    tags = [t for t in ("Base54", "A5_mix", "F_mix_A1") if onpol(t)]
    if not tags:
        return
    fig, ax = plt.subplots(1, 2, figsize=(10, 4)); bins = np.array([0, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0])
    for t in tags:
        rows = onpol(t); p = np.array([r["lost_p"] for r in rows]); y = np.array([r["lost_t"] for r in rows]); xs = []; ys = []
        for a, b in zip(bins[:-1], bins[1:]):
            m = (p >= a) & (p < b)
            if m.sum() >= 10:
                xs.append(p[m].mean()); ys.append(y[m].mean())
        ax[0].plot(xs, ys, "o-", label=NAMES.get(t, t)); o = np.argsort(-p); cov = np.arange(1, len(p) + 1) / len(p); risk = np.cumsum(y[o][::-1])[::-1] / np.arange(len(p), 0, -1)
        keep = np.argsort(p); risk_k = np.cumsum(y[keep]) / np.arange(1, len(p) + 1); ax[1].plot(np.arange(1, len(p) + 1) / len(p), risk_k, label=NAMES.get(t, t))
    ax[0].plot([0, 0.3], [0, 0.3], color="0.5", lw=0.8, ls="--"); ax[0].set_xlabel("predicted loss probability (bin mean)"); ax[0].set_ylabel("observed physical-loss rate"); ax[0].set_xscale("symlog", linthresh=0.01); ax[0].legend(fontsize=8)
    ax[1].set_xlabel("coverage (fraction of candidates kept, lowest predicted risk first)"); ax[1].set_ylabel("physical-loss rate among kept"); ax[1].legend(fontsize=8); fig.tight_layout(); fig.savefig(OUT / "calibration.png"); plt.close(fig)
    CAP["calibration.png"] = "Loss-probability calibration (left; bins with ≥ 10 candidates) and risk–coverage (right) on the frozen development on-policy set (4,321 candidates; true physical-loss rate 2.5 %; one training seed per model)."


def fig_predreal():
    tags = [t for t in ("Base54", "F_mix_A1") if onpol(t) and onpol(t)[0].get("Jp") is not None]
    if not tags:
        return
    fig, ax = plt.subplots(1, len(tags), figsize=(5 * len(tags), 4.2), squeeze=False)
    for a, t in zip(ax[0], tags):
        rows = [r for r in onpol(t) if r.get("Jp") is not None and r.get("Jt") is not None]; jp = np.clip([r["Jp"] for r in rows], 0, 250); jt = np.clip([r["Jt"] for r in rows], 0, 250); col = ["#c0392b" if r["face"] else "#2b7bba" for r in rows]
        a.scatter(jt, jp, s=3, c=col, alpha=0.4); a.plot([0, 250], [0, 250], color="0.4", lw=0.8); a.set_xlabel("realised stage cost (simulated)"); a.set_ylabel("predicted stage cost"); a.set_title(NAMES.get(t, t), fontsize=10)
    fig.tight_layout(); fig.savefig(OUT / "predreal.png"); plt.close(fig)
    CAP["predreal.png"] = "Predicted vs realised stage cost of every candidate on the frozen development on-policy set (red: candidates whose simulated settled end changes the support face; costs clipped at 250; one training seed)."


def fig_confusion():
    tags = [t for t in ("Base54", "F_mix_A1") if onpol(t) and onpol(t)[0].get("face_true")]
    if not tags:
        return
    faces = ["+c0", "-c0", "+c1", "-c1", "+c2", "-c2"]; fig, ax = plt.subplots(1, len(tags), figsize=(4.6 * len(tags), 4), squeeze=False)
    for a, t in zip(ax[0], tags):
        rows = [r for r in onpol(t) if r["face"]]; M = np.zeros((6, 6))
        for r in rows:
            if r["face_true"] in faces and r["face_pred"] in faces:
                M[faces.index(r["face_true"]), faces.index(r["face_pred"])] += 1
        a.imshow(M, cmap="Blues"); a.set_xticks(range(6)); a.set_yticks(range(6)); a.set_xticklabels(faces); a.set_yticklabels(faces); a.set_xlabel("predicted settled face"); a.set_ylabel("true settled face"); a.set_title(f"{NAMES.get(t, t)} (n = {len(rows)})", fontsize=9)
        for i in range(6):
            for j in range(6):
                if M[i, j]:
                    a.text(j, i, int(M[i, j]), ha="center", va="center", fontsize=8, color="white" if M[i, j] > M.max() / 2 else "black")
    fig.tight_layout(); fig.savefig(OUT / "confusion.png"); plt.close(fig)
    CAP["confusion.png"] = "Settled support-face confusion on the true face-change candidates of the frozen development on-policy set (body-frame faces; counts; one training seed)."


def fig_coverage():
    pts = {}
    for name, dirs in (("play (Balanced54 s0–2)", sorted(Path("results/phase_5_4/runs/main").glob("Balanced54_s*"))), ("DAgger decision states (training roots)", sorted(Path("results/phase_5_4/onpol").glob("train_r*/*"))), ("MPC decision states (development, Base54)", sorted(Path("results/phase_5_4/onpol/dev").glob("*")))):
        P = []
        for d in dirs:
            f = d / "registry" / "state.jsonl"
            if f.exists():
                for line in f.read_text().splitlines():
                    if line.strip().endswith("}"):
                        x = json.loads(line).get("phi_raw") or {}
                        if x.get("rotvec_red") is not None and x.get("p") is not None:
                            P.append(list(np.asarray(x["rotvec_red"], float)) + list(np.asarray(x["p"], float)[:2] * 10))
        if P:
            pts[name] = np.array(P)
    if len(pts) < 2:
        return
    allp = np.concatenate(list(pts.values())); mu = allp.mean(0); U, S, Vt = np.linalg.svd(allp - mu, full_matrices=False); fig, ax = plt.subplots(figsize=(6.5, 5))
    for (name, P), col in zip(pts.items(), ("#bbbbbb", "#2b7bba", "#c0392b")):
        Z = (P - mu) @ Vt[:2].T; ax.scatter(Z[:, 0], Z[:, 1], s=4 if col == "#bbbbbb" else 7, c=col, alpha=0.5 if col == "#bbbbbb" else 0.8, label=f"{name} (n = {len(P)})")
    ax.set_xlabel("PC 1"); ax.set_ylabel("PC 2"); ax.legend(fontsize=8, loc="best"); fig.tight_layout(); fig.savefig(OUT / "coverage.png"); plt.close(fig)
    CAP["coverage.png"] = "State coverage: first two principal components of the state descriptor (reduced rotation vector, planar position × 10) for play states, DAgger decision states on training roots, and the Base54 development decision states (counts in the legend)."


def fig_datasize():
    ms = [("DS_f0125", 0.125), ("DS_f025", 0.25), ("DS_f05", 0.5), ("Base54", 1.0)]; mf = [("DSF_f0125", 0.125), ("DSF_f025", 0.25), ("DSF_f05", 0.5), ("F_mix_A1", 1.0)]
    def series(lst):
        out = []
        for t, fr in lst:
            c = Path(f"results/phase_5_4/wm/models/{t}/coverage.json"); o = EV / f"onpol_base54__{t}.json"; s = EV / f"sealed_term__{t}.json"; P = load(t)
            if c.exists() and o.exists() and len(P) == 72:
                cc = json.loads(c.read_text()); oo = json.loads(o.read_text()); ss = json.loads(s.read_text()) if s.exists() else {}
                out.append(dict(tag=t, frac=fr, n=cc["train_episodes"], ticks=cc.get("train_ticks"), groups=cc.get("train_groups"), onpol_face=oo["face"]["rot"], onpol_all=oo["all"]["rot"], regret=oo["rank"]["regret"], sealed=ss.get("rot_all"), success=sum(r["success"] for r in P.values())))
        return out
    A = series(ms); F = series(mf)
    if len(A) < 2:
        return
    fig, ax = plt.subplots(1, 4, figsize=(15, 3.4))
    for S_, lab, col in ((A, "Base54 recipe on balanced play", "#2b7bba"), (F, "mixture on play + on-policy data", "#c0392b")):
        if len(S_) < 2:
            continue
        x = [s["n"] for s in S_]
        for a, key, yl in zip(ax, ("sealed", "onpol_face", "regret", "success"), ("sealed settled rot err, all (°)", "on-policy face-change err (°)", "on-policy top-1 regret", "dev success (of 72)")):
            a.plot(x, [s[key] for s in S_], "o-", color=col, label=lab); a.set_xscale("log"); a.set_xlabel("training episodes"); a.set_ylabel(yl)
    ax[0].legend(fontsize=7); fig.tight_layout(); fig.savefig(OUT / "datasize.png"); plt.close(fig); json.dump(dict(base=A, full=F), open(EV / "datasize54.json", "w"), indent=1)
    CAP["datasize.png"] = "Data-size curves (nested, lineage- and stratum-preserving subsets at 0.125 / 0.25 / 0.5 / 1.0 of the training episodes; one training seed per point): sealed settled-end error, on-policy face-change error, on-policy regret, and development closed-loop success (72 trials)."


if __name__ == "__main__":
    for fn in (fig_ablation, fig_waterfall, fig_flip, fig_calibration, fig_predreal, fig_confusion, fig_coverage, fig_datasize):
        try:
            fn(); print("ok", fn.__name__)
        except Exception as e:
            print("FAILED", fn.__name__, type(e).__name__, e)
    (OUT / "captions.json").write_text(json.dumps(CAP, indent=1))
