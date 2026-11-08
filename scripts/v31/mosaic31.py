"""Section 9.2: the two final 3x3 mosaics (physical grasp / frozen tool), same pair ids in the same panel and slot, same slot durations.
Panels: rows reorientation / reposition / repose; columns seen grasp group A (the first seen grasp of each tool) / seen grasp group B (the second) /
held-out grasp families. Per panel >= N pairs with both records valid, stratified over the outcome mix (both success, physical only, frozen only,
both failure; round robin in that order while available), tools / objects / fixtures / grasps cycled inside each stratum; unique source id per
condition. Slot k duration d_k = the longest actual episode among the 18 matched episodes, capped at CAP ticks; encoded seconds at 0.6x =
sum(d_k / 0.6 / 10) + 0.4 (slots - 1); the slot count is raised until >= 1,200 s per mosaic (or the pool is exhausted).
  python scripts/v31/mosaic31.py --ctrl w31 [--cap 600 --min-slots 20] -> results/phase_3_1/videos/mosaic_{physical,frozen}_grasps_20min.json + jobs"""
import argparse, glob, json
from pathlib import Path

D = Path("docs/cross_effector_wm_3_1"); MAN = json.load(open(D / "MANIFEST_31.json")); FAM = ("reorientation", "reposition", "repose"); COLN = ["seen grasp A", "seen grasp B", "held-out grasp"]


