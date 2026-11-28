"""Phase 5.1 two-dimensional visualisation (CLAUDE_INSTRUCTIONS_51 §10): one frozen standardisation (desc51.continuous_vector), ONE deterministic
UMAP embedding fitted on the union of the matched runs' states with method labels hidden (seed 51), plus a PCA projection as the stable
reference; the same transform is applied to every collector. Panels: matched 2D coverage per collector coloured by support cell / contact
flags / stable flag / origin; density heatmaps; directed connectivity panels (executed transitions as arrows, resets as markers, never edges;
canonical-root-reachable nodes highlighted); coverage and connected-coverage growth curves; action / contact / duration histograms; an
embedding-distortion audit (Spearman correlation between original descriptor distances and 2D distances over a frozen pair sample).
-> <out>/embedding.npz (state_id -> umap xy, pca xy), <out>/*.png, <out>/viz.json
  PYTHONPATH=src python scripts/v51/viz51.py --metrics results/phase_5_1/analysis/confirm/metrics.json --out results/phase_5_1/analysis/confirm/figs"""
import argparse, json, sys
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import spearmanr

sys.path.insert(0, "src")
from opportunistic_play.phase51 import desc51 as D, graph51 as GR
from opportunistic_play.phase51.registry51 import Registry

ORDER = ["U51", "G0c51", "GR51", "M51", "Cov51", "Conn51", "Ours51", "Ours51-noDedup"]
LABEL = {"U51": "Uniform play", "G0c51": "Local graph continuation", "GR51": "Global graph reset", "M51": "Matched-sibling play (Phase 5)", "Cov51": "Coverage only", "Conn51": "Connectivity only", "Ours51": "Coverage + connectivity (ours)", "Ours51-noDedup": "Ours without dedup"}


def load(metrics):
    M = json.loads(Path(metrics).read_text()); runs = []
    for r in M["runs"]:
        reg = Registry(r["dir"], Path(r["dir"]).name); S = [s for s in reg.load("state") if s["tick"] <= M["budget"]]; T = [t for t in reg.load("transition") if t["tick_at_end"] <= M["budget"]]; Q = [q for q in reg.load("reset") if q["tick"] <= M["budget"]]; runs.append(dict(r, S=S, T=T, Q=Q))
    return M, runs


