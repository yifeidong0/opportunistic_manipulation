"""Phase 2.13 figures (matplotlib, from summary.json, graph.json files and probe records) -> results/phase_2_13/figures/*.png + figures.json.
  coverage   mean discovery curves (distinct nodes, distinct transitions) vs charged ticks per arm, anchor and transferred contexts separately
  tips       tool-induced settled face changes per session by arm (anchor / tool / object / fixture / later contexts)
  dna        aligned graphs A-1-i vs B-1-i and A-1-i vs A-2-i (G1 seed 1): shared / source-only / target-only nodes and transitions
  funnel     mapped-edge funnel of G1 vs G1s by alignment kind
  ease       tipping ease of decision states per arm; oracle P(tip candidate exists | state) from the probes by tipping-ease tercile and arm
  python scripts/v213/figures213.py"""
import json
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

D = json.load(open("results/phase_2_13/DESIGN_213.json")); S = json.load(open("results/phase_2_13/summary.json")); OUT = Path("results/phase_2_13/figures"); OUT.mkdir(parents=True, exist_ok=True)
ARMS = ["U", "S", "G0", "G1", "G1s"]; COL = {"U": "#7a7f87", "S": "#c8962e", "G0": "#2f6fd1", "G1": "#2a9d5c", "G1s": "#d9534f"}; LAB = {"U": "U · uniform play", "S": "S · frozen state-blind atlas", "G0": "G0 · graph frontier", "G1": "G1 · graph frontier + mapped sources", "G1s": "G1s · shuffled sources"}
out = {}


def sessions(arm, ctxs=None):
    return [(k, v) for k, v in S["sessions"].items() if k.split("|")[0] == arm and v["status"] == "COMPLETE" and (ctxs is None or k.split("|")[2] in ctxs)]


def coverage():
    fig, ax = plt.subplots(1, 4, figsize=(16, 3.8)); groups = (("anchor A-1-i (12,000 ticks)", ["A-1-i"]), ("transferred contexts (4,000 ticks)", [c for c in D["curriculum"][1:]]))
    for gi, (name, ctxs) in enumerate(groups):
        for arm in ARMS:
            ks = [k for k, v in sessions(arm, ctxs)]
            if not ks:
                continue
            B = D["contexts"][ctxs[0]]["budget"]; grid = np.linspace(0, B, 21)[1:]; cn = np.array([S["curves"][k]["nodes"] for k in ks]); ct = np.array([S["curves"][k]["trans"] for k in ks])
            for j, (C, lab) in enumerate(((cn, "distinct reached nodes"), (ct, "distinct (cell, mode, cell) transitions"))):
                a = ax[2 * gi + j]; m = C.mean(0); se = C.std(0) / np.sqrt(len(ks)); a.plot(grid, m, color=COL[arm], label=f"{LAB[arm]} (n={len(ks)})"); a.fill_between(grid, m - se, m + se, color=COL[arm], alpha=0.12); a.set_title(f"{name}\n{lab}", fontsize=9); a.set_xlabel("charged simulator ticks"); a.grid(alpha=0.3)
    ax[0].legend(fontsize=7); fig.tight_layout(); fig.savefig(OUT / "coverage.png", dpi=130); plt.close(fig); out["coverage"] = "coverage.png"


def tips():
    fig, ax = plt.subplots(1, 2, figsize=(13, 3.8)); groups = [("anchor", ["A-1-i"]), ("tool", ["B-1-i", "C-1-i"]), ("object", ["A-2-i", "A-3-i"]), ("fixture", ["A-1-ii", "A-1-iii"]), ("later 20", D["curriculum"][7:])]
    for j, (m, lab) in enumerate((("tool_tips", "tool-induced settled face changes per session"), ("fixture_tips", "… of which with fixture contact"))):
        x = np.arange(len(groups)); w = 0.16
        for i, arm in enumerate(ARMS):
            vals = [np.mean([v[m] for k, v in sessions(arm, cs)]) if sessions(arm, cs) else np.nan for _, cs in groups]; ax[j].bar(x + (i - 2) * w, vals, w, color=COL[arm], label=LAB[arm])
        ax[j].set_xticks(x); ax[j].set_xticklabels([g for g, _ in groups]); ax[j].set_title(lab, fontsize=10); ax[j].grid(axis="y", alpha=0.3)
    ax[0].legend(fontsize=7); fig.tight_layout(); fig.savefig(OUT / "tips.png", dpi=130); plt.close(fig); out["tips"] = "tips.png"


