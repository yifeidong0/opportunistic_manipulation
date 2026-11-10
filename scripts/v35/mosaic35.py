"""Phase 3.5 3x3 mosaics from a plan: nine panels, each a list of episodes [{set, id, label}], slot k = the k-th episode of every panel, synchronised
(slot length = longest of the nine shown episodes, cap 600 ticks; earlier episodes hold their last frame; 0.4 s white separator), 1.0x playback.
Writes <out>/panels/panel_<i>.json, <out>/mosaic.json, panel_order.txt, mosaic_concat.sh, mosaic_manifest.json and jobs/p35v_<name>.txt (one
single-panel slot per job, ~0.7 GB each). Never blank: every panel must have an episode in every slot (asserted).
  python scripts/v34/mosaic35.py --plan results/phase_3_5/videos/<name>/plan.json"""
import argparse, json
from pathlib import Path

SPEED = 1.0


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--plan", required=True); ap.add_argument("--cap", type=int, default=600); a = ap.parse_args(); plan = json.load(open(a.plan)); O = Path(plan["out"]); name = plan["name"]
    P = plan["panels"]; assert len(P) == 9, "3x3 needs nine panels"; N = min(len(p["episodes"]) for p in P); assert N >= 1
    for p in P:
        assert len({e["id"] for e in p["episodes"]}) == len(p["episodes"]), "duplicate episode inside a panel"
    rec = lambda e: f"results/phase_3_5/eval/{e['set']}/{e['ctrl']}/{e['id']}.json"
    shown = lambda e: min(len(json.load(open(rec(e)))["log"]["q"]), a.cap + 1); slots = [max(shown(p["episodes"][k]) for p in P) for k in range(N)]; enc = sum(slots) / 10 / SPEED + 0.4 * N
    sl = [[dict(rec=rec(p["episodes"][k]), manifest="p33", style=plan.get("style", "slimforce"), label=p["episodes"][k].get("label", p["title"]), cap=slots[k] - 1) for p in P] for k in range(N)]
    sp = dict(cols=3, cap=a.cap, slot_caps=[s - 1 for s in slots], slot_ticks=list(slots), speed=SPEED, slots=sl, n_slots=N, encoded_s=round(enc, 1)); (O / "panels").mkdir(parents=True, exist_ok=True); (O / "mosaic.json").write_text(json.dumps(sp))
    E = "env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=2"; L = []; concat = []; stems = []
    for pi in range(9):
        stem = f"panel_{pi}"; stems.append(stem); pf = O / "panels" / f"{stem}.json"; pf.write_text(json.dumps(dict(sp, cols=1, slots=[[row[pi]] for row in sl]))); pv = pf.with_suffix(".mp4")
        L += [f"p35v_{name}_{pi}_{k} 3G -- {E} python scripts/v35/video35.py grid --spec {pf} --out {pv} --only {k}" for k in range(N)]; concat.append(f"{E} python scripts/v35/video35.py concat --spec {pf} --out {pv}")
    (O / "mosaic_concat.sh").write_text("set -e\n" + "\n".join(concat) + "\n"); (O / "panel_order.txt").write_text("\n".join(stems) + "\n")
    man = dict(name=name, title=plan.get("title"), rule=plan.get("rule"), n_slots=N, slot_ticks=slots, encoded_s=round(enc, 1), playback="1.0x (original simulation speed)", separator_s=0.4, blanks=0, episodes=9 * N,
               panels=[dict(title=p["title"], episodes=p["episodes"][:N]) for p in P]); (O / "mosaic_manifest.json").write_text(json.dumps(man, indent=1))
    jf = Path(f"jobs/p35v_{name}.txt"); jf.write_text("".join(x + "\n" for x in L)); Path(str(jf) + ".done").unlink(missing_ok=True)
    print(f"{name}: {N} slots, {enc:.0f} s at 1.0x, {9 * N} episodes, {len(L)} render jobs -> {jf}")


if __name__ == "__main__":
    main()
