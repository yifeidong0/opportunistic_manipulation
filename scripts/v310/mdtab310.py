"""Markdown tables for RESULTS_310 §2 from results/phase_3_10/analysis/summary310.json (no hand transcription).
  python3 scripts/v310/mdtab310.py [panel ...]   (default: dev_face dev_nonface)"""
import json, sys
from pathlib import Path

S = json.loads(Path("results/phase_3_10/analysis/summary310.json").read_text())
NAME = {"anchor310": "anchor310 (frozen Phase 3.9 controller)", "mpc310": "mpc310 (no route step)", "flat310": "flat310 (no macro-model shortlist)", "ours310_ft": "ours310_ft (fine-tuned, physical loss)",
        "ours310": "ours310 (fine-tuned + ranking loss)", "oracle310": "oracle310 (PRIVILEGED simulated ranking of the same pool)"}
ORDER = ["anchor310", "mpc310", "flat310", "ours310_ft", "ours310", "oracle310"]
TAX = [("timeout: partial progress", "partial progress"), ("timeout: no progress", "no progress"), ("timeout: no contact", "no contact"), ("object lost", "lost"), ("workspace stop", "workspace stop"), ("unsafe force", "unsafe force")]


def pfmt(p):
    return "< 0.001" if p < 0.001 else f"{p:.3f}" if p < 0.1 else f"{p:.2f}"


def panel(pn):
    d = S["panels"].get(pn, {}); n_exp = next(iter(d.values()))["n_expected"] if d else 0; out = [f"**{pn}** ({n_exp} trials)", "", "| arm | status | settled successes / valid | object lost / valid | successes / all records | failure classes (valid trials) |", "|---|---|---|---|---|---|"]
    for c in [c for c in ORDER if c in d]:
        s = d[c]; t = s.get("taxonomy", {}); tx = ", ".join(f"{n} {t[k]}" for k, n in TAX if t.get(k))
        out.append(f"| {NAME[c]} | {s['status']} | {s['success']} / {s['n_valid']} | {s['lost']} | {s['success_all_records']} / {s['n_records']} | {tx} |")
    rows = [(c, S["contrasts"].get(f"{pn}:{c}"), S.get("contrasts_all_records", {}).get(f"{pn}:{c}")) for c in ORDER if c != "anchor310" and f"{pn}:{c}" in S["contrasts"]]
    if rows:
        out += ["", "| contrast vs anchor310 (exact two-sided McNemar) | trials valid under both | anchor / arm successes | arm-only / anchor-only | p | all records: trials, arm-only / anchor-only, p |", "|---|---|---|---|---|---|"]
        for c, ct, ca in rows:
            out.append(f"| {c} | {ct['n']} | {ct['a']} / {ct['b']} | {ct['b_only']} / {ct['a_only']} | {pfmt(ct['p'])} | " + (f"{ca['n']}, {ca['b_only']} / {ca['a_only']}, {pfmt(ca['p'])}" if ca else "–") + " |")
    return "\n".join(out)


if __name__ == "__main__":
    print(f"(generated from summary310.json, updated {S['updated']})\n")
    print("\n\n".join(panel(p) for p in (sys.argv[1:] or ["dev_face", "dev_nonface"])))
