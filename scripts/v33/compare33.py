"""Phase 3.3 same-trial comparison video: the Phase 3.2 method (baseline, w32 records of the 3.2 benchmark run) and the Phase 3.3 method on the SAME
benchmark trials (same scene, grasp, saved-state procedure), side by side, synchronised per slot (longest of the two, cap 600 ticks), 0.4 s white
separators, 1.0x. Slots: trials where only the 3.3 method succeeds, then trials where only the baseline succeeds (honest regressions), in the
proportion of the discordant counts (at least 1/3 regressions when available); tools round robin. Curated qualitative evidence, never a rate.
  python scripts/v33/compare33.py --ctrl m33 --n 15 -> results/phase_3_3/videos/compare/{left,right}.json, jobs/p33_compare.txt"""
import argparse, glob, json
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument("--ctrl", default="m33"); ap.add_argument("--n", type=int, default=15); ap.add_argument("--out", default="results/phase_3_3/videos/compare"); ap.add_argument("--set", default="bench"); ap.add_argument("--ref-dir", default="results/phase_3_2/eval/w32/physical"); ap.add_argument("--ref-label", default="Baseline — Phase 3.2 method"); ap.add_argument("--ref-man", default="p32"); ap.add_argument("--jobs", default="jobs/p33_compare.txt"); a = ap.parse_args()
B = {Path(f).stem: json.loads(Path(f).read_text()) for f in glob.glob(f"{a.ref_dir}/*.json")}
N = {Path(f).stem: json.loads(Path(f).read_text()) for f in glob.glob(f"results/phase_3_3/eval/{a.set}/{a.ctrl}/physical/*.json")}
ok = lambda r: r and not r.get("acquisition_failed") and not r.get("invalid_start") and r.get("log")
both = [i for i in N if ok(N[i]) and ok(B.get(i))]; up = [i for i in both if N[i]["success"] and not B[i]["success"]]; down = [i for i in both if B[i]["success"] and not N[i]["success"]]


def rr(ids):
    by = {}
    for i in sorted(ids):
        by.setdefault(N[i]["tool"], []).append(i)
    out = []
    while any(by.values()):
        for k in sorted(by):
            if by[k]:
                out.append(by[k].pop(0))
    return out


n_down = min(len(down), max(a.n // 3, round(a.n * len(down) / max(len(up) + len(down), 1)))); n_up = min(len(up), a.n - n_down); sel = rr(up)[:n_up] + rr(down)[:n_down]
shown = lambda r: min(len(r["log"]["q"]), 601); ticks = [max(shown(B[i]), shown(N[i])) for i in sel]; O = Path(a.out); O.mkdir(parents=True, exist_ok=True)
E = "env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=2"; L = []
for side, R_, man, lab in (("left", B, a.ref_man, a.ref_label), ("right", N, "p33", "Ours — Phase 3.3 method")):
    d = R_ is B and a.ref_dir or f"results/phase_3_3/eval/{a.set}/{a.ctrl}/physical"
    sp = dict(cols=1, cap=600, slot_caps=[t - 1 for t in ticks], slot_ticks=ticks, speed=1.0, slots=[[dict(rec=f"{d}/{i}.json", manifest=man, style="slimforce", label=lab, cap=t - 1)] for i, t in zip(sel, ticks)], trial_ids=sel)
    f = O / f"{side}.json"; f.write_text(json.dumps(sp)); L += [f"p33v_cmp_{side}_{k} 3G -- {E} python scripts/v33/video33.py grid --spec {f} --out {O / (side + '.mp4')} --only {k}" for k in range(len(sel))]
(O / "manifest.json").write_text(json.dumps(dict(ctrl=a.ctrl, n_up_available=len(up), n_down_available=len(down), n_both_valid=len(both), shown_up=n_up, shown_down=n_down, trials=sel, ticks=ticks, encoded_s=round(sum(ticks) / 10 + 0.4 * (len(sel) - 1), 1)), indent=1))
Path(a.jobs).write_text("".join(x + "\n" for x in L)); print(len(sel), "slots;", n_up, "3.3-only wins,", n_down, "baseline-only wins;", round(sum(ticks) / 10 + 0.4 * (len(sel) - 1)), "s;", len(L), "jobs")