def _graph(arm, seed, ctx):
    f = Path(f"results/phase_2_13/play/{arm}/s{seed}/{ctx}/graph.json"); return json.loads(f.read_text()) if f.exists() else None


def dna():
    from opportunistic_play.graph213.graph_store import align_matrix, cell_signs
    rows = []; fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    for ai, (src, dst) in enumerate((("A-1-i", "B-1-i"), ("A-1-i", "A-2-i"))):
        Gs, Gd = _graph("G1", 1, src), _graph("G1", 1, dst); a = axes[ai]
        if Gs is None or Gd is None:
            a.set_title(f"{src} vs {dst}: not available"); continue
        ucell = lambda c: c.replace("+", "").replace("-", "")
        key = lambda e: (ucell(e["src"]["cell"]), e["src"]["gap_bin"], e["mode"], ucell(e["dst"]["cell"]), e["dst"]["gap_bin"])            # alignment: unsigned canonical cell x gap bin (sign flips / axis swaps are the mapping)
        Ts, Td = Counter(key(e) for e in Gs["edges"]), Counter(key(e) for e in Gd["edges"]); Ns = {(ucell(k.split("|")[0]), k.split("|")[1]) for k in Gs["visits"]} | {(ucell(e["dst"]["cell"]), e["dst"]["gap_bin"]) for e in Gs["edges"]}; Nd = {(ucell(k.split("|")[0]), k.split("|")[1]) for k in Gd["visits"]} | {(ucell(e["dst"]["cell"]), e["dst"]["gap_bin"]) for e in Gd["edges"]}
        shared_t = set(Ts) & set(Td); so = set(Ts) - set(Td); to = set(Td) - set(Ts); contra = {t for t in shared_t if False}
        mp = sum((json.loads(p.read_text()) for p in Path(f"results/phase_2_13/play/G1/s1/{dst}").glob("trace_*.json")), []); M = [m for t in mp for m in t.get("mapped", [])]
        fun = dict(retrieved=len(M), instantiated=sum(m["inst"] for m in M), ik=sum(bool(m.get("ik")) for m in M), executed=sum(m["executed"] for m in M), same_mode=sum(bool(m.get("same_mode")) for m in M), face_change=sum(bool(m.get("face_change")) for m in M))
        row = dict(src=src, dst=dst, nodes_src=len(Ns), nodes_dst=len(Nd), nodes_shared=len(Ns & Nd), node_jaccard=round(len(Ns & Nd) / max(len(Ns | Nd), 1), 3), trans_src=len(Ts), trans_dst=len(Td), trans_shared=len(shared_t), trans_jaccard=round(len(shared_t) / max(len(set(Ts) | set(Td)), 1), 3),
                   source_only=len(so), target_only=len(to), edges_src=len(Gs["edges"]), edges_dst=len(Gd["edges"]), functional=fun, geometry_distance=D["contexts"][dst]["nearest_prev"] and None); rows.append(row)
        # aligned pane: nodes by unsigned cell x gap, transitions coloured by status
        pos = {}; cells = sorted({n[0] for n in Ns | Nd}); gaps = ["touch", "near", "far", "none"]
        for n in Ns | Nd:
            pos[n] = (cells.index(n[0]), gaps.index(n[1]) if n[1] in gaps else 3)
        for T_, col, lab in ((shared_t, "#2a9d5c", "shared"), (so, "#e0a030", "source only"), (to, "#2f6fd1", "target only")):
            first = True
            for t in T_:
                p, q = pos[(t[0], t[1])], pos[(t[3], t[4])]; a.annotate("", xy=(q[0] + 0.1, q[1]), xytext=(p[0] - 0.1, p[1]), arrowprops=dict(arrowstyle="->", color=col, alpha=0.6, lw=1.2, connectionstyle="arc3,rad=0.25"), label=lab if first else None); first = False
        for n, (x, y) in pos.items():
            a.scatter([x], [y], s=120, color=("#2a9d5c" if n in Ns and n in Nd else ("#e0a030" if n in Ns else "#2f6fd1")), zorder=3)
        a.set_xticks(range(len(cells))); a.set_xticklabels(cells, fontsize=8); a.set_yticks(range(4)); a.set_yticklabels(gaps); a.set_xlabel("rest cell (canonical axes, unsigned)"); a.set_ylabel("gap to fixture")
        a.set_title(f"{src} → {dst}: nodes {len(Ns)} / {len(Nd)} (shared {len(Ns & Nd)}), transitions shared {len(shared_t)}, source-only {len(so)}, target-only {len(to)}\nmapped edges: {fun['retrieved']} retrieved → {fun['instantiated']} inst. → {fun['ik']} IK → {fun['executed']} executed → {fun['same_mode']} same mode", fontsize=8)
        from matplotlib.lines import Line2D
        a.legend(handles=[Line2D([0], [0], color=c, lw=2, label=l) for c, l in (("#2a9d5c", "shared"), ("#e0a030", "source only"), ("#2f6fd1", "target only"))], fontsize=7, loc="upper right")
    fig.tight_layout(); fig.savefig(OUT / "dna.png", dpi=130); plt.close(fig); out["dna"] = "dna.png"; out["dna_rows"] = rows


