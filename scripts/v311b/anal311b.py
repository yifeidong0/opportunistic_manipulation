"""Phase 3.11b analysis: offline world-model metrics and closed-loop success of Ours by play-data size; tables (Markdown + JSON) and figures.
Closed loop: records under results/phase_3_11b/eval/ours_<x>; references on the same 160 scenes = registered ours311 (FINAL311 records, crash
reruns from eval/final_fix) and anchor311. Valid = not invalid_start and init ok (final311.py rule). Pairs = scenes valid and recorded for both.
Partial arms are labelled with n / 160. Exact McNemar (two-sided binomial on discordant pairs); Holm over the two registered contrasts.
  python scripts/v311b/anal311b.py  -> results/phase_3_11b/analysis/scale311b.{json,md}, results/phase_3_11b/figures/*.png"""
import json, math, os
from pathlib import Path

import numpy as np
from scipy.stats import norm
from scipy.stats import binomtest

A = Path("results/phase_3_11b/analysis"); FIG = Path("results/phase_3_11b/figures"); FIG.mkdir(parents=True, exist_ok=True)
LAD = [("x0p01", 0.01), ("x0p1", 0.1), ("x0p5", 0.5), ("x1", 1.0), ("x2", 2.0), ("x10", 10.0), ("x100", 100.0)]
LAB = {k: "×" + (f"{v:g}") for k, v in LAD}
MODEL = {k: (f"results/phase_3_11b/models/l1_{k}" if k != "x100" else "results/phase_3_8/models/l1_38b_all") for k, _ in LAD}
REFS = {"hist38b": "historical l1_38b (2.66 M ticks, fixture-leaning play only)", "g2ft": "l1_G2_s0 (l1_38b fine-tuned on Phase 3.11 dual-graph play)"}
IDS = Path("docs/cross_effector_wm_3_11b/THIRD311b_ids.txt").read_text().split()
MAN = {t["id"]: t for t in json.loads(Path("docs/cross_effector_wm_3_11/MANIFEST_311_final.json").read_text())["trials"]}
J = lambda f: json.loads(Path(f).read_text()) if Path(f).exists() else None


def ticks(k):
    s = J(Path(MODEL[k]) / "subset.json")
    if s:
        return s["ticks_loaded"], s.get("ticks_train")
    m = J(Path(MODEL[k]) / "data_manifest.json"); return (m["ticks"], None) if m else (None, None)


def recs(d, fill=None):
    out = {}
    for i in IDS:
        f = Path(d) / f"{i}.json"
        if not f.exists() and fill:
            f = Path(fill) / f"{i}.json"
        if f.exists():
            try:
                out[i] = json.loads(f.read_text())
            except Exception:
                pass
    return out


valid = lambda r: not r.get("invalid_start") and r.get("init_status", "ok") == "ok"
face = lambda i: "transition" in MAN[i]["task_class"]


def wilson(k, n, z=1.96):
    if n == 0:
        return (None, None)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return (100 * (c - h), 100 * (c + h))


def arm_summary(R):
    v = {i: r for i, r in R.items() if valid(r)}; s = sum(bool(r["success"]) for r in v.values()); n = len(v)
    fv = [i for i in v if face(i)]
    return dict(records=len(R), valid=n, success=s, rate=round(100 * s / n, 1) if n else None, ci=[round(x, 1) if x is not None else None for x in wilson(s, n)],
                lost=sum(r.get("reason") == "cube_lost" for r in v.values()), face_valid=len(fv), face_success=sum(bool(v[i]["success"]) for i in fv),
                by_stratum={st: [sum(bool(r["success"]) for i, r in v.items() if MAN[i]["stratum311"] == st), sum(1 for i in v if MAN[i]["stratum311"] == st)] for st in ("id", "instance_ood", "category_ood")},
                wall_h=round(sum(r.get("wall_s", 0) or 0 for r in R.values()) / 3600, 2))


