"""Phase 2.14 figures from the summary JSONs -> results/phase_2_14/figures/*.png: exploration curves (nodes / transitions vs charged ticks, per arm,
mean +- s.e. over sessions), rare events per session, archive diagnostics (restores, entropy, dead ends, yield per expansion, selection-term shares),
restore-cost sensitivity, cold-start curves (Gt / Gts / G0c), transfer funnel, WM errors by class, MPC success by stratum / start class.
  PYTHONPATH=src python scripts/v214/figures214.py"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

D = json.load(open("results/phase_2_14/DESIGN_214.json")); OUT = Path("results/phase_2_14/figures"); OUT.mkdir(parents=True, exist_ok=True); GRID = D["metrics"]["grid"]
COL = dict(U="#7a7f87", G0c="#27ae60", Ua="#8e44ad", Gg="#d35400", Gn="#c0392b", Gh="#16a085", Gv="#2c3e50", Gvs="#95a5a6", Gt="#2a6fd1", Gts="#9fb8e0", G0="#2980b9")
LAB = dict(U="U · uniform play", G0c="G0c · local continuation rule", Ua="Ua · random archive restore", Gg="Gg · global frontier archive", Gn="Gn · novelty-only archive", Gh="Gh · local chain + jump to best fresh state", Gv="Gv · state-value transfer", Gvs="Gvs · shuffled classes (control)", Gt="Gt · cold-start transfer", Gts="Gts · shuffled transfer (control)", G0="G0 · full local graph policy")


def load(p):
    return json.loads(Path(p).read_text()) if Path(p).exists() else None


def curves(S, name, arms, title):
    fig, ax = plt.subplots(1, 3, figsize=(16, 4)); B = 12000; grid = [g * B for g in GRID]
    for arm in arms:
        ks = [k for k, v in S["sessions"].items() if k.split("|")[0] == arm and v["status"] == "COMPLETE"]
        if not ks:
            continue
        for j, key in enumerate(("nodes", "trans")):
            C = np.array([S["curves"][k][key] for k in ks]); m = C.mean(0); se = C.std(0) / np.sqrt(len(ks))
            ax[j].plot(grid, m, "-o", color=COL.get(arm, "#333"), label=f"{LAB.get(arm, arm)} (n={len(ks)})", ms=3); ax[j].fill_between(grid, m - se, m + se, color=COL.get(arm, "#333"), alpha=0.12)
    ax[0].set_title("distinct reached nodes", fontsize=10); ax[1].set_title("distinct transitions (src cell, mode, dst cell)", fontsize=10)
    for a_ in ax[:2]:
        a_.set_xlabel("charged simulator ticks"); a_.grid(alpha=0.3)
    ax[0].legend(fontsize=7); A = S["arms"]; x = np.arange(len(arms)); w = 0.2
    for j, (m, lab) in enumerate((("tool_tips", "tool-induced settled face changes"), ("fixture_tips", "… with fixture contact"), ("flat_to_standing", "flat → standing/edge"))):
        ax[2].bar(x + (j - 1) * w, [A[a]["%s" % m] / max(A[a]["sessions"], 1) if a in A else 0 for a in arms], w, color=[COL.get(a, "#333") for a in arms], alpha=1 - 0.3 * j, label=lab)
    ax[2].set_xticks(x); ax[2].set_xticklabels(arms); ax[2].set_title("rare events per session", fontsize=10); ax[2].legend(fontsize=7); ax[2].grid(axis="y", alpha=0.3); fig.suptitle(title, fontsize=11); fig.tight_layout(); fig.savefig(OUT / f"{name}.png", dpi=130); plt.close(fig)


def archive(S):
    A = {a: S["arms"][a]["archive"] for a in ("Ua", "Gg", "Gn", "Gh") if a in S["arms"]}
    if not A:
        return
    fig, ax = plt.subplots(1, 4, figsize=(16, 3.8)); names = list(A)
    for j, (m, lab) in enumerate((("restores", "archive restores"), ("mean_entropy", "mean selection entropy (nats)"), ("dead_ends", "dead-end expansions"), ("repeated", "repeated expansions of an entry"))):
        v = [A[a][m] if A[a][m] is not None else 0 for a in names]; n = [S["arms"][a]["sessions"] for a in names]; ax[j].bar(names, [x / max(k, 1) if m != "mean_entropy" else x for x, k in zip(v, n)], color=[COL[a] for a in names]); ax[j].set_title(lab + ("" if m == "mean_entropy" else " / session"), fontsize=9); ax[j].grid(axis="y", alpha=0.3)
    fig.suptitle("archive diagnostics (Ua = uniform restore, Gg = priority restore)", fontsize=10); fig.tight_layout(); fig.savefig(OUT / "archive.png", dpi=130); plt.close(fig)
    fig, ax = plt.subplots(1, 1, figsize=(8, 3.8)); B = 12000; grid = [g * B for g in GRID]
    for arm in ("U", "G0c", "Ua", "Gg", "Gn", "Gh"):
        if arm not in S["arms"]:
            continue
        cc = S["arms"][arm]["curves_cost"]
        for c, ls in (("0", "-"), ("50", "--"), ("200", ":")):
            if c in cc:
                ax.plot(grid, cc[c], ls, color=COL[arm], label=f"{arm} · {c} ticks per restore" if arm in ("Ua", "Gg", "Gn", "Gh") or c == "0" else None)
    ax.set_xlabel("charged ticks (+ restore equivalents)"); ax.set_ylabel("distinct nodes"); ax.set_title("restore-cost sensitivity: coverage when each archive restore is charged 0 / 50 / 200 equivalent ticks", fontsize=9); ax.legend(fontsize=7); ax.grid(alpha=0.3); fig.tight_layout(); fig.savefig(OUT / "restore_cost.png", dpi=130); plt.close(fig)


def coldstart(S):
    arms = [a for a in ("G0c", "Gt", "Gts") if a in S["arms"]]
    if len(arms) < 2:
        return
    curves(S, "coldstart", arms, "cold-start transfer (seeds 1–3): Gt vs G0c vs shuffled control"); F = {a: S["arms"][a]["funnel"] for a in arms if a in ("Gt", "Gts")}
    fig, ax = plt.subplots(figsize=(10, 3.6)); keys = ["retrieved", "instantiated", "ik", "selected", "executed", "same_mode", "new_node", "flat_to_standing", "face_change"]; x = np.arange(len(keys))
    for j, a in enumerate(F):
        ax.bar(x + (j - 0.5) * 0.4, [F[a].get(k, 0) for k in keys], 0.4, color=COL[a], label=LAB[a])
    ax.set_xticks(x); ax.set_xticklabels(keys, rotation=20, fontsize=8); ax.set_yscale("log"); ax.set_title("transfer funnel (all sessions, window decisions only)", fontsize=10); ax.legend(fontsize=8); ax.grid(axis="y", alpha=0.3); fig.tight_layout(); fig.savefig(OUT / "funnel.png", dpi=130); plt.close(fig)


def wm():
    W = load("results/phase_2_14/wm_err/ood.json") or load("results/phase_2_14/wm_err/ood_UG0c.json")
    if not W:
        return
    T = W["table"]; names = list(T); classes = [c for c in ("tipped", "fell back", "slid", "stayed", "fixture contact", "all") if c in T[names[-1]]]
    fig, ax = plt.subplots(figsize=(11, 3.8)); x = np.arange(len(classes)); w = 0.8 / max(len(names), 1)
    for j, n in enumerate(names):
        ax.bar(x + (j - len(names) / 2 + 0.5) * w, [T[n].get(c, {}).get("30", {}).get("comb_mean", np.nan) for c in classes], w, label=n)
    ax.set_xticks(x); ax.set_xticklabels(classes); ax.set_ylabel("combined error at 30 ticks (rot/30° + pos/3 cm)"); ax.set_title("world-model free-running error on untouched OOD-context rollouts, by realised motion class", fontsize=9); ax.legend(fontsize=8); ax.grid(axis="y", alpha=0.3); fig.tight_layout(); fig.savefig(OUT / "wm_err.png", dpi=130); plt.close(fig)


def mpc():
    M = load("results/phase_2_14/mpc_summary.json")
    if not M:
        return
    ctrls = list(M["controllers"]); strata = [s for s in ("all", "yaw", "face", "reposition", "repose", "flat", "tippable", "primary", "ood") if s in M["by_stratum"]]
    fig, ax = plt.subplots(figsize=(13, 4)); x = np.arange(len(strata)); w = 0.8 / max(len(ctrls), 1)
    for j, c in enumerate(ctrls):
        v = [M["by_stratum"][s].get(c, {}).get("rate") for s in strata]; ax.bar(x + (j - len(ctrls) / 2 + 0.5) * w, [100 * (r or 0) for r in v], w, label=c)
    ax.set_xticks(x); ax.set_xticklabels(strata); ax.set_ylabel("simulator success (%)"); ax.set_title("closed-loop MPC success by stratum (valid trials only; denominators in the table)", fontsize=10); ax.legend(fontsize=7, ncol=2); ax.grid(axis="y", alpha=0.3); fig.tight_layout(); fig.savefig(OUT / "mpc.png", dpi=130); plt.close(fig)


def main():
    S = load("results/phase_2_14/summary_play.json")
    if S:
        curves(S, "exploration", [a for a in ("U", "G0c", "Ua", "Gg", "Gn", "Gh", "G0") if a in S["arms"]], "exploration at equal charged ticks (18 primary contexts × seeds 1–3)"); archive(S)
    T = load("results/phase_2_14/summary_transfer.json")
    if T:
        coldstart(T)
    O2 = load("results/phase_2_14/summary_ood2.json")
    if O2:
        curves(O2, "ood2", [a for a in ("U", "G0c", "Gv", "Gvs") if a in O2["arms"]], "statistics transfer on unseen categories (9 OOD contexts, untouched seeds 21–23)")
    C2 = load("results/phase_2_14/summary_conf2.json")
    if C2:
        curves(C2, "conf2", [a for a in ("U", "G0c", "Gv", "Gvs") if a in C2["arms"]], "statistics transfer: confirmation on untouched seeds 21–23")
    wm(); mpc(); print(sorted(p.name for p in OUT.glob("*.png")))


if __name__ == "__main__":
    main()