def funnel():
    fig, ax = plt.subplots(figsize=(8, 3.6)); stages = ["retrieved", "instantiated", "ik", "executed", "same_mode", "face_change"]; x = np.arange(len(stages)); w = 0.2; k = 0
    for arm in ("G1", "G1s"):
        A = S["arms"].get(arm)
        if not A:
            continue
        for al in ("flip", "swap"):
            vals = [A["mapped"][al][s] for s in stages]; ax.bar(x + (k - 1.5) * w, vals, w, color=COL[arm], alpha=(1.0 if al == "flip" else 0.5), label=f"{arm} · {al} alignment"); k += 1
    ax.set_xticks(x); ax.set_xticklabels(["retrieved", "instantiated\n(tool approach exists)", "IK feasible", "executed", "same mode\nas source", "settled face\nchange"], fontsize=8); ax.legend(fontsize=8); ax.set_title("mapped source edges: funnel (all transferred contexts, complete sessions)", fontsize=10); ax.grid(axis="y", alpha=0.3)
    fig.tight_layout(); fig.savefig(OUT / "funnel.png", dpi=130); plt.close(fig); out["funnel"] = "funnel.png"


def ease():
    fig, ax = plt.subplots(1, 2, figsize=(13, 3.8)); P = Path("results/phase_2_13/probe"); rows = []
    for arm in ARMS:
        E = []
        for k, v in sessions(arm):
            d = Path("results/phase_2_13/play") / arm / f"s{k.split('|')[1]}" / k.split("|")[2]; I = json.loads((d / "index.json").read_text()); E += [p["node"]["tip_ease"] for sc in I["scenes"] for p in sc.get("path", [])]
        if E:
            ax[0].hist(np.clip(E, 0, 5), bins=np.linspace(0, 5, 26), histtype="step", color=COL[arm], label=f"{LAB[arm]} (n={len(E)} decision states)", density=True)
        pr = [json.loads(f.read_text()) for f in (P / arm).glob("s*/*/*.json")] if (P / arm).exists() else []; pr = [r for r in pr if r.get("complete")]
        if pr:
            for t in range(3):
                R_ = [r for r in pr if r["state"]["tercile"] == t]
                if R_:
                    rows.append(dict(arm=arm, tercile=t, n=len(R_), p_tip=round(float(np.mean([r["oracle_available_tip"] for r in R_])), 3), tips_per_100=round(float(np.mean([r["tips"] for r in R_])), 2), executed=round(float(np.mean([r["executed"] for r in R_])), 1), ease=round(float(np.mean([r["state"]["ease"] for r in R_])), 2)))
    ax[0].set_xlabel("tipping ease h / d_min of the decision state (clipped at 5)"); ax[0].set_title("where each arm spends its decisions", fontsize=10); ax[0].legend(fontsize=7); ax[0].grid(alpha=0.3)
    if rows:
        for i, arm in enumerate([a for a in ARMS if any(r["arm"] == a for r in rows)]):
            rr = sorted([r for r in rows if r["arm"] == arm], key=lambda r: r["tercile"]); ax[1].plot([r["tercile"] for r in rr], [r["p_tip"] for r in rr], "o-", color=COL[arm], label=f"{LAB[arm]} (n={sum(r['n'] for r in rr)} states)")
        ax[1].set_xticks([0, 1, 2]); ax[1].set_xticklabels(["low ease", "middle", "high ease"]); ax[1].set_ylabel("P(a tipping candidate exists | state)"); ax[1].set_title("oracle probe: 100 sampled contacts executed at visited states (privileged, post hoc)", fontsize=9); ax[1].legend(fontsize=7); ax[1].grid(alpha=0.3); ax[1].set_ylim(-0.05, 1.05)
    fig.tight_layout(); fig.savefig(OUT / "ease.png", dpi=130); plt.close(fig); out["ease"] = "ease.png"; out["probe_rows"] = rows


