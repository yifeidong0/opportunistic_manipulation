"""Markdown tables for the Phase 5.5 documents generated from tab55 / fail55 JSON (no hand-copied numbers).
  python scripts/v55/mdtab55.py summary <tab55.json> <tag=label> ...  |  pairs <tab55.json>  |  fail <fail55.json> <tag=label> ..."""
import json, sys

NAMES = {"T0": "T0 teacher (privileged)", "T1a": "T1 teacher (privileged)", "T1": "T1 teacher (privileged)", "T0ext": "T0, 24 decisions (privileged)", "Full54": "Full54 MPC, 5.4 limits", "Full54ext": "Full54 MPC, 24 dec.", "Bnew_all": "B-newdata MPC, 24 dec.", "Bnew_all_orig": "B-newdata MPC, 5.4 limits",
         "Bcomb2_all": "B-combined MPC, 24 dec.", "Bcomb2_all_orig": "B-combined MPC, 5.4 limits", "Bfinal": "B-final MPC, 24 dec.", "Bfinal_orig": "B-final MPC, 5.4 limits", "A_DP_S1": "Diffusion Policy S", "A_DP_SR1": "Diffusion Policy SR", "A_DP_DA1": "Diffusion Policy DA", "A_BC_S1": "BC control (S data)", "T0rec1": "T0 teacher from the disturbed state (privileged)"}


def main():
    mode, f = sys.argv[1], sys.argv[2]; D = json.loads(open(f).read()); args = sys.argv[3:]
    if mode == "summary":
        S = D["summary"]; tags = [a.split("=")[0] for a in args] or list(S)
        print("| Arm | Reorientation | Reposition | Repose | Total | Physical losses |"); print("|---|---|---|---|---|---|")
        for t in tags:
            if t not in S:
                continue
            c = lambda k: f"{S[t][k]['success']}/{S[t][k]['n']}" if k in S[t] else "–"
            print(f"| {NAMES.get(t, t)} | {c('reorient')} | {c('reposition')} | {c('repose')} | {c('all')} | {S[t]['all']['lost']} |")
    elif mode == "pairs":
        print("| Comparison (A vs B) | Common trials | A | B | A only / B only | Sign test p | Difference, 95 % root bootstrap |"); print("|---|---|---|---|---|---|---|")
        for k, x in D["paired"].items():
            if x:
                a, b = k.split(":"); print(f"| {NAMES.get(a, a)} vs {NAMES.get(b, b)} | {x['n']} | {x['a']} | {x['b']} | {x['a_only']} / {x['b_only']} | {x['sign_p']:.3f} | {x['diff_pp']:+.1f} pp [{x['ci95_pp'][0]:+.1f}, {x['ci95_pp'][1]:+.1f}] |")
    elif mode == "fail":
        cls = ("physical_loss", "wrong_face", "unintended_face", "precision_miss", "no_progress", "other"); tags = [a.split("=")[0] for a in args] or list(D)
        print("| Arm | Trials | Successes | " + " | ".join(c.replace("_", " ") for c in cls) + " |"); print("|---|---|---|" + "---|" * len(cls))
        for t in tags:
            if t in D:
                print(f"| {NAMES.get(t, t)} | {D[t]['n']} | {D[t]['success']} | " + " | ".join(str(D[t]['classes'][c]) for c in cls) + " |")


if __name__ == "__main__":
    main()