def embed(runs, out, seed=51):
    X = []; ids = []; arm_of = []
    for r in runs:
        for s in r["S"]:
            X.append(D.continuous_vector(s["phi_raw"])); ids.append(s["state_id"]); arm_of.append(r["arm"])
    X = np.stack(X); mu = X.mean(0); sd = X.std(0) + 1e-6; Z = (X - mu) / sd
    U, S_, Vt = np.linalg.svd(Z - Z.mean(0), full_matrices=False); pca = (Z - Z.mean(0)) @ Vt[:2].T
    try:
        import umap
        um = umap.UMAP(n_neighbors=15, min_dist=0.1, random_state=seed, n_jobs=1).fit_transform(Z); method = "umap-learn UMAP(n_neighbors=15, min_dist=0.1, random_state=51) on the standardised union"
    except Exception as e:
        um = pca.copy(); method = f"UMAP unavailable ({type(e).__name__}); PCA shown twice"
    rng = np.random.default_rng(seed); n = len(Z); pairs = rng.integers(0, n, size=(min(5000, n * (n - 1) // 2), 2)); pairs = pairs[pairs[:, 0] != pairs[:, 1]]
    d_orig = np.linalg.norm(Z[pairs[:, 0]] - Z[pairs[:, 1]], axis=1); d_um = np.linalg.norm(um[pairs[:, 0]] - um[pairs[:, 1]], axis=1); d_pc = np.linalg.norm(pca[pairs[:, 0]] - pca[pairs[:, 1]], axis=1)
    audit = dict(method=method, pairs=int(len(pairs)), spearman_umap=float(spearmanr(d_orig, d_um).correlation), spearman_pca=float(spearmanr(d_orig, d_pc).correlation), pca_explained=[float(x) for x in (S_[:2] ** 2 / (S_ ** 2).sum())])
    np.savez_compressed(out / "embedding.npz", ids=np.array(ids), arm=np.array(arm_of), umap=um, pca=pca, mu=mu, sd=sd, pc=Vt[:2]); return dict(zip(ids, range(n))), um, pca, audit


def color_key(d, mode):
    if mode == "support":
        return d["support"]
    if mode == "contact":
        return ("tool" if d["tool"] else "") + ("+step" if d["fixture"] else "") + ("+table" if d["table"] else "") or "free"
    if mode == "stable":
        return "stable" if d["stable"] else "transient"
    return None


def panels(runs, idx, Y, out, name, mode):
    arms = [a for a in ORDER if any(r["arm"] == a for r in runs)]; cols = min(4, len(arms)); rows = (len(arms) + cols - 1) // cols; fig, axes = plt.subplots(rows, cols, figsize=(4.2 * cols, 3.8 * rows), squeeze=False)
    keys = sorted({color_key(s["phi_raw"], mode) if mode != "origin" else s["origin"] for r in runs for s in r["S"]}); cmap = plt.get_cmap("tab20"); col = {k: cmap(i % 20) for i, k in enumerate(keys)}; lim = (Y[:, 0].min() - 0.5, Y[:, 0].max() + 0.5, Y[:, 1].min() - 0.5, Y[:, 1].max() + 0.5)
    for ax, arm in zip(axes.ravel(), arms):
        rs = [r for r in runs if r["arm"] == arm]; ax.scatter(Y[:, 0], Y[:, 1], s=2, c="#dddddd", linewidths=0)
        for r in rs:
            for s in r["S"]:
                k = color_key(s["phi_raw"], mode) if mode != "origin" else s["origin"]; ax.scatter(*Y[idx[s["state_id"]]], s=9, color=col[k], linewidths=0)
        ax.set_title(f"{LABEL[arm]} ({sum(len(r['S']) for r in rs)} states, {len(rs)} seed{'s' if len(rs) > 1 else ''})", fontsize=9); ax.set_xlim(lim[0], lim[1]); ax.set_ylim(lim[2], lim[3]); ax.set_xticks([]); ax.set_yticks([])
    for ax in axes.ravel()[len(arms):]:
        ax.axis("off")
    h = [plt.Line2D([], [], marker="o", ls="", color=col[k], label=k) for k in keys]; fig.legend(handles=h, loc="lower center", ncol=min(8, len(keys)), fontsize=7, frameon=False); fig.suptitle(f"{name}: common 2D view of every state, coloured by {mode} (grey = union of all runs)", fontsize=10); fig.tight_layout(rect=(0, 0.06, 1, 0.96)); fig.savefig(out / f"panels_{name}_{mode}.png", dpi=130); plt.close(fig)


def connectivity_panels(runs, idx, Y, out, name):
    arms = [a for a in ORDER if any(r["arm"] == a for r in runs)]; cols = min(4, len(arms)); rows = (len(arms) + cols - 1) // cols; fig, axes = plt.subplots(rows, cols, figsize=(4.2 * cols, 3.8 * rows), squeeze=False); lim = (Y[:, 0].min() - 0.5, Y[:, 0].max() + 0.5, Y[:, 1].min() - 0.5, Y[:, 1].max() + 0.5)
    for ax, arm in zip(axes.ravel(), arms):
        r = [r for r in runs if r["arm"] == arm][0]; G, node_of, roots, lost = GR.build(r["S"], r["T"], res=1); m, reach = GR.metrics(G, roots); sid = {s["state_id"]: s for s in r["S"]}
        for t in r["T"]:
            if t["object_lost"] or t["safety_abort"] or t["source_state_id"] not in idx or t["destination_state_id"] not in idx:
                continue
            a_, b_ = Y[idx[t["source_state_id"]]], Y[idx[t["destination_state_id"]]]; ax.annotate("", xy=b_, xytext=a_, arrowprops=dict(arrowstyle="->", color="#4a7fb5" if node_of[t["destination_state_id"]] in reach else "#bbbbbb", lw=0.6, alpha=0.8))
        for s in r["S"]:
            n = node_of[s["state_id"]]; c = "#d35400" if s["origin"] == "canonical_root" else ("#2e8b57" if n in reach else ("#9b59b6" if s["origin"] == "constructed_reset" else "#7f8c8d")); ax.scatter(*Y[idx[s["state_id"]]], s=10 if n in reach else 6, color=c, linewidths=0, zorder=3)
        for q in r["Q"]:
            if q["selected_state_id"] in idx:
                ax.scatter(*Y[idx[q["selected_state_id"]]], s=22, facecolors="none", edgecolors="#e74c3c", linewidths=0.5, zorder=4)
        ax.set_title(f"{LABEL[arm]} s{r['seed']}: {m['reached_from_root']} / {m['nodes']} nodes root-reachable, {m['edges']} edges", fontsize=8); ax.set_xlim(lim[0], lim[1]); ax.set_ylim(lim[2], lim[3]); ax.set_xticks([]); ax.set_yticks([])
    for ax in axes.ravel()[len(arms):]:
        ax.axis("off")
    h = [plt.Line2D([], [], marker="o", ls="", color="#d35400", label="canonical root"), plt.Line2D([], [], marker="o", ls="", color="#2e8b57", label="reachable from a root by executed edges"), plt.Line2D([], [], marker="o", ls="", color="#9b59b6", label="constructed reset (no executed chain)"), plt.Line2D([], [], marker="o", ls="", color="#7f8c8d", label="reached but not from a root"), plt.Line2D([], [], marker="o", ls="", markerfacecolor="none", color="#e74c3c", label="reset / restore (marker, not an edge)"), plt.Line2D([], [], color="#4a7fb5", label="executed transition (arrow)")]
    fig.legend(handles=h, loc="lower center", ncol=3, fontsize=7, frameon=False); fig.suptitle(f"{name}: executed-transition graph in the common 2D view (10 mm / 15° nodes; seed 0 shown)", fontsize=10); fig.tight_layout(rect=(0, 0.08, 1, 0.96)); fig.savefig(out / f"connectivity_{name}.png", dpi=130); plt.close(fig)


def heatmaps(runs, idx, Y, out, name):
    arms = [a for a in ORDER if any(r["arm"] == a for r in runs)]; cols = min(4, len(arms)); rows = (len(arms) + cols - 1) // cols; fig, axes = plt.subplots(rows, cols, figsize=(4.2 * cols, 3.8 * rows), squeeze=False); ext = [Y[:, 0].min() - 0.5, Y[:, 0].max() + 0.5, Y[:, 1].min() - 0.5, Y[:, 1].max() + 0.5]
    for ax, arm in zip(axes.ravel(), arms):
        pts = np.array([Y[idx[s["state_id"]]] for r in runs if r["arm"] == arm for s in r["S"]]); H, xe, ye = np.histogram2d(pts[:, 0], pts[:, 1], bins=36, range=[[ext[0], ext[1]], [ext[2], ext[3]]]); ax.imshow(np.log1p(H.T), origin="lower", extent=ext, cmap="magma", aspect="auto"); ax.set_title(LABEL[arm], fontsize=9); ax.set_xticks([]); ax.set_yticks([])
    for ax in axes.ravel()[len(arms):]:
        ax.axis("off")
    fig.suptitle(f"{name}: state density in the common 2D view (log(1 + count), all seeds)", fontsize=10); fig.tight_layout(); fig.savefig(out / f"heatmaps_{name}.png", dpi=130); plt.close(fig)


def curves(M, out, name):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4)); cmap = plt.get_cmap("tab10")
    for i, arm in enumerate(ORDER):
        rs = [r for r in M["runs"] if r["arm"] == arm]
        for j, r in enumerate(rs):
            c = r["coverage"]["cells_r1_curve"]; k = r["connectivity"]["r1"]["reached_curve"]
            if c:
                t, v = zip(*c); axes[0].step(t, v, where="post", color=cmap(i % 10), alpha=0.9 if j == 0 else 0.5, lw=1.2, label=LABEL[arm] if j == 0 else None)
            if k:
                t, v = zip(*k); axes[1].step(t, v, where="post", color=cmap(i % 10), alpha=0.9 if j == 0 else 0.5, lw=1.2, label=LABEL[arm] if j == 0 else None)
    axes[0].set_xlabel("charged simulator ticks"); axes[0].set_ylabel("occupied 10 mm / 15° cells"); axes[0].set_title("Coverage growth (all origins)"); axes[1].set_xlabel("charged simulator ticks"); axes[1].set_ylabel("cells reachable from canonical roots"); axes[1].set_title("Connected-coverage growth (executed edges only)")
    axes[0].legend(fontsize=7, frameon=False); fig.suptitle(f"{name}: growth curves per collector (lighter lines = other seeds)", fontsize=10); fig.tight_layout(); fig.savefig(out / f"curves_{name}.png", dpi=130); plt.close(fig)


def histograms(runs, out, name):
    arms = [a for a in ORDER if any(r["arm"] == a for r in runs)]; fig, axes = plt.subplots(1, 3, figsize=(14, 3.8)); cmap = plt.get_cmap("tab10")
    fams = sorted({t["primitive_family"] for r in runs for t in r["T"]}); w = 0.8 / max(len(arms), 1)
    for i, arm in enumerate(arms):
        T = [t for r in runs if r["arm"] == arm for t in r["T"]]; n = max(len(T), 1); cf = Counter(t["primitive_family"] for t in T); axes[0].bar(np.arange(len(fams)) + i * w, [cf.get(f, 0) / n for f in fams], w, color=cmap(i % 10), label=LABEL[arm])
        el = Counter(); dur = [t["duration_ticks"] for t in T]
        for t in T:
            parts = t["source_action_signature"].split("|"); el[parts[8] if len(parts) > 8 else "?"] += 1
        axes[2].hist(dur, bins=np.linspace(0, 300, 31), histtype="step", color=cmap(i % 10), density=True)
    axes[0].set_xticks(np.arange(len(fams)) + 0.4); axes[0].set_xticklabels(fams, rotation=45, fontsize=7); axes[0].set_title("primitive family share"); axes[0].legend(fontsize=6, frameon=False)
    keys = sorted({t["source_action_signature"].split("|")[8] if len(t["source_action_signature"].split("|")) > 8 else "?" for r in runs for t in r["T"]})[:24]
    for i, arm in enumerate(arms):
        T = [t for r in runs if r["arm"] == arm for t in r["T"]]; n = max(len(T), 1); c = Counter(t["source_action_signature"].split("|")[8] if len(t["source_action_signature"].split("|")) > 8 else "?" for t in T); axes[1].bar(np.arange(len(keys)) + i * w, [c.get(k, 0) / n for k in keys], w, color=cmap(i % 10))
    axes[1].set_xticks(np.arange(len(keys)) + 0.4); axes[1].set_xticklabels(keys, rotation=90, fontsize=6); axes[1].set_title("object contact patch (face, 20 mm uv bin) share"); axes[2].set_title("executed duration (charged ticks, density)"); axes[2].set_xlabel("ticks")
    fig.suptitle(f"{name}: action, contact-patch and duration histograms over executed transitions", fontsize=10); fig.tight_layout(); fig.savefig(out / f"hist_{name}.png", dpi=130); plt.close(fig)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--metrics", required=True); ap.add_argument("--out", required=True); ap.add_argument("--name", default="confirm"); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); M, runs = load(a.metrics); idx, um, pca, audit = embed(runs, out)
    for mode in ("support", "contact", "stable", "origin"):
        panels(runs, idx, um, out, a.name, mode)
    panels(runs, idx, pca, out, a.name + "_pca", "support"); connectivity_panels([r for r in runs if r["seed"] in (0, None)], idx, um, out, a.name); heatmaps(runs, idx, um, out, a.name); curves(M, out, a.name); histograms(runs, out, a.name)
    (out / "viz.json").write_text(json.dumps(dict(audit=audit, states=int(len(um)), runs=[(r["arm"], r["seed"], len(r["S"])) for r in runs]), indent=1)); print(json.dumps(audit))


if __name__ == "__main__":
    main()
