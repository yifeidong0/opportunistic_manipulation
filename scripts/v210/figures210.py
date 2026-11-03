"""Phase 2.10 figures from the records on disk -> artifacts/cross-effector-wm-2-10/fig/*.svg (+ the numbers behind each in fig/*.json).
A figure whose data does not exist yet is skipped and listed. Colours: categorical slots in fixed order per method (the method keeps its colour in
every figure). python scripts/v210/figures210.py [--manifest dev] [--ctrl base29 c3 ...]"""
import argparse, glob, json, sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, "scripts/v210")
from summary import load, wilson  # noqa: E402

OUT = Path("artifacts/cross-effector-wm-2-10/fig"); OUT.mkdir(parents=True, exist_ok=True)
SLOTS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
SURF, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
N = json.loads(Path("docs/cross_effector_wm_2_10/PAGE_NOTES.json").read_text()).get("names", {})
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "axes.facecolor": SURF, "figure.facecolor": SURF, "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False, "svg.fonttype": "none"})
made, skipped = [], []


def save(fig, name, data):
    fig.savefig(OUT / f"{name}.svg", bbox_inches="tight"); fig.savefig(OUT / f"{name}.png", bbox_inches="tight", dpi=110); plt.close(fig); (OUT / f"{name}.json").write_text(json.dumps(data, indent=1, default=float)); made.append(name)


def short(c):
    s = N.get(c, c); return s.split(" (")[0] if len(s) < 60 else c


def common(ctrls, man):
    """Trials finished by every listed controller (paired comparison on identical trials)."""
    R = {c: load("results/oplay210/eval", c, man) for c in ctrls}; R = {c: v for c, v in R.items() if v}
    if not R:
        return R
    ids = set.intersection(*[set(v) for v in R.values()]); return {c: {i: v[i] for i in ids} for c, v in R.items()}


def fig_family(ctrls, man, name="family_sr"):
    R = common(ctrls, man)
    if not R:
        skipped.append(name); return
    fams = ["reorientation", "reposition", "repose"]; fig, ax = plt.subplots(figsize=(8.2, 3.4)); w = 0.8 / len(R); data = {}
    for j, (c, T) in enumerate(R.items()):
        for i, f in enumerate(fams):
            v = [r for r in T.values() if r["family"] == f and not r["invalid_start"]]; k = sum(r["success"] for r in v); n = len(v)
            if n == 0:
                continue
            lo, hi = wilson(k, n); x = i - 0.4 + w * (j + 0.5); ax.bar(x, k / n, w * 0.9, color=SLOTS[j], edgecolor=SURF, linewidth=1, label=short(c) if i == 0 else None); ax.errorbar(x, k / n, yerr=[[k / n - lo], [hi - k / n]], color=INK2, lw=1, capsize=2)
            data.setdefault(c, {})[f] = [k, n]
    ax.set_xticks(range(3)); ax.set_xticklabels(["Reorientation", "Reposition", "Repose"]); ax.set_ylim(0, 1); ax.set_ylabel("success rate (valid trials)"); ax.axhline(0.8, color=INK2, lw=1, ls=(0, (4, 3))); ax.text(2.45, 0.81, "80 % target", color=INK2, fontsize=8, ha="right")
    ax.legend(frameon=False, fontsize=8, ncol=min(3, len(R)), loc="upper center", bbox_to_anchor=(0.5, 1.22)); save(fig, name, data)


def fig_wm():
    f = Path("results/oplay210/wm_err/dev_objects.json")
    if not f.exists():
        skipped.append("wm_error"); return
    D = json.loads(f.read_text())["table"]; models = [m for m in ("no motion", "a", "wf", "c3", "e3", "c4") if m in D]; classes = [c for c in ("stayed", "slid", "fell back", "tipped", "fixture contact") if c in D.get("a", {})]
    fig, axs = plt.subplots(1, 3, figsize=(11, 3.3)); data = {}
    for ax, (key, lab) in zip(axs, (("rot_mean", "rotation error (deg)"), ("pos_cm_mean", "COM position error (cm)"), ("comb_mean", "combined: rot/30° + pos/5 cm"))):
        w = 0.8 / len(models)
        for j, m in enumerate(models):
            ys = [D[m].get(c, {}).get("30", {}).get(key, np.nan) for c in classes]; ax.bar(np.arange(len(classes)) - 0.4 + w * (j + 0.5), ys, w * 0.9, color=SLOTS[j] if m != "no motion" else "#b5b3ad", edgecolor=SURF, label={"no motion": "no motion (baseline)", "a": "Phase 2.8 model a (deployed)", "wf": "Phase 2.9 wf", "c3": "c3 (2.10, continuous)", "e3": "e3 (2.10, event heads)", "c4": "c4 (2.10, + 2.10 play)"}[m]); data.setdefault(m, {})[key] = dict(zip(classes, ys))
        ax.set_xticks(range(len(classes))); ax.set_xticklabels([c.replace(" ", "\n") for c in classes], fontsize=8); ax.set_title(lab + ", 30 ticks", fontsize=9, color=INK)
    axs[0].legend(frameon=False, fontsize=7.5, loc="upper left"); save(fig, "wm_error", data)


