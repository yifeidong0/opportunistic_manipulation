"""Phase 5.2 figures (CLAUDE_INSTRUCTIONS_52 §8.1–8.2): orientation-centric views (symmetry-reduced rotation-vector PCA / UMAP coloured by
support face, stable flag, origin and route; one frozen transform for every collector), the global 2D view (viz51 descriptor embedding),
coverage curves (orientation cells, support transitions, action signatures, face changes vs charged ticks), support-transition matrices,
contact-mode and route tables, action-coverage histograms (patch, direction, magnitude, duration, pivot axis), adaptive route-weight traces.
  PYTHONPATH=src python scripts/v52/viz52.py --metrics results/phase_5_2/analysis/confirm/metrics.json --out results/phase_5_2/analysis/confirm/figs --name confirm"""
import argparse, json, sys
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "scripts/v52")
from opportunistic_play.phase51 import desc51 as D
from opportunistic_play.phase51.registry51 import Registry
import metrics52 as M52

ORDER = ["U52", "G3R52", "Cov51R52", "Ours52", "Ours52-noNovelty", "V9c", "V10u", "V11", "V12c", "V13"]; LABEL = {"U52": "Uniform play", "G3R52": "Phase 3 graph continuation", "Cov51R52": "Phase 5.1 coverage-only", "Ours52": "Staged rare-transition (5.2)", "Ours52-noNovelty": "Ours w/o novelty cache", "V9c": "5.3 face-prior sources + cells (V9c)", "V10u": "5.3 yield bandit (V10u)", "V11": "5.3 yield bandit + successor value (V11)", "V12c": "5.3 lying-source bandit + cells (V12c)", "V13": "5.3 lying-source bandit + moment-arm filter (V13)"}


def load(metrics):
    M = json.loads(Path(metrics).read_text()); runs = []
    for r in M["runs"]:
        reg = Registry(r["dir"], Path(r["dir"]).name); reg.n["annotation"] = reg.count("annotation"); I = json.loads((Path(r["dir"]) / "index.json").read_text()); r["arm"] = I.get("arm53") or r["arm"]; S = [s for s in reg.load("state") if s["tick"] <= M["budget"]]; T = [t for t in reg.load("transition") if t["tick_at_end"] <= M["budget"]]; A = {x["transition_id"]: x for x in reg.load("annotation")}
        for t in T:
            t.update({k: v for k, v in A.get(t["transition_id"], {}).items() if k not in ("transition_id", "run_id", "t_wall", "tick")})
        runs.append(dict(r, S=S, T=T))
    return M, runs


def orient_embedding(runs, out, seed=52):
    X = []; meta = []
    for r in runs:
        route_of = {t["destination_state_id"]: t.get("route") for t in r["T"]}
        for s in r["S"]:
            d = s["phi_raw"]; rv = np.asarray(d["rotvec_red"], float); X.append(np.concatenate([rv, [float(d["stable"]), float(d["fixture"]), float(d["table"])]])); meta.append(dict(arm=r["arm"], sid=s["state_id"], support=d["support"], support_red=d["support_red"], stable=d["stable"], origin=s["origin"], route=route_of.get(s["state_id"]) or "none"))
    X = np.stack(X); mu = X.mean(0); sd = X.std(0) + 1e-6; Z = (X - mu) / sd; U, S_, Vt = np.linalg.svd(Z - Z.mean(0), full_matrices=False); pca = (Z - Z.mean(0)) @ Vt[:2].T
    try:
        import umap
        um = umap.UMAP(n_neighbors=20, min_dist=0.15, random_state=seed, n_jobs=1).fit_transform(Z); method = "UMAP(n_neighbors=20, min_dist=0.15, seed 52) on the standardised symmetry-reduced rotation vector + stable / fixture / table flags"
    except Exception as e:
        um = pca.copy(); method = f"UMAP unavailable ({type(e).__name__}); PCA shown"
    np.savez_compressed(out / "orient_embedding.npz", umap=um, pca=pca, mu=mu, sd=sd, pc=Vt[:2], ids=np.array([m["sid"] for m in meta]), arm=np.array([m["arm"] for m in meta])); return um, pca, meta, method


