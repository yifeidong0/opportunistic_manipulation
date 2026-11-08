"""Phase 3.2 overall mosaics (physical grasp / frozen tool), same pair ids in the same panel and slot, same slot timing. Panels: rows reorientation /
reposition / repose; columns seen grasps with the conventional end exposed (T-handle, A-handle) / seen grasps with the unconventional end or both ends
exposed (T-head, A-head, T-mid) / held-out grasp families. Inside a panel: up to 3/4 of the slots from pairs with at least one success (both, then
physical-only, then frozen-only), the rest both-failure pairs; inside every stratum the TOOLS are taken round robin (then grasps, objects,
constraint types), so every tool category appears in every panel when it has an eligible pair. Slot length = longest of the 18 matched episodes (cap
600 ticks); slots are added until the encoded length reaches --target-s (default 1,560 s = 26 min) at 1.0x playback (original simulation speed).
  python scripts/v32/mosaic32.py --ctrl w32 -> results/phase_3_2/videos/mosaic_{physical,frozen}.json, mosaic_manifest.json, jobs/p32_mosaics.txt"""
import argparse, glob, json
from pathlib import Path

D = Path("docs/cross_effector_wm_3_2"); BANK = json.load(open(D / "GRASP_SPLIT_32.json")); FAM = ("reorientation", "reposition", "repose"); COLN = ["seen · conventional end", "seen · other end / both", "held-out grasp family"]
CONV = {"T-handle", "A-handle"}; SPEED = 1.0                                       # original simulation speed (CLAUDE.md, user update 2026-11-08)


def recs(ctrl, att):
    return {Path(f).stem: json.loads(Path(f).read_text()) for f in glob.glob(f"results/phase_3_2/eval/{ctrl}/{att}/*.json")}


def col_of(r):
    if r["grasp_split"] == "held_out":
        return 2
    return 0 if BANK["grasps"][r["grasp_id"]]["family"] in CONV else 1


