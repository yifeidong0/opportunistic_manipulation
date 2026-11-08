"""Phase 3.2 affordance video: for every tool, two evaluation episodes side by side (physical grasp): left = a grasp exposing the conventional end
(T-handle / A-handle), right = a grasp exposing the other end (T-head / A-head; T-mid if the tool has no head grasp in the matrix). Rounds: per tool,
up to --rounds pairs with different task families when available. Choice inside a side: successes first (then failures), seen and held-out
grasps both allowed (labelled), task family matched across the two sides when possible. Real counted episodes only; curated, never a rate.
  python scripts/v32/affordance32.py --ctrl w32 -> results/phase_3_2/videos/affordance_ends.json + jobs/p32_affordance.txt"""
import argparse, glob, json
from pathlib import Path

D = Path("docs/cross_effector_wm_3_2"); BANK = json.load(open(D / "GRASP_SPLIT_32.json")); CONV = {"T-handle", "A-handle"}; HEAD = {"T-head", "A-head"}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ctrl", default="w32"); ap.add_argument("--rounds", type=int, default=2); ap.add_argument("--cap", type=int, default=600); a = ap.parse_args()
    R = [json.loads(Path(f).read_text()) for f in glob.glob(f"results/phase_3_2/eval/{a.ctrl}/physical/*.json")]
    R = [r for r in R if not r.get("acquisition_failed") and not r.get("invalid_start") and r.get("log")]; by = {}
    for r in R:
        fam = BANK["grasps"][r["grasp_id"]]["family"]; side = "conv" if fam in CONV else ("head" if fam in HEAD else "mid")
        by.setdefault(r["tool"], {}).setdefault(side, []).append(r)
    slots = []; ticks = []; rows = []
    for tool in sorted(by):
        S = by[tool]; right = S.get("head") or S.get("mid") or []; left = S.get("conv") or []
        if not left or not right:
            rows.append(dict(tool=tool, skipped="no conventional / other-end pair")); continue
        key = lambda r: (not r["success"], r["family"], r["id"]); left = sorted(left, key=key); right = sorted(right, key=key); used = set()
        for k in range(a.rounds):
            if not left or not right:
                break
            l = left.pop(0); m = [r for r in right if r["family"] == l["family"]] or right; rr = m[0]; right.remove(rr)
            slots.append([dict(rec=f"results/phase_3_2/eval/{a.ctrl}/physical/{x['id']}.json", manifest="p32", style="slimforce", label=f"{tool[4:].replace('_', ' ')[:16]} · {lab}", cap=a.cap) for x, lab in ((l, "conventional end"), (rr, "other end"))])
            ticks.append(min(max(len(l["log"]["q"]), len(rr["log"]["q"])), a.cap + 1)); rows.append(dict(tool=tool, left=l["id"], left_ok=l["success"], right=rr["id"], right_ok=rr["success"], right_family=BANK["grasps"][rr["grasp_id"]]["family"]))
    enc = sum(t / 10 / 0.6 for t in ticks) + 0.4 * max(len(ticks) - 1, 0); O = Path("results/phase_3_2/videos"); O.mkdir(parents=True, exist_ok=True)
    sp = dict(cols=2, cap=a.cap, slot_ticks=ticks, slot_caps=[t - 1 for t in ticks], speed=0.6, slots=slots, encoded_s=round(enc, 1), rows=rows); sf = O / "affordance_ends.json"; sf.write_text(json.dumps(sp))
    E = "env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=2"; L = [f"p32v_aff_{k} 6G -- {E} python scripts/v32/video32.py grid --spec {sf} --out {O / 'affordance_ends.mp4'} --only {k}" for k in range(len(slots))]
    Path("jobs/p32_affordance.txt").write_text("".join(x + "\n" for x in L)); print(len(slots), "slots,", f"{enc / 60:.1f} min;", sum(1 for r in rows if "skipped" in r), "tools skipped")


if __name__ == "__main__":
    main()