def panels(um, meta, out, name, mode, title):
    arms = [a for a in ORDER if any(m["arm"] == a for m in meta)]; cols = min(4, len(arms)); rows = (len(arms) + cols - 1) // cols; fig, axes = plt.subplots(rows, cols, figsize=(4.3 * cols, 3.9 * rows), squeeze=False); keys = sorted({m[mode] for m in meta}, key=str); cmap = plt.get_cmap("tab10" if len(keys) <= 10 else "tab20"); col = {k: cmap(i % cmap.N) for i, k in enumerate(keys)}
    lim = (um[:, 0].min() - 0.5, um[:, 0].max() + 0.5, um[:, 1].min() - 0.5, um[:, 1].max() + 0.5)
    for ax, arm in zip(axes.ravel(), arms):
        ax.scatter(um[:, 0], um[:, 1], s=2, c="#dddddd", linewidths=0); idx = [i for i, m in enumerate(meta) if m["arm"] == arm]; ax.scatter(um[idx, 0], um[idx, 1], s=8, c=[col[meta[i][mode]] for i in idx], linewidths=0); ax.set_title(f"{LABEL[arm]} ({len(idx)} states)", fontsize=9); ax.set_xlim(lim[0], lim[1]); ax.set_ylim(lim[2], lim[3]); ax.set_xticks([]); ax.set_yticks([])
    for ax in axes.ravel()[len(arms):]:
        ax.axis("off")
    fig.legend(handles=[plt.Line2D([], [], marker="o", ls="", color=col[k], label=str(k)) for k in keys], loc="lower center", ncol=min(8, len(keys)), fontsize=7, frameon=False); fig.suptitle(f"{name}: {title} (grey = union of all runs)", fontsize=10); fig.tight_layout(rect=(0, 0.07, 1, 0.95)); fig.savefig(out / f"orient_{name}_{mode}.png", dpi=130); plt.close(fig)


def curves(M, runs, out, name):
    fig, axes = plt.subplots(1, 4, figsize=(18, 3.9)); cmap = plt.get_cmap("tab10"); budget = M["budget"]
    for i, arm in enumerate(ORDER):
        rs = [r for r in M["runs"] if r["arm"] == arm]
        for j, r in enumerate(rs):
            c = r["state"]["orient_curve"]
            if c:
                t, v = zip(*c); axes[0].step(t, v, where="post", color=cmap(i), alpha=0.9 if j == 0 else 0.45, lw=1.2, label=LABEL[arm] if j == 0 else None)
            rr = [x for x in runs if x["dir"] == r["dir"]][0]; sid = {s["state_id"]: s for s in rr["S"]}
            fc = sorted(t_["tick_at_end"] for t_ in rr["T"] if t_.get("face_change") and sid.get(t_["destination_state_id"], {}).get("phi_raw", {}).get("stable")); axes[1].step(fc, np.arange(1, len(fc) + 1), where="post", color=cmap(i), alpha=0.9 if j == 0 else 0.45, lw=1.2) if fc else None
            sig = M52.curve([(t_["source_action_signature"], t_["tick_at_end"]) for t_ in rr["T"] if t_["accepted_for_discovery"]], budget); axes[2].step(sig[0], sig[1], where="post", color=cmap(i), alpha=0.9 if j == 0 else 0.45, lw=1.2) if len(sig[0]) else None
            eff = M52.curve([(t_["source_action_signature"], t_["tick_at_end"]) for t_ in rr["T"] if t_["accepted_for_discovery"] and t_.get("effective")], budget); axes[3].step(eff[0], eff[1], where="post", color=cmap(i), alpha=0.9 if j == 0 else 0.45, lw=1.2) if len(eff[0]) else None
    for ax, t_ in zip(axes, ("orientation cells (15°, symmetry-reduced)", "stable support-face changes", "state–action signatures", "effective signatures")):
        ax.set_xlabel("charged simulator ticks"); ax.set_title(t_, fontsize=10)
    axes[0].legend(fontsize=7, frameon=False); fig.suptitle(f"{name}: coverage growth per collector (lighter = other seeds)", fontsize=10); fig.tight_layout(); fig.savefig(out / f"curves_{name}.png", dpi=130); plt.close(fig)