def paired(X, Y):
    ii = [i for i in IDS if i in X and i in Y and valid(X[i]) and valid(Y[i])]
    b = sum(bool(X[i]["success"]) and not Y[i]["success"] for i in ii); c = sum(bool(Y[i]["success"]) and not X[i]["success"] for i in ii)
    p = binomtest(b, b + c, 0.5).pvalue if b + c else 1.0
    return dict(n=len(ii), x=sum(bool(X[i]["success"]) for i in ii), y=sum(bool(Y[i]["success"]) for i in ii), x_only=b, y_only=c, p=round(p, 4),
                lost_x=sum(X[i].get("reason") == "cube_lost" for i in ii), lost_y=sum(Y[i].get("reason") == "cube_lost" for i in ii))


def main():
    out = dict(ladder={}, refs={}, closed={}, contrasts={})
    for k, x in LAD + [(r, None) for r in REFS]:
        row = dict(factor=x)
        if x is not None:
            row["ticks_loaded"], row["ticks_train"] = ticks(k)
        for part in ("val38", "play311", "rank311"):
            d = J(A / part / f"{k}.json")
            if d is None:
                continue
            if part == "val38":
                row["val38"] = {rg: {h: d[rg][h] for h in d[rg]} for rg in ("contact", "all") if rg in d}
            elif part == "play311":
                m = list(d["models"].values())[0] if d.get("models") else None
                if m:
                    row["play311"] = dict(face=m["rot_end_face"], nonface=m["rot_end_nonface"], pos=m["pos_end_cm"], one=m["one_step_rot"], nm=m.get("no_motion_rot"), nm_face=m.get("no_motion_rot_face"))
            else:
                rk = d.get("ranking", {}).get("models") if d else None
                if rk:
                    row["rank311"] = list(rk.values())[0]
        (out["ladder"] if x is not None else out["refs"])[k] = row
    R = {k: recs(f"results/phase_3_11b/eval/ours_{k}") for k, _ in LAD}
    R["ours311_registered"] = recs("results/phase_3_11/eval/final/ours311", "results/phase_3_11/eval/final_fix/ours311"); R["anchor311"] = recs("results/phase_3_11/eval/final/anchor311")
    for k, r in R.items():
        out["closed"][k] = arm_summary(r)
    for a_, b_ in (("x10", "x1"), ("x100", "x10")):
        out["contrasts"][f"{a_}_vs_{b_}"] = paired(R[a_], R[b_])
    ps = sorted((v["p"], k) for k, v in out["contrasts"].items()); m = len(ps)
    for j, (p, k) in enumerate(ps):
        out["contrasts"][k]["p_holm"] = round(min(1.0, max(p * (m - jj) for jj, (pp, kk) in enumerate(ps[:j + 1]))), 4)
    for k, _ in LAD:
        out["contrasts"][f"{k}_vs_ours311_registered"] = paired(R[k], R["ours311_registered"]); out["contrasts"][f"{k}_vs_x100"] = paired(R[k], R["x100"]) if k != "x100" else None
    # secondary: logistic trend of success on log10(factor) over all complete-or-partial ladder rows (descriptive)
    X = []; Y = []
    for k, x in LAD:
        for i, r in R[k].items():
            if valid(r):
                X.append(math.log10(x)); Y.append(int(bool(r["success"])))
    if len(set(X)) > 1:
        b, se = logit(np.array(X), np.array(Y))
        out["trend"] = dict(slope_per_decade=round(float(b[1]), 4), se=round(float(se[1]), 4), p=float(2 * norm.sf(abs(b[1] / se[1]))), n=len(Y))
    t = A / "scale311b.json"; tmp = t.with_suffix(".tmp"); tmp.write_text(json.dumps(out, indent=1)); os.replace(tmp, t)
    md(out); figs(out); print(json.dumps(out["closed"], indent=0)[:3000])


def logit(x, y, it=50):
    # two-parameter logistic regression by Newton-Raphson; Wald standard errors (statsmodels is not installed)
    Xm = np.stack([np.ones_like(x), x], 1); b = np.zeros(2)
    for _ in range(it):
        p = 1 / (1 + np.exp(-Xm @ b)); H = Xm.T @ (Xm * (p * (1 - p))[:, None]); b = b + np.linalg.solve(H, Xm.T @ (y - p))
    p = 1 / (1 + np.exp(-Xm @ b)); H = Xm.T @ (Xm * (p * (1 - p))[:, None])
    return b, np.sqrt(np.diag(np.linalg.inv(H)))