def recs(ctrl, att):
    return {Path(f).stem: json.loads(Path(f).read_text()) for f in glob.glob(f"results/phase_3_1/eval/{ctrl}/{att}/*.json")}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ctrl", default="w31"); ap.add_argument("--cap", type=int, default=600); ap.add_argument("--min-slots", type=int, default=20); ap.add_argument("--target-s", type=float, default=1200.0); ap.add_argument("--out", default="results/phase_3_1/videos"); a = ap.parse_args()
    P = recs(a.ctrl, "physical"); F = recs(a.ctrl, "frozen"); seen = {}
    for key, gl in MAN["grasps"].items():
        tool, split = key.split("|")
        if split == "train":
            seen[tool] = gl
    def col_of(r):
        if r["grasp_split"] == "held_out":
            return 2
        return 0 if r["grasp_id"] == seen[r["tool"]][0] else 1
    pool = {}
    for i, r in P.items():
        f = F.get(i)
        if f is None or r.get("acquisition_failed") or r.get("invalid_start") or f.get("invalid_start") or not r.get("log") or not f.get("log"):
            continue
        key = (FAM.index(r["family"]), col_of(r)); mix = ("both_ok" if r["success"] and f["success"] else ("phys_only" if r["success"] else ("frozen_only" if f["success"] else "both_fail")))
        pool.setdefault(key, {}).setdefault(mix, []).append((i, r, f))
    chosen = {}; N = min(min(sum(len(v) for v in pool.get((fi, c), {}).values()) for fi in range(3) for c in range(3)), 10 ** 6)
    if N == 0:
        print("some panel has no valid pair yet:", {k: sum(len(v) for v in pool.get(k, {}).values()) for k in [(fi, c) for fi in range(3) for c in range(3)]}); return
    for fi in range(3):
        for c in range(3):
            strata = pool.get((fi, c), {}); order = ["both_ok", "phys_only", "frozen_only", "both_fail"]; out = []; used = set()
            for s in order:                                                        # cycle tools / objects / fixtures inside a stratum: sort by a rotating key
                strata[s] = sorted(strata.get(s, []), key=lambda x: (x[1]["tool"], x[1]["asset"], x[1]["n_fix"], x[0]))
            while len(out) < N and any(strata[s] for s in order):
                for s in order:
                    if strata[s] and len(out) < N:
                        x = strata[s].pop(0); out.append(x)
            chosen[(fi, c)] = out
    # slot durations: longest shown episode among the 18 matched episodes of the slot, capped
    def shown(r):
        return min(len(r["log"]["q"]), a.cap + 1)
    slots = []; enc = 0.0
    for k in range(N):
        eps = [chosen[(fi, c)][k] for fi in range(3) for c in range(3)]; dk = max(max(shown(r), shown(f)) for _, r, f in eps); slots.append(dk); enc += dk / 10 / 0.6
        if k + 1 >= a.min_slots and enc + 0.4 * k >= a.target_s:
            break
    n_slots = len(slots); enc_total = enc + 0.4 * (n_slots - 1); specs = {}
    for att, Rr in (("physical", P), ("frozen", F)):
        sl = []
        for k in range(n_slots):
            row = []
            for fi in range(3):
                for c in range(3):
                    i, r, f = chosen[(fi, c)][k]; row.append(dict(rec=f"results/phase_3_1/eval/{a.ctrl}/{att}/{i}.json", manifest="p31", style="slimforce", label=f"{FAM[fi]} · {COLN[c]}", cap=slots[k] - 1))
            sl.append(row)
        specs[att] = dict(cols=3, cap=a.cap, slot_caps=[s - 1 for s in slots], slot_ticks=list(slots), speed=0.6, title=f"Phase 3.1 {att}: rows reorientation / reposition / repose; columns seen grasp A / seen grasp B / held-out grasp families; {n_slots} matched slots", slots=sl, n_slots=n_slots, encoded_s=round(enc_total, 1), pair_ids=[[chosen[(fi, c)][k][0] for fi in range(3) for c in range(3)] for k in range(n_slots)])
    man = dict(ctrl=a.ctrl, n_slots=n_slots, slot_ticks=slots, encoded_s_per_mosaic=round(enc_total, 1), playback="0.6x (5 frames per 0.1 s tick at 30 fps)", separator_s=0.4, cap_ticks=a.cap, panels={f"{FAM[fi]}|{COLN[c]}": [dict(pair_id=chosen[(fi, c)][k][0], physical_ok=chosen[(fi, c)][k][1]["success"], frozen_ok=chosen[(fi, c)][k][2]["success"], tool=chosen[(fi, c)][k][1]["tool"], asset=chosen[(fi, c)][k][1]["asset"], n_fix=chosen[(fi, c)][k][1]["n_fix"], grasp=chosen[(fi, c)][k][1]["grasp_id"], family=FAM[fi], ticks_physical=len(chosen[(fi, c)][k][1]["log"]["q"]), ticks_frozen=len(chosen[(fi, c)][k][2]["log"]["q"])) for k in range(n_slots)] for fi in range(3) for c in range(3)},
               rule="paired selection, stratified by outcome mix (both success / physical only / frozen only / both failure, round robin), tools / objects / fixtures cycled; slot duration = longest matched episode (cap); curated visuals, never a rate", pool_sizes={f"{FAM[k[0]]}|{COLN[k[1]]}": {s: len(v) for s, v in strata.items()} for k, strata in pool.items()})
    O = Path(a.out); O.mkdir(parents=True, exist_ok=True); (O / "mosaic_manifest.json").write_text(json.dumps(man, indent=1)); E = "env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src"; L = []
    PD = O / "panels"; PD.mkdir(exist_ok=True); concat = []
    for att, sp in specs.items():
        sf = O / f"mosaic_{att}_grasps_20min.json"; sf.write_text(json.dumps(sp)); L += [f"p31v_mosaic_{att}_{k} 8G -- {E} python scripts/v31/video31.py grid --spec {sf} --out {O / f'mosaic_{att}_grasps_20min.mp4'} --only {k}" for k in range(n_slots)]
        concat.append(f"{E} python scripts/v31/video31.py concat --spec {sf} --out {O / f'mosaic_{att}_grasps_20min.mp4'}")
        for pi in range(9):                                                        # individual full-resolution panels: the same slots, one column, same slot timing
            fi, c = divmod(pi, 3); ps = dict(sp, cols=1, slots=[[row[pi]] for row in sp["slots"]], title=f"{FAM[fi]} · {COLN[c]} · {att}"); pf = PD / f"panel_{att}_{FAM[fi]}_{COLN[c].replace(' ', '-')}.json"; pf.write_text(json.dumps(ps)); pv = PD / (pf.stem + ".mp4")
            L += [f"p31v_panel_{att}_{pi}_{k} 6G -- {E} python scripts/v31/video31.py grid --spec {pf} --out {pv} --only {k}" for k in range(n_slots)]; concat.append(f"{E} python scripts/v31/video31.py concat --spec {pf} --out {pv}")
    (O / "mosaic_concat.sh").write_text("set -e\n" + "\n".join(concat) + "\n")
    jf = Path("jobs/p31_mosaics.txt"); jf.write_text("".join(x + "\n" for x in L)); Path(str(jf) + ".done").unlink(missing_ok=True)
    print(f"{n_slots} slots, encoded {enc_total:.0f} s per mosaic, slot ticks {slots}; pool per panel", {f"{FAM[k[0]][:5]}|{k[1]}": sum(len(v) for v in s.values()) for k, s in pool.items()}, ";", len(L), "render jobs")


if __name__ == "__main__":
    main()