def conf():
    """Confirmation seeds 21-22 (and the development seeds 11-12): discovery curves and face changes for U / G0 / G2n / G2."""
    for tag, path, seeds in (("conf", "results/phase_2_13/summary_conf.json", "21–22"), ("dev", "results/phase_2_13/summary_dev.json", "11–12"), ("iter", "results/phase_2_13/summary_iter.json", "11–12, iteration round 1 (post hoc)"), ("conf2", "results/phase_2_13/summary_conf2.json", "31–33 (GS: 31–32), iteration confirmation (untouched)")):
        if not Path(path).exists():
            continue
        X = json.loads(Path(path).read_text()); CC = dict(COL, G2n="#8e44ad", G2="#16a085", GS="#d35400", G0c="#27ae60", G0l="#8e44ad"); LL = dict(LAB, G2n="G2n · tip-targeted graph play, own graph only", G2="G2 · tip-targeted + mapped sources", GS="GS · atlas proposals + graph selection + graph continuation", G0c="G0c · graph continuation only (uniform labelled set)", G0l="G0l · graph labelled set only (random continuation)")
        fig, ax = plt.subplots(1, 3, figsize=(16, 3.8)); groups = (("anchor A-1-i (12,000 ticks)", ["A-1-i"]), ("other contexts (4,000 ticks)", [c for c in D["curriculum"][1:]]))
        for gi, (name, ctxs) in enumerate(groups):
            for arm in X["arms"]:
                ks = [k for k, v in X["sessions"].items() if k.split("|")[0] == arm and v["status"] == "COMPLETE" and k.split("|")[2] in ctxs]
                if not ks:
                    continue
                B = D["contexts"][ctxs[0]]["budget"]; grid = np.linspace(0, B, 21)[1:]; cn = np.array([X["curves"][k]["nodes"] for k in ks]); m = cn.mean(0); se = cn.std(0) / np.sqrt(len(ks))
                ax[gi].plot(grid, m, color=CC.get(arm, "#333"), label=f"{LL.get(arm, arm)} (n={len(ks)})"); ax[gi].fill_between(grid, m - se, m + se, color=CC.get(arm, "#333"), alpha=0.12); ax[gi].set_title(f"{name}\ndistinct reached nodes", fontsize=9); ax[gi].set_xlabel("charged simulator ticks"); ax[gi].grid(alpha=0.3)
        ax[0].legend(fontsize=7); arms = list(X["arms"]); vals = [X["arms"][a]["tool_tips"] / max(X["arms"][a]["sessions"], 1) for a in arms]; vf = [X["arms"][a]["fixture_tips"] / max(X["arms"][a]["sessions"], 1) for a in arms]
        ax[2].bar(np.arange(len(arms)) - 0.18, vals, 0.36, color=[CC.get(a, "#333") for a in arms], label="tool-induced settled face changes / session"); ax[2].bar(np.arange(len(arms)) + 0.18, vf, 0.36, color=[CC.get(a, "#333") for a in arms], alpha=0.5, label="… with fixture contact")
        ax[2].set_xticks(range(len(arms))); ax[2].set_xticklabels(arms); ax[2].set_title(f"seeds {seeds}: face changes per session (all contexts)", fontsize=9); ax[2].legend(fontsize=7); ax[2].grid(axis="y", alpha=0.3)
        fig.tight_layout(); fig.savefig(OUT / f"{tag}.png", dpi=130); plt.close(fig); out[tag] = f"{tag}.png"


def main():
    coverage(); tips(); funnel(); ease(); conf()
    try:
        dna()
    except Exception as ex:
        out["dna_error"] = str(ex)
    (OUT / "figures.json").write_text(json.dumps(out, indent=1)); print({k: v for k, v in out.items() if not isinstance(v, list)}, "probe rows", len(out.get("probe_rows", [])))


if __name__ == "__main__":
    main()
