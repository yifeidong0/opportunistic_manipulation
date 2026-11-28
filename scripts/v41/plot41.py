"""Phase 4.1 figures (torch-free): (1) screening learning curves of every variant (training denoising / mode loss from results/logs/g41_chain.log,
validation rot40 all / support-change from <model>/metrics.json logs); (2) Gate B bars per variant vs the ensemble baselines (support-change
rot40, ranking regret, mode F1) from results/phase_4_1/analysis/gate/screen__*.json. -> results/phase_4_1/analysis/figures/{curves41,gateB41}.png
  python3 scripts/v41/plot41.py"""
import json, re, sys
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, "scripts/v41")
from report41 import headline, LAB

M = Path("results/phase_4_1/models"); G = Path("results/phase_4_1/analysis/gate"); OUT = Path("results/phase_4_1/analysis/figures"); OUT.mkdir(parents=True, exist_ok=True)


def train_curves():
    """Per model dir: steps, fut loss, mode loss parsed from the chain log (train lines follow a '[chain41] train X -> out' header)."""
    cur = None; rows = {}
    for f in ("results/logs/g41_chain.log", "results/logs/g42_chain.log"):
        if not Path(f).exists():
            continue
        for line in open(f):
            m = re.match(r"\[chain4\d\] .* train (\S+) -> (\S+)", line) or re.match(r"\[chain42\] .* train (\S+) \(", line)
            if m:
                cur = Path(m.group(2) if m.lastindex == 2 else m.group(1)).name; rows.setdefault(cur, {}); continue
            if cur and line.startswith('{"step"') and '"lr"' in line:
                try:
                    d = json.loads(line); rows[cur][d["step"]] = (d.get("fut"), d.get("mode"))
                except Exception:
                    pass
    return rows


def main():
    tc = train_curves(); models = sorted([p for p in M.iterdir() if (p / "metrics.json").exists()], key=lambda p: (len(p.name), p.name))
    if models:
        n = len(models); cols = 4; r = (n + cols - 1) // cols; fig, ax = plt.subplots(r, cols, figsize=(4 * cols, 2.8 * r), squeeze=False)
        for i, p in enumerate(models):
            a = ax[i // cols][i % cols]; mj = json.loads((p / "metrics.json").read_text()); log = mj.get("log", []); st = [l["step"] for l in log]; v_all = [l["val"]["all"]["rot40"] for l in log]; v_face = [l["val"]["face"]["rot40"] for l in log if "face" in l["val"]]
            nm = log[0]["val"]["all"]["nm_rot40"] if log else None; t = tc.get(p.name, {}); ks = sorted(k for k in t if t[k][0] is not None)
            if ks:
                a.plot(ks, [t[k][0] for k in ks], color="C0", lw=1, label="train ε-loss"); 
                if any(t[k][1] for k in ks):
                    a.plot(ks, [t[k][1] for k in ks], color="C2", lw=1, label="train mode loss")
            a2 = a.twinx(); a2.plot(st, v_all, "o-", color="C1", ms=3, label="val rot40 all"); a2.plot(st[:len(v_face)], v_face, "s-", color="C3", ms=3, label="val rot40 support change")
            if nm:
                a2.axhline(nm, color="0.5", ls="--", lw=1, label="no motion (all)")
            a.set_title(f"{p.name} ({mj.get('steps')} steps, {mj.get('wall_s', 0) / 60:.0f} min)", fontsize=8); a.set_xlabel("step", fontsize=7); a.set_ylabel("loss", fontsize=7); a2.set_ylabel("val error (°)", fontsize=7); a.tick_params(labelsize=7); a2.tick_params(labelsize=7); a.set_ylim(0, 1.2 if not any(t[k][1] for k in ks) else 3.5)
            if i == 0:
                h1, l1 = a.get_legend_handles_labels(); h2, l2 = a2.get_legend_handles_labels(); a.legend(h1 + h2, l1 + l2, fontsize=6, loc="upper right")
        for j in range(n, r * cols):
            ax[j // cols][j % cols].axis("off")
        fig.suptitle("Phase 4.1 screening runs: training losses (left axis) and 256-chunk validation errors (right axis, EMA weights, 4 samples)", fontsize=9); fig.tight_layout(); fig.savefig(OUT / "curves41.png", dpi=120); print("curves41.png", n, "models")
    recs = {}
    for f in sorted(G.glob("screen__*.json")):
        r = json.loads(f.read_text()); recs[r["tag"]] = headline(r, "pred" if "pred" in r["conds"] else None)
    if recs:
        tags = [t for t in ["nomotion", "l1_38b", "l1_G2_s0", "dit312_40k"] + [f"A{i}" for i in range(12)] + [f"A{i}_p" for i in range(12)] if t in recs]; x = np.arange(len(tags)); fig, ax = plt.subplots(1, 3, figsize=(14, 3.6))
        for i, (k, t) in enumerate((("rot40_face", "support-change rotation error at tick 40 (°), lower is better"), ("regret", "same-start top-1 regret (°), lower is better"), ("mode_f1", "factorized-mode macro-F1 (predicted modes), higher is better"))):
            v = [recs[t_][k] if recs[t_][k] is not None else 0 for t_ in tags]; c = ["0.6" if t_ == "nomotion" else ("C3" if t_.startswith("l1") else ("C1" if t_.startswith("dit312") else "C0")) for t_ in tags]; ax[i].bar(x, v, color=c); ax[i].set_xticks(x); ax[i].set_xticklabels(tags, rotation=60, fontsize=7); ax[i].set_title(t, fontsize=8); ax[i].grid(axis="y", alpha=0.3)
        fig.suptitle(f"Phase 4.1 Gate B screening set ({recs[tags[0]]['n']} held-out chunks, {recs[tags[0]]['groups']} sibling groups); grey = no motion, red = ensembles, orange = Phase 3.12 DiT (40k steps), blue = Phase 4.1 variants (3k steps)", fontsize=8); fig.tight_layout(); fig.savefig(OUT / "gateB41.png", dpi=120); print("gateB41.png", len(tags), "bars")


if __name__ == "__main__":
    main()