def fig_shadow():
    S = {}
    for f in (("results/oplay210/shadow/s1_full.json",) if Path("results/oplay210/shadow/s1_full.json").exists() else ("results/oplay210/shadow/s1_score_a.json", "results/oplay210/shadow/s1_score_b.json")):
        if Path(f).exists():
            S.update(json.loads(Path(f).read_text())["summary"])
    if not S:
        skipped.append("shadow"); return
    names = list(S); fig, ax = plt.subplots(figsize=(7.5, 3.2)); x = np.arange(len(names)); a = S[names[0]]["flip"]
    top = [S[c]["all"]["top1_ok"] / max(S[c]["all"]["winnable"], 1) for c in names]; a = S[names[0]]["all"]; ax.bar(x, top, 0.6, color=SLOTS[0], edgecolor=SURF); ax.axhline(a["base_rate"], color=INK2, lw=1, ls=(0, (4, 3))); ax.text(-0.45, a["base_rate"] - 0.07, f"random choice {a['base_rate']:.2f}", ha="left", fontsize=8, color=INK2)
    for i, c in enumerate(names):
        ax.text(i, top[i] + 0.02, f"{S[c]['all']['top1_ok']}/{S[c]['all']['winnable']}\nregret {S[c]['all']['regret']:.1f}", ha="center", fontsize=7.5, color=INK)
    ax.set_xticks(x); ax.set_xticklabels([{"base29": "base29\n(worst 40 %)", "opt": "best 40 %\nof members", "mean": "mean of\nmembers", "wmonly": "world model\nonly", "omonly": "outcome model\nonly", "c3": "world model\nc3", "c3mean": "c3 +\nmean", "e3": "world model\ne3"}.get(c, c) for c in names], fontsize=8); ax.set_ylim(0, 1); ax.set_ylabel("top-1 within tolerance\n(sets with a winner)"); ax.set_title(f"Same frozen candidate sets, different scorers ({a['winnable']} of {a['n']} sets contain a candidate that succeeds)", fontsize=9, color=INK)
    save(fig, "shadow", S)


def fig_fixtures(ctrls, man):
    R = common(ctrls, man)
    if not R:
        skipped.append("fixtures"); return
    fig, ax = plt.subplots(figsize=(5.6, 3.2)); data = {}
    for j, (c, T) in enumerate(R.items()):
        ys = []; ns = []
        for k in (0, 1, 2):
            v = [r for r in T.values() if r["n_fix"] == k and not r["invalid_start"]]; ys.append(sum(r["success"] for r in v) / max(len(v), 1)); ns.append(len(v))
        ax.plot([0, 1, 2], ys, "-o", color=SLOTS[j], lw=2, ms=6, label=short(c)); data[c] = dict(sr=ys, n=ns)
    ax.set_xticks([0, 1, 2]); ax.set_xticklabels(["0 fixtures", "1 fixture", "2 fixtures"]); ax.set_ylim(0, 1); ax.set_ylabel("success rate"); ax.legend(frameon=False, fontsize=8); save(fig, "fixtures", data)


def fig_rq2():
    f = Path("results/oplay210/wm_err/rq2_val7.json")
    if not f.exists():
        skipped.append("rq2"); return
    D = json.loads(f.read_text())["table"]; B = {"0": 0, "25": 27.5, "75": 82.5, "150": 165}; fig, axs = plt.subplots(1, 2, figsize=(9.5, 3.2)); data = {}
    for ax, cls in zip(axs, ("all", "stayed")):
        for j, arm in enumerate("ABCD"):
            xs, ys = [0], [D.get("r0", {}).get(cls, {}).get("30", {}).get("comb_mean", np.nan)]                 # 0 added ticks = the zero-budget control r0 (same fine-tuning steps, base data only)
            for b in ("25", "75", "150"):
                xs.append(B[b]); ys.append(D.get(f"{arm}{b}", {}).get(cls, {}).get("30", {}).get("comb_mean", np.nan))
            ax.plot(xs, ys, "-o", color=SLOTS[j], lw=2, ms=5, label={"A": "A uniform", "B": "B disagreement", "C": "C + effect/transition novelty", "D": "D + transfer library"}[arm]); data.setdefault(cls, {})[arm] = dict(x=xs, y=ys)
        ax.set_xlabel("added wrench play (thousand simulated ticks)"); ax.set_title(f"world-model error at 30 ticks, {cls} rollouts", fontsize=9, color=INK); ax.set_ylabel("rot/30° + pos/5 cm")
    axs[0].legend(frameon=False, fontsize=8); save(fig, "rq2", data)


def fig_failures(ctrls, man):
    from failures210 import classify
    R = common(ctrls, man)
    if not R:
        skipped.append("failures"); return
    cls = ["flip never tipped", "tipped to the wrong pose", "turn knocked over", "position not reached", "close but not held", "no progress", "object lost", "safety stop", "other"]; fig, ax = plt.subplots(figsize=(8.5, 0.6 + 0.5 * len(R))); data = {}
    for j, (c, T) in enumerate(R.items()):
        cnt = {k: 0 for k in cls}
        for r in T.values():
            k = classify(r)
            if k in cnt:
                cnt[k] += 1
        left = 0
        for i, k in enumerate(cls):
            ax.barh(j, cnt[k], left=left, color=(SLOTS + ["#b5b3ad"])[i], edgecolor=SURF, linewidth=1.5, label=k if j == 0 else None); left += cnt[k]
        data[c] = cnt
    ax.set_yticks(range(len(R))); ax.set_yticklabels([short(c) for c in R], fontsize=8); ax.set_xlabel(f"failed valid trials (of {len(next(iter(R.values())))} identical trials per controller)"); ax.grid(axis="x", color=GRID); ax.grid(axis="y", visible=False); ax.legend(frameon=False, fontsize=7, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.35)); save(fig, "failures", data)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--manifest", default="dev"); ap.add_argument("--ctrl", nargs="+", default=["base29", "c3"]); a = ap.parse_args()
    fig_family(a.ctrl, a.manifest); fig_wm(); fig_shadow(); fig_fixtures(a.ctrl, a.manifest); fig_rq2(); fig_failures(a.ctrl, a.manifest)
    print("made", made, "skipped", skipped)