def matrices(M, out, name):
    arms = [a for a in ORDER if any(r["arm"] == a for r in M["runs"])]; fig, axes = plt.subplots(1, len(arms), figsize=(4.2 * len(arms), 3.8), squeeze=False)
    for ax, arm in zip(axes[0], arms):
        mat = Counter()
        for r in M["runs"]:
            if r["arm"] == arm:
                for k, v in r["state"]["support_transition_matrix"].items():
                    mat[k] += v
        keys = sorted({x for k in mat for x in k.split("->")}); A = np.zeros((len(keys), len(keys)))
        for k, v in mat.items():
            a_, b_ = k.split("->"); A[keys.index(a_), keys.index(b_)] = v
        ax.imshow(A, cmap="Blues"); ax.set_xticks(range(len(keys))); ax.set_xticklabels(keys, rotation=90, fontsize=6); ax.set_yticks(range(len(keys))); ax.set_yticklabels(keys, fontsize=6); ax.set_title(f"{LABEL[arm]} ({int(A.sum())} face changes, all seeds)", fontsize=8)
        for i in range(len(keys)):
            for j in range(len(keys)):
                if A[i, j]:
                    ax.text(j, i, int(A[i, j]), ha="center", va="center", fontsize=6)
    fig.suptitle(f"{name}: stable support-face transition matrices (source face → destination face)", fontsize=10); fig.tight_layout(); fig.savefig(out / f"support_matrix_{name}.png", dpi=130); plt.close(fig)


def actions(runs, out, name):
    arms = [a for a in ORDER if any(r["arm"] == a for r in runs)]; fig, axes = plt.subplots(1, 5, figsize=(20, 3.6)); cmap = plt.get_cmap("tab10"); w = 0.8 / max(len(arms), 1)
    f = lambda t, i: t["source_action_signature"].split("|")[i] if len(t["source_action_signature"].split("|")) > i else "?"
    for pi, (idx, title) in enumerate(((8, "object contact patch"), (10, "approach cone"), (11, "push direction"), (12, "preload bin"), (14, "duration class"))):
        keys = sorted({f(t, idx) for r in runs for t in r["T"]})[:30]
        for i, arm in enumerate(arms):
            T = [t for r in runs if r["arm"] == arm for t in r["T"]]; n = max(len(T), 1); c = Counter(f(t, idx) for t in T); axes[pi].bar(np.arange(len(keys)) + i * w, [c.get(k, 0) / n for k in keys], w, color=cmap(i), label=LABEL[arm] if pi == 0 else None)
        axes[pi].set_xticks(np.arange(len(keys)) + 0.4); axes[pi].set_xticklabels(keys, rotation=90, fontsize=6); axes[pi].set_title(title, fontsize=9)
    axes[0].legend(fontsize=6, frameon=False); fig.suptitle(f"{name}: action-coverage histograms over executed transitions (share per collector)", fontsize=10); fig.tight_layout(); fig.savefig(out / f"actions_{name}.png", dpi=130); plt.close(fig)


def weights(M, out, name):
    rs = [r for r in M["runs"] if r["arm"] in ("Ours52",) and r.get("adapt")]
    if not rs:
        return
    fig, axes = plt.subplots(1, len(rs), figsize=(4.5 * len(rs), 3.2), squeeze=False)
    for ax, r in zip(axes[0], rs):
        A = r["adapt"]; t = [a["tick"] for a in A]
        for k, c in (("table", "#c0504d"), ("fixture", "#4f81bd"), ("edge", "#9bbb59")):
            ax.step(t, [a["weights_after"][k] for a in A], where="post", color=c, label=k)
        ax.set_ylim(0, 0.6); ax.set_xlabel("charged ticks"); ax.set_title(f"Ours52 seed {r['seed']}: adaptive route weights", fontsize=9); ax.legend(fontsize=7, frameon=False)
    fig.tight_layout(); fig.savefig(out / f"route_weights_{name}.png", dpi=130); plt.close(fig)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--metrics", required=True); ap.add_argument("--out", required=True); ap.add_argument("--name", default="confirm"); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); M, runs = load(a.metrics); um, pca, meta, method = orient_embedding(runs, out)
    for mode, title in (("support", "orientation-centric UMAP coloured by support face (raw body faces; combinations = resting on an edge)"), ("stable", "orientation-centric UMAP, stable vs transient"), ("origin", "orientation-centric UMAP by state origin"), ("route", "orientation-centric UMAP by the route that produced the state")):
        panels(um, meta, out, a.name, mode, title)
    panels(pca, meta, out, a.name + "_pca", "support", "orientation-centric PCA coloured by support face"); curves(M, runs, out, a.name); matrices(M, out, a.name); actions(runs, out, a.name); weights(M, out, a.name)
    (out / "viz.json").write_text(json.dumps(dict(method=method, states=len(meta)), indent=1)); print(method, len(meta), "states")


if __name__ == "__main__":
    main()
