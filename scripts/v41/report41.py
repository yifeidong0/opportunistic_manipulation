"""Phase 4.1 tables from the offline gate records (results/phase_4_1/analysis/gate/<set>__<tag>.json) and the screening verdict
(analysis/screen41.json) -> results/phase_4_1/analysis/tables41.md (markdown blocks pasted into RESULTS_41.md / REPORT_41.md).
  python3 scripts/v41/report41.py"""
import json, sys
from pathlib import Path



def headline(r, cond=None):
    """Copy of gate41.headline (kept torch-free so the report runs under the system python)."""
    cond = cond or (list(r["conds"])[0]); c = r["conds"][cond]; s = c["summary"]; rk = c.get("ranking", {}).get("all", {}); m = c.get("mode", {})
    return dict(cond=cond, n=s["all"]["n"], rot40_face=s.get("face", {}).get("rot40"), rot40_noface=s.get("noface", {}).get("rot40"), rot40=s["all"]["rot40"], pos40=s["all"]["pos40"], best=s["all"]["best"], spread=s["all"]["spread"], nll=s["all"]["nll"], invalid=s["all"]["invalid"], face_recall=s.get("face", {}).get("face_recall"), land1=s.get("face", {}).get("land1"),
                mode_f1=m.get("mode_f1"), kin_f1=m.get("kin_f1"), evt_f1=m.get("evt_f1"), rel_f1=m.get("rel_macro_f1"), rho=rk.get("rho"), regret=rk.get("regret"), top1=rk.get("top1"), top3=rk.get("top3"), groups=rk.get("groups"))

G = Path("results/phase_4_1/analysis/gate"); OUT = Path("results/phase_4_1/analysis/tables41.md")
LAB = dict(nomotion="No motion", l1_38b="Historical ensemble L1 (anchor's; 3.8 roots F+Fd)", l1_G2_s0="Ensemble L1 fine-tuned on 3.11 play", A0="A0 3.12-style DiT, future-only (8 anchors, natural horizon)", A1="A1 fixed 40-tick dense horizon", A2="A2 + flat nine-label head", A3="A3 + factorized mode heads",
           A4="A4 mode-first, teacher-forced modes", A5="A5 predicted-mode conditioning", A6="A6 scheduled mode mixing", A7="A7 + local contact-patch tokens", A8="A8 A7 without pooled geometry", A9="A9 + transition-cell sampler", A10="A10 + matched counterfactual data", A11="A11 + physics auxiliaries")
ORDER = ["nomotion", "l1_38b", "l1_G2_s0"] + [f"A{i}" for i in range(12)] + [f"A{i}_p" for i in range(12)]


def fmt(x, d=1):
    return "–" if x is None else (f"{x:.{d}f}" if isinstance(x, float) else str(x))


def table(setname):
    rows = []
    for f in sorted(G.glob(f"{setname}__*.json")):
        r = json.loads(f.read_text()); tag = r["tag"]
        for cond in r["conds"]:
            h = headline(r, cond); s = r["conds"][cond]["summary"]; m = r["conds"][cond].get("mode", {}); rk = r["conds"][cond].get("ranking", {})
            rows.append((tag, cond, h, s, m, rk, r))
    rows.sort(key=lambda x: (ORDER.index(x[0].replace("_p", "")) if x[0].replace("_p", "") in ORDER else 99, x[0], x[1] != "pred"))
    L = [f"### Set `{setname}`", "", "| model | cond | n | rot40 all / face / no-face (°) | rot10 / rot20 all (°) | pos40 (cm) | closest | spread | land1 (face) | face recall | NLL | invalid | mode F1 (rel / kin / evt) | timing MAE rel / piv / loss (ticks) | rank ρ / regret (°) / top-1 / top-3 (groups) | s |", "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for tag, cond, h, s, m, rk, r in rows:
        tm = m.get("timing", {}); t = lambda k: fmt((tm.get(k) or {}).get("timing_mae_ticks")); a = rk.get("all", {})
        L.append(f"| {LAB.get(tag.replace('_p', ''), tag)}{' (12k)' if tag.endswith('_p') else ''} | {cond} | {h['n'] if 'n' in h else s['all']['n']} | {fmt(h['rot40'])} / {fmt(h['rot40_face'])} / {fmt(h['rot40_noface'])} | {fmt(s['all']['rot10'])} / {fmt(s['all']['rot20'])} | {fmt(h['pos40'])} | {fmt(h['best'])} | {fmt(h['spread'])} | {fmt(h['land1'], 2)} | {fmt(h['face_recall'], 2)} | {fmt(h['nll'], 2)} | {fmt(h['invalid'], 3)} | {fmt(h['mode_f1'], 2)} ({fmt(h['rel_f1'], 2)} / {fmt(h['kin_f1'], 2)} / {fmt(h['evt_f1'], 2)}) | {t('release')} / {t('pivot')} / {t('loss')} | {fmt(h['rho'], 2)} / {fmt(h['regret'])} / {fmt(h['top1'], 2)} / {fmt(h['top3'], 2)} ({h['groups']}) | {fmt(r.get('pred_s'), 0)} |")
    nm = [x for x in rows if x[0] == "nomotion"]
    if nm:
        s = nm[0][3]; L.append(f"\nNo-motion reference: rot40 all {fmt(s['all']['nm_rot40'])}°, face {fmt(s.get('face', {}).get('nm_rot40'))}°, no-face {fmt(s.get('noface', {}).get('nm_rot40'))}°, pos40 {fmt(s['all']['nm_pos40'])} cm; n = {s['all']['n']} chunks (face {s.get('face', {}).get('n')}).")
    return "\n".join(L) + "\n"


def screen():
    f = G.parent / "screen41.json"
    if not f.exists():
        return ""
    P = json.loads(f.read_text()); L = ["### Screening verdict (Gate B rule vs A0; see gate41.py)", "", "| rank | variant | promising | Δ face rot40 (rel.) | Δ regret (rel.) | Δ ρ | mode F1 | criteria face / F1 / rank | score |", "|---:|---|---|---:|---:|---:|---:|---|---:|"]
    for i, t in enumerate(P["order"]):
        r = P["rows"][t]; c = r["criteria"]; L.append(f"| {i + 1} | {LAB.get(t, t)} | {'yes' if r['promising'] else 'no'} | {r['d_face'] * 100:+.1f} % | {r['d_regret'] * 100:+.1f} % | {r['d_rho']:+.2f} | {fmt(r['mode_f1'], 2)} | {int(c['face'])} / {int(c['f1'])} / {int(c['rank'])} | {r['score']:+.2f} |")
    L.append(f"\nPromoted ({P['n_promoted']}): {', '.join(P['promoted'])}.\n"); return "\n".join(L)


def main():
    parts = [f"# Phase 4.1 offline tables (generated by scripts/v41/report41.py)\n"]
    for s in ("screen", "promo", "test"):
        if list(G.glob(f"{s}__*.json")):
            parts.append(table(s))
    parts.append(screen()); OUT.write_text("\n".join(parts)); print(OUT, "written;", sum(1 for _ in G.glob("*.json")), "gate records")


if __name__ == "__main__":
    main()