def f1(x, d=1):
    return "–" if x is None else f"{x:.{d}f}"


def md(o):
    L = ["# Phase 3.11b scaling tables (generated by scripts/v311b/anal311b.py)", "", "## Offline world-model error", "",
         "| data | ticks (loaded) | val38 contact h10 rot (°) | val38 contact h20 rot (°) | val38 all h20 rot (°) / pos (cm) | play311 support change median / mean (°) | play311 elsewhere mean (°) | ranking ρ | top-1 regret (°) |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    rows = [(LAB[k], v) for k, v in o["ladder"].items()] + [(REFS[k], v) for k, v in o["refs"].items()]
    nm = None
    for lab, v in rows:
        c = v.get("val38", {}).get("contact", {}); al = v.get("val38", {}).get("all", {}); p = v.get("play311"); rk = v.get("rank311") or {}
        nm = nm or (c, al, p)
        L.append(f"| {lab} | {v.get('ticks_loaded') or '–':,} | {f1(c.get('h10', {}).get('rot_mean'))} | {f1(c.get('h20', {}).get('rot_mean'))} | {f1(al.get('h20', {}).get('rot_mean'))} / {f1(al.get('h20', {}).get('pos_cm_mean'), 2)} | "
                 f"{f1(p['face']['median']) if p else '–'} / {f1(p['face']['mean']) if p else '–'} | {f1(p['nonface']['mean']) if p else '–'} | {f1(rk.get('rank_rho'), 3)} | {f1(rk.get('rank_regret'))} |" if isinstance(v.get('ticks_loaded'), int) else
                 f"| {lab} | – | {f1(c.get('h10', {}).get('rot_mean'))} | {f1(c.get('h20', {}).get('rot_mean'))} | {f1(al.get('h20', {}).get('rot_mean'))} / {f1(al.get('h20', {}).get('pos_cm_mean'), 2)} | {f1(p['face']['median']) if p else '–'} / {f1(p['face']['mean']) if p else '–'} | {f1(p['nonface']['mean']) if p else '–'} | {f1(rk.get('rank_rho'), 3)} | {f1(rk.get('rank_regret'))} |")
    any_v = next((v for v in o["ladder"].values() if v.get("val38")), None)
    if any_v:
        c = any_v["val38"]["contact"]; al = any_v["val38"]["all"]
        L.append(f"| no-motion | – | {f1(c['h10']['nm_rot_mean'])} | {f1(c['h20']['nm_rot_mean'])} | {f1(al['h20']['nm_rot_mean'])} / {f1(al['h20']['nm_pos_cm_mean'], 2)} | see Phase 3.11: 90.1 / 89.3 | 32.0 | – | – |")
    L += ["", "## Closed loop: Ours by world-model data (160 FINAL311 scenes, seed 0)", "", "| arm | records / 160 | valid | success (%) [Wilson 95 %] | lost | support-change tasks | ID / unseen inst. / unseen cat. | worker-h |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for k, v in o["closed"].items():
        b = v["by_stratum"]; L.append(f"| {LAB.get(k, k)} | {v['records']} | {v['valid']} | {v['success']} ({f1(v['rate'])} %) [{f1(v['ci'][0])}, {f1(v['ci'][1])}] | {v['lost']} | {v['face_success']} / {v['face_valid']} | {b['id'][0]}/{b['id'][1]} · {b['instance_ood'][0]}/{b['instance_ood'][1]} · {b['category_ood'][0]}/{b['category_ood'][1]} | {v['wall_h']} |")
    L += ["", "## Paired contrasts (exact McNemar; registered: ×10 vs ×1 and ×100 vs ×10, Holm)", "", "| contrast | pairs | successes (first vs second) | discordant | p | Holm p | lost |", "|---|---:|---:|---:|---:|---:|---:|"]
    for k, v in o["contrasts"].items():
        if v:
            L.append(f"| {k} | {v['n']} | {v['x']} vs {v['y']} | {v['x_only']} / {v['y_only']} | {v['p']} | {v.get('p_holm', '–')} | {v['lost_x']} vs {v['lost_y']} |")
    if o.get("trend"):
        L += ["", f"Secondary (descriptive): logistic regression of success on log10(data factor) over all ladder records: {json.dumps(o['trend'])}"]
    (A / "scale311b.md").write_text("\n".join(L) + "\n")


def figs(o):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    lad = [(k, o["ladder"][k]) for k, _ in LAD]; xs = lambda key: [(v["ticks_loaded"], key(v)) for k, v in lad if v.get("ticks_loaded") and key(v) is not None]
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.2))
    for h, c in (("h1", "#9bb7d4"), ("h5", "#5b8db8"), ("h10", "#2f5f8f"), ("h20", "#132f4f")):
        p = xs(lambda v: v.get("val38", {}).get("contact", {}).get(h, {}).get("rot_mean"))
        if p:
            ax[0].plot(*zip(*p), "o-", color=c, label=f"{h[1:]} ticks")
            nmv = [v["val38"]["contact"][h]["nm_rot_mean"] for k, v in lad if v.get("val38")]
            ax[0].axhline(nmv[0], color=c, ls=":", lw=1)
    ax[0].set_xscale("log"); ax[0].set_title("In-distribution: contact ticks, rotation error"); ax[0].set_xlabel("training ticks"); ax[0].set_ylabel("deg (dotted: no motion)"); ax[0].legend(fontsize=8)
    for key, lab, c in (("median", "support change, median", "#b5452f"), ("mean", "support change, mean", "#e08a5a")):
        p = xs(lambda v: v.get("play311", {}).get("face", {}).get(key) if v.get("play311") else None)
        if p:
            ax[1].plot(*zip(*p), "o-", color=c, label=lab)
    p = xs(lambda v: v["play311"]["nonface"]["mean"] if v.get("play311") else None)
    if p:
        ax[1].plot(*zip(*p), "o-", color="#666", label="no support change, mean")
    ax[1].axhline(89.3, color="#e08a5a", ls=":", lw=1); ax[1].axhline(32.0, color="#666", ls=":", lw=1)
    ax[1].set_xscale("log"); ax[1].set_title("Held-out Phase 3.11 play: settled rotation error"); ax[1].set_xlabel("training ticks"); ax[1].set_ylabel("deg (dotted: no motion)"); ax[1].legend(fontsize=8)
    pts = [(o["ladder"][k]["ticks_loaded"], o["closed"][k]) for k, _ in LAD if o["ladder"][k].get("ticks_loaded") and o["closed"][k]["valid"]]
    if pts:
        x = [a for a, _ in pts]; y = [b["rate"] for _, b in pts]; lo = [b["rate"] - b["ci"][0] for _, b in pts]; hi = [b["ci"][1] - b["rate"] for _, b in pts]
        ax[2].errorbar(x, y, yerr=[lo, hi], fmt="o-", color="#1f6f50", capsize=3, label="Ours with ladder world model")
        for (a, b), (k, _) in zip(pts, [l for l in LAD if o["ladder"][l[0]].get("ticks_loaded") and o["closed"][l[0]]["valid"]]):
            ax[2].annotate(f"{b['records']}/160" if b["records"] < 160 else "", (a, b["rate"]), fontsize=7, xytext=(3, -10), textcoords="offset points")
        for ref, c, lab in (("ours311_registered", "#8a5a00", "Ours as registered (l1_38b + l1_G2_s0)"), ("anchor311", "#555", "historical anchor")):
            if o["closed"][ref]["valid"]:
                ax[2].axhline(o["closed"][ref]["rate"], color=c, ls="--", lw=1, label=lab)
    ax[2].set_xscale("log"); ax[2].set_title("Closed loop: success on 160 FINAL311 scenes"); ax[2].set_xlabel("training ticks of the world model"); ax[2].set_ylabel("success (%)"); ax[2].legend(fontsize=8)
    for a_ in ax:
        a_.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(FIG / "scale311b.png", dpi=130); plt.close(fig)


if __name__ == "__main__":
    main()
