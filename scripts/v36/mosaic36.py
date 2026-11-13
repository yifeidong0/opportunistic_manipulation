"""Phase 3.6 render plans -> specs + resumable job lines (one slot per job, atomic outputs). Two plan shapes from scripts/v36/plans36.py:
  mosaic  (plan["panels"], nine panels): slot k = the k-th episode of every panel, synchronised (slot length = longest shown episode of the nine, cap
          600 ticks; earlier episodes hold their last frame; 0.4 s white), 1.0x. Writes <out>/panels/panel_<i>.json, mosaic.json, panel_order.txt,
          mosaic_concat.sh, mosaic_manifest.json and jobs/p36v_<name>.txt; stack with scripts/v36/stack36.sh. Never blank (asserted).
  compare (plan["rows"] + plan["columns"]): every slot = one trial under the plan's columns (2-3 controllers side by side, or the 2x2 effector x
          fixture quartet), same scene and timing; one grid video <out>/compare.mp4 (slot parts per job), compare.json, compare_manifest.json,
          compare_concat.sh and jobs/p36v_<name>.txt.
  python scripts/v36/mosaic36.py --plan results/phase_3_6/videos/<name>/plan.json [--mode mosaic|compare] [--cap 600]"""
import argparse, json
from pathlib import Path

SPEED = 1.0; E = "env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=2"


def rec(e):
    return e.get("rec") or f"results/phase_3_6/eval/{e['set']}/{e['ctrl']}/{e['id']}.json"


def shown(e, cap):
    return min(len(json.load(open(rec(e)))["log"]["q"]), cap + 1)


def panel(e, style, cap):
    return dict(rec=rec(e), manifest="p36", style=e.get("style", style), label=e.get("label", ""), cap=cap)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--plan", required=True); ap.add_argument("--mode", choices=["mosaic", "compare"], default=None); ap.add_argument("--cap", type=int, default=600); a = ap.parse_args()
    plan = json.load(open(a.plan)); O = Path(plan["out"]); name = plan["name"]; style = plan.get("style", "slimforce"); mode = a.mode or ("compare" if "rows" in plan else "mosaic"); jf = Path(f"jobs/p36v_{name}.txt"); L = []
    if mode == "mosaic":
        P = plan["panels"]; assert len(P) == 9, "3x3 needs nine panels"; N = min(len(p["episodes"]) for p in P); assert N >= 1
        for p in P:
            assert len({e["id"] for e in p["episodes"]}) == len(p["episodes"]), "duplicate episode inside a panel"
        slots = [max(shown(p["episodes"][k], a.cap) for p in P) for k in range(N)]; enc = sum(slots) / 10 / SPEED + 0.4 * N
        sl = [[panel(p["episodes"][k], style, slots[k] - 1) for p in P] for k in range(N)]
        sp = dict(cols=3, cap=a.cap, slot_caps=[s - 1 for s in slots], slot_ticks=list(slots), speed=SPEED, slots=sl, n_slots=N, encoded_s=round(enc, 1)); (O / "panels").mkdir(parents=True, exist_ok=True); (O / "mosaic.json").write_text(json.dumps(sp)); concat = []; stems = []
        for pi in range(9):
            stem = f"panel_{pi}"; stems.append(stem); pf = O / "panels" / f"{stem}.json"; pf.write_text(json.dumps(dict(sp, cols=1, slots=[[row[pi]] for row in sl]))); pv = pf.with_suffix(".mp4")
            L += [f"p36v_{name}_{pi}_{k} 3G -- {E} python scripts/v36/video36.py grid --spec {pf} --out {pv} --only {k}" for k in range(N)]; concat.append(f"{E} python scripts/v36/video36.py concat --spec {pf} --out {pv}")
        (O / "mosaic_concat.sh").write_text("set -e\n" + "\n".join(concat) + "\n"); (O / "panel_order.txt").write_text("\n".join(stems) + "\n")
        man = dict(name=name, mode=mode, title=plan.get("title"), rule=plan.get("rule"), n_slots=N, slot_ticks=slots, encoded_s=round(enc, 1), playback="1.0x (original simulation speed)", separator_s=0.4, blanks=0, episodes=9 * N, panels=[dict(title=p["title"], episodes=p["episodes"][:N]) for p in P])
        (O / "mosaic_manifest.json").write_text(json.dumps(man, indent=1)); print(f"{name}: {N} slots, {enc:.0f} s at 1.0x, {9 * N} episodes, {len(L)} render jobs -> {jf}")
    else:
        rows = plan["rows"]; cols = int(plan.get("cols", len(rows[0]))); N = len(rows); assert N >= 1 and all(len(r) == len(rows[0]) for r in rows), "ragged compare rows"
        slots = [max(shown(e, a.cap) for e in r) for r in rows]; enc = sum(slots) / 10 / SPEED + 0.4 * N; sl = [[panel(e, style, slots[k] - 1) for e in r] for k, r in enumerate(rows)]
        sp = dict(cols=cols, cap=a.cap, slot_caps=[s - 1 for s in slots], slot_ticks=list(slots), speed=SPEED, slots=sl, n_slots=N, encoded_s=round(enc, 1)); O.mkdir(parents=True, exist_ok=True); sf = O / "compare.json"; sf.write_text(json.dumps(sp)); sv = O / "compare.mp4"
        L += [f"p36v_{name}_{k} {3 + len(rows[0]) // 2}G -- {E} python scripts/v36/video36.py grid --spec {sf} --out {sv} --only {k}" for k in range(N)]; (O / "compare_concat.sh").write_text(f"set -e\n{E} python scripts/v36/video36.py concat --spec {sf} --out {sv}\n")
        man = dict(name=name, mode=mode, title=plan.get("title"), rule=plan.get("rule"), n_slots=N, per_slot=len(rows[0]), cols=cols, slot_ticks=slots, encoded_s=round(enc, 1), playback="1.0x (original simulation speed)", separator_s=0.4, columns=plan["columns"], rows=rows)
        (O / "compare_manifest.json").write_text(json.dumps(man, indent=1)); print(f"{name}: {N} slots x {len(rows[0])} panels ({cols} columns), {enc:.0f} s at 1.0x, {len(L)} render jobs -> {jf}")
    jf.write_text("".join(x + "\n" for x in L)); Path(str(jf) + ".done").unlink(missing_ok=True)


if __name__ == "__main__":
    main()
