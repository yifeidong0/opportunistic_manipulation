"""Phase 3.3 overall mosaic (physical grasp, final method on the Phase 3.2 benchmark). 3x3 panels: rows reorientation / reposition / repose; columns
seen grasps with the conventional end exposed (T-handle, A-handle) / seen grasps with the other end or both ends exposed (T-head, A-head, T-mid) /
held-out grasp families. Inside every panel the FIRST TWO THIRDS of the slots are successes and the remaining third failures (CLAUDE.md, user
2026-11-08); inside each kind the tools are taken round robin (then grasps, objects), so the panels cycle through all tool categories. Slot length =
longest of the nine episodes in that slot (cap 600 ticks; earlier episodes hold their last frame); slots are added until the encoded length reaches
--target-s (default 1,200 s = 20 min) at 1.0x playback. A panel without enough episodes of a kind shows a labelled blank, never a duplicate.
  python scripts/v33/mosaic33.py --ctrl m33 -> results/phase_3_3/videos/mosaic.json, panels/*.json, mosaic_manifest.json, jobs/p33_mosaic.txt"""
import argparse, glob, json
from pathlib import Path

BANK = json.load(open("docs/cross_effector_wm_3_2/GRASP_SPLIT_32.json")); FAM = ("reorientation", "reposition", "repose"); COLN = ["seen · conventional end", "seen · other end / both", "held-out grasp family"]
CONV = {"T-handle", "A-handle"}; SPEED = 1.0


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