def round_robin_tools(items):
    by = {}
    for x in sorted(items, key=lambda x: (x[1]["grasp_id"], x[1]["asset"], x[0])):
        by.setdefault(x[1]["tool"], []).append(x)
    out = []; keys = sorted(by)
    while any(by[k] for k in keys):
        for k in keys:
            if by[k]:
                out.append(by[k].pop(0))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ctrl", default="w32"); ap.add_argument("--cap", type=int, default=600); ap.add_argument("--min-slots", type=int, default=20); ap.add_argument("--target-s", type=float, default=1560.0); ap.add_argument("--out", default="results/phase_3_2/videos"); a = ap.parse_args()
    P = recs(a.ctrl, "physical"); F = recs(a.ctrl, "frozen"); pool = {}
    for i, r in P.items():
        f = F.get(i)
        if f is None or r.get("acquisition_failed") or r.get("invalid_start") or f.get("invalid_start") or not r.get("log") or not f.get("log"):
            continue
        mix = "both_ok" if r["success"] and f["success"] else ("phys_only" if r["success"] else ("frozen_only" if f["success"] else "both_fail"))
        pool.setdefault((FAM.index(r["family"]), col_of(r)), {}).setdefault(mix, []).append((i, r, f))
    sizes = {f"{FAM[k[0]]}|{COLN[k[1]]}": {s: len(v) for s, v in st.items()} for k, st in pool.items()}
    N = min(sum(len(v) for v in pool.get((fi, c), {}).values()) for fi in range(3) for c in range(3))
    if N == 0:
        print("a panel has no valid pair", sizes); return
    chosen = {}
    for fi in range(3):
        for c in range(3):
            st = {s: round_robin_tools(pool.get((fi, c), {}).get(s, [])) for s in ("both_ok", "phys_only", "frozen_only", "both_fail")}; out = []
            n_fail = min(len(st["both_fail"]), N - 3 * N // 4); n_ok = N - n_fail
            for s in ("both_ok", "phys_only", "frozen_only"):
                while st[s] and len(out) < n_ok:
                    out.append(st[s].pop(0))
            while st["both_fail"] and len(out) < N:
                out.append(st["both_fail"].pop(0))
            for s in st:
                while st[s] and len(out) < N:
                    out.append(st[s].pop(0))
            # interleave tools along the panel's timeline (round robin over the chosen pairs)
            chosen[(fi, c)] = round_robin_tools(out)
    shown = lambda r: min(len(r["log"]["q"]), a.cap + 1); slots = []; enc = 0.0
    for k in range(N):
        dk = max(max(shown(chosen[(fi, c)][k][1]), shown(chosen[(fi, c)][k][2])) for fi in range(3) for c in range(3)); slots.append(dk); enc += dk / 10 / SPEED
        if k + 1 >= a.min_slots and enc + 0.4 * k >= a.target_s:
            break
    n = len(slots); enc_total = enc + 0.4 * (n - 1); O = Path(a.out); O.mkdir(parents=True, exist_ok=True); PD = O / "panels"; PD.mkdir(exist_ok=True)
    E = "env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=2"; L = []; concat = []
    for att in ("physical", "frozen"):
        sl = [[dict(rec=f"results/phase_3_2/eval/{a.ctrl}/{att}/{chosen[(fi, c)][k][0]}.json", manifest="p32", style="slimforce", label=f"{FAM[fi]} · {COLN[c]}", cap=slots[k] - 1) for fi in range(3) for c in range(3)] for k in range(n)]
        sp = dict(cols=3, cap=a.cap, slot_caps=[s - 1 for s in slots], slot_ticks=list(slots), speed=SPEED, slots=sl, n_slots=n, encoded_s=round(enc_total, 1), pair_ids=[[chosen[(fi, c)][k][0] for fi in range(3) for c in range(3)] for k in range(n)])
        sf = O / f"mosaic_{att}.json"; sf.write_text(json.dumps(sp)); mv = O / f"mosaic_{att}.mp4"
        L += [f"p32v_mosaic_{att}_{k} 8G -- {E} python scripts/v32/video32.py grid --spec {sf} --out {mv} --only {k}" for k in range(n)]; concat.append(f"{E} python scripts/v32/video32.py concat --spec {sf} --out {mv}")
        for pi in range(9):
            fi, c = divmod(pi, 3); ps = dict(sp, cols=1, slots=[[row[pi]] for row in sl]); pf = PD / f"panel_{att}_{FAM[fi]}_{c}.json"; pf.write_text(json.dumps(ps)); pv = pf.with_suffix(".mp4")
            L += [f"p32v_panel_{att}_{pi}_{k} 6G -- {E} python scripts/v32/video32.py grid --spec {pf} --out {pv} --only {k}" for k in range(n)]; concat.append(f"{E} python scripts/v32/video32.py concat --spec {pf} --out {pv}")
    (O / "mosaic_concat.sh").write_text("set -e\n" + "\n".join(concat) + "\n")
    man = dict(ctrl=a.ctrl, n_slots=n, slot_ticks=slots, encoded_s_per_mosaic=round(enc_total, 1), playback="1.0x (original simulation speed; CLAUDE.md 2026-11-08)", separator_s=0.4, cap_ticks=a.cap, columns=COLN, rows=list(FAM), pool_sizes=sizes,
               rule="paired; up to 3/4 of the slots with >= 1 success (both, physical-only, frozen-only), rest both-failure; tools round robin inside every stratum and along the timeline; curated visuals, never a rate",
               panels={f"{FAM[fi]}|{COLN[c]}": [dict(pair_id=x[0], physical_ok=x[1]["success"], frozen_ok=x[2]["success"], tool=x[1]["tool"], grasp=x[1]["grasp_id"], family=BANK["grasps"][x[1]["grasp_id"]]["family"], affordance=BANK["grasps"][x[1]["grasp_id"]]["affordance"], asset=x[1]["asset"], n_fix=x[1]["n_fix"], ticks_physical=len(x[1]["log"]["q"]), ticks_frozen=len(x[2]["log"]["q"])) for x in chosen[(fi, c)][:n]] for fi in range(3) for c in range(3)})
    man["tools_shown"] = sorted({e["tool"] for L_ in man["panels"].values() for e in L_}); man["grasps_shown"] = len({e["grasp"] for L_ in man["panels"].values() for e in L_})
    (O / "mosaic_manifest.json").write_text(json.dumps(man, indent=1)); jf = Path("jobs/p32_mosaics.txt"); jf.write_text("".join(x + "\n" for x in L)); Path(str(jf) + ".done").unlink(missing_ok=True)
    print(f"{n} slots, {enc_total:.0f} s per mosaic; {len(man['tools_shown'])} tools, {man['grasps_shown']} grasps shown; {len(L)} render jobs; pools", {k: sum(v.values()) for k, v in sizes.items()})


if __name__ == "__main__":
    main()