def split_layout(a, P, shown):
    """No-blank layout (CLAUDE.md 2026-11-09): six seen-grasp panels and three held-out-family panels; inside each panel the first two thirds of the slots
    are successes, the rest failures; episodes are dealt to the panels of their split round robin over (tool, task family) so every panel mixes tools and
    task types; the number of slots is the largest that fills every slot of every panel with a distinct real episode, capped by --target-s."""
    V = [(i, r) for i, r in P.items() if not r.get("acquisition_failed") and not r.get("invalid_start") and r.get("log")]
    def deal(items, n_pan):
        by = {}
        for x in sorted(items, key=lambda x: (x[1]["family"], x[1]["grasp_id"], x[0])):
            by.setdefault((x[1]["tool"], x[1]["family"]), []).append(x)
        order = []; keys = sorted(by)
        while any(by[k] for k in keys):
            for k in keys:
                if by[k]:
                    order.append(by[k].pop(0))
        return [order[j::n_pan] for j in range(n_pan)]
    groups = (("seen", 6), ("held_out", 3)); panels = []
    for split, n_pan in groups:
        ok = deal([x for x in V if x[1]["grasp_split"] == split and x[1]["success"]], n_pan); fl = deal([x for x in V if x[1]["grasp_split"] == split and not x[1]["success"]], n_pan)
        panels += [(split, j, ok[j], fl[j]) for j in range(n_pan)]
    best = None
    for N in range(3, 200):
        n_ok = round(2 * N / 3); n_f = N - n_ok
        if any(len(pp[2]) < n_ok or len(pp[3]) < n_f for pp in panels):
            break
        cols = [pp[2][:n_ok] + pp[3][:n_f] for pp in panels]; slots = [max(shown(c[k][1]) for c in cols) for k in range(N)]; enc = sum(slots) / 10 / SPEED + 0.4 * (N - 1); best = (N, n_ok, cols, slots, enc)
        if enc >= a.target_s:
            break
    N, n_ok, cols, slots, enc = best
    O = Path(a.out); O.mkdir(parents=True, exist_ok=True); PD = O / "panels"; PD.mkdir(exist_ok=True); E = "env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=2"; L = []; concat = []
    names = [f"{'seen grasps' if pp[0] == 'seen' else 'held-out grasp families'} · panel {pp[1] + 1}" for pp in panels]
    lab = lambda pi, x: f"{names[pi]} · {x[1]['family']} · {'success' if x[1]['success'] else 'failure'}"
    sl = [[dict(rec=f"results/phase_3_3/eval/{a.set}/{a.ctrl}/physical/{cols[pi][k][0]}.json", manifest="p33", style="slimforce", label=lab(pi, cols[pi][k]), cap=slots[k] - 1) for pi in range(9)] for k in range(N)]
    sp = dict(cols=3, cap=a.cap, slot_caps=[s_ - 1 for s_ in slots], slot_ticks=list(slots), speed=SPEED, slots=sl, n_slots=N, n_success_slots=n_ok, encoded_s=round(enc, 1), layout="split", trial_ids=[[cols[pi][k][0] for pi in range(9)] for k in range(N)])
    (O / "mosaic.json").write_text(json.dumps(sp)); stems = []
    for pi in range(9):
        stem = f"panel_{'seen' if pi < 6 else 'heldout'}_{pi}"; stems.append(stem); ps = dict(sp, cols=1, slots=[[row[pi]] for row in sl]); pf = PD / f"{stem}.json"; pf.write_text(json.dumps(ps)); pv = pf.with_suffix(".mp4")
        L += [f"p33v_{a.set}_panel_{pi}_{k} 3G -- {E} python scripts/v33/video33.py grid --spec {pf} --out {pv} --only {k}" for k in range(N)]; concat.append(f"{E} python scripts/v33/video33.py concat --spec {pf} --out {pv}")
    (O / "mosaic_concat.sh").write_text("set -e\n" + "\n".join(concat) + "\n"); (O / "panel_order.txt").write_text("\n".join(stems) + "\n")
    man = dict(ctrl=a.ctrl, set=a.set, layout="split: panels 1-6 seen grasps, 7-9 held-out grasp families (row-major 3x3); task families mixed", n_slots=N, n_success_slots=n_ok, slot_ticks=slots, encoded_s=round(enc, 1), playback="1.0x", separator_s=0.4, blanks=0,
               rule="per panel: first 2/3 of the slots successes, last 1/3 failures; every slot a distinct real valid episode (no blanks, no duplicates); episodes dealt round robin over (tool, task family) within each split",
               panels={names[pi]: [dict(trial=x[0], ok=x[1]["success"], tool=x[1]["tool"], grasp=x[1]["grasp_id"], family=x[1]["family"], stratum=x[1].get("stratum"), asset=x[1]["asset"], constraint=x[1].get("constraint")) for x in cols[pi]] for pi in range(9)})
    man["tools_shown"] = sorted({e["tool"] for L_ in man["panels"].values() for e in L_}); man["grasps_shown"] = len({e["grasp"] for L_ in man["panels"].values() for e in L_}); man["episodes"] = 9 * N
    (O / "mosaic_manifest.json").write_text(json.dumps(man, indent=1)); jf = Path(f"jobs/p33_mosaic_{a.set}.txt"); jf.write_text("".join(x + "\n" for x in L)); Path(str(jf) + ".done").unlink(missing_ok=True)
    print(f"split layout: {N} slots ({n_ok} success slots), {enc:.0f} s; {len(man['tools_shown'])} tools, {man['grasps_shown']} grasps, {9 * N} distinct episodes, 0 blanks; {len(L)} render jobs")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ctrl", default="m33"); ap.add_argument("--set", default="bench"); ap.add_argument("--cap", type=int, default=600); ap.add_argument("--target-s", type=float, default=1200.0); ap.add_argument("--out", default="results/phase_3_3/videos"); ap.add_argument("--ids-from", default=None); ap.add_argument("--layout", default="family", choices=["family", "split"]); a = ap.parse_args()
    P = {Path(f).stem: json.loads(Path(f).read_text()) for f in glob.glob(f"results/phase_3_3/eval/{a.set}/{a.ctrl}/physical/*.json")}; pool = {}
    if a.ids_from:
        keep = {t["id"] for t in json.load(open(a.ids_from))["trials"]}; P = {k: v for k, v in P.items() if k in keep}
    for i, r in P.items():
        if r.get("acquisition_failed") or r.get("invalid_start") or not r.get("log"):
            continue
        pool.setdefault((FAM.index(r["family"]), col_of(r)), {}).setdefault("ok" if r["success"] else "fail", []).append((i, r))
    sizes = {f"{FAM[k[0]]}|{COLN[k[1]]}": {s: len(v) for s, v in st.items()} for k, st in pool.items()}
    shown = lambda r: min(len(r["log"]["q"]), a.cap + 1)
    if a.layout == "split":
        return split_layout(a, P, shown)
    for N in range(6, 200):                                                   # number of slots: first round(2N/3) successes, the rest failures
        n_ok = round(2 * N / 3); chosen = {}
        for fi in range(3):
            for c in range(3):
                ok = round_robin_tools(pool.get((fi, c), {}).get("ok", []))[:n_ok]; fl = round_robin_tools(pool.get((fi, c), {}).get("fail", []))[:N - n_ok]
                chosen[(fi, c)] = ok + [None] * (n_ok - len(ok)) + fl + [None] * (N - n_ok - len(fl))
        slots = [max([shown(chosen[(fi, c)][k][1]) for fi in range(3) for c in range(3) if chosen[(fi, c)][k] is not None] or [1]) for k in range(N)]; enc = sum(slots) / 10 / SPEED + 0.4 * (N - 1)
        if enc >= a.target_s or all(chosen[(fi, c)][N - 1] is None for fi in range(3) for c in range(3)):
            break
    O = Path(a.out); O.mkdir(parents=True, exist_ok=True); PD = O / "panels"; PD.mkdir(exist_ok=True)
    E = "env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=2"; L = []; concat = []
    lab = lambda fi, c, x: f"{FAM[fi]} · {COLN[c]}" + ("" if x is None else (" · success" if x[1]["success"] else " · failure"))
    sl = [[(dict(rec=f"results/phase_3_3/eval/{a.set}/{a.ctrl}/physical/{chosen[(fi, c)][k][0]}.json", manifest="p33", style="slimforce", label=lab(fi, c, chosen[(fi, c)][k]), cap=slots[k] - 1) if chosen[(fi, c)][k] is not None else None) for fi in range(3) for c in range(3)] for k in range(N)]
    sp = dict(cols=3, cap=a.cap, slot_caps=[s - 1 for s in slots], slot_ticks=list(slots), speed=SPEED, slots=sl, n_slots=N, n_success_slots=n_ok, encoded_s=round(enc, 1), trial_ids=[[(x[0] if x else None) for x in (chosen[(fi, c)][k] for fi in range(3) for c in range(3))] for k in range(N)])
    sf = O / "mosaic.json"; sf.write_text(json.dumps(sp))
    for pi in range(9):
        fi, c = divmod(pi, 3); ps = dict(sp, cols=1, slots=[[row[pi]] for row in sl]); pf = PD / f"panel_{FAM[fi]}_{c}.json"; pf.write_text(json.dumps(ps)); pv = pf.with_suffix(".mp4")
        L += [f"p33v_{a.set}_panel_{pi}_{k} 3G -- {E} python scripts/v33/video33.py grid --spec {pf} --out {pv} --only {k}" for k in range(N)]; concat.append(f"{E} python scripts/v33/video33.py concat --spec {pf} --out {pv}")
    (O / "mosaic_concat.sh").write_text("set -e\n" + "\n".join(concat) + "\n")
    man = dict(ctrl=a.ctrl, set=a.set, n_slots=N, n_success_slots=n_ok, slot_ticks=slots, encoded_s=round(enc, 1), playback="1.0x (original simulation speed)", separator_s=0.4, cap_ticks=a.cap, columns=COLN, rows=list(FAM), pool_sizes=sizes,
               rule="per panel: first 2/3 of the slots successes, last 1/3 failures (CLAUDE.md 2026-11-08); tools round robin inside each kind; curated visuals, never a rate; blanks where a panel has too few episodes of a kind",
               panels={f"{FAM[fi]}|{COLN[c]}": [(dict(trial=x[0], ok=x[1]["success"], tool=x[1]["tool"], grasp=x[1]["grasp_id"], family=BANK["grasps"][x[1]["grasp_id"]]["family"], asset=x[1]["asset"], constraint=x[1].get("constraint")) if x else None) for x in chosen[(fi, c)]] for fi in range(3) for c in range(3)})
    man["tools_shown"] = sorted({e["tool"] for L_ in man["panels"].values() for e in L_ if e}); man["grasps_shown"] = len({e["grasp"] for L_ in man["panels"].values() for e in L_ if e}); man["blanks"] = sum(1 for L_ in man["panels"].values() for e in L_ if e is None)
    (O / "mosaic_manifest.json").write_text(json.dumps(man, indent=1)); jf = Path(f"jobs/p33_mosaic_{a.set}.txt"); jf.write_text("".join(x + "\n" for x in L)); Path(str(jf) + ".done").unlink(missing_ok=True)
    print(f"{N} slots ({n_ok} success slots), {enc:.0f} s; {len(man['tools_shown'])} tools, {man['grasps_shown']} grasps, {man['blanks']} blanks; {len(L)} render jobs; pools", sizes)


if __name__ == "__main__":
    main()
