"""Phase 3.2 constraint-type pools (8 types): none, wall, step, block, rail (single fixtures of the Phase 2.10b recipe sets) and corner (perpendicular
pair), channel (opposing pair), gap (aligned pair) drawn with the Phase 2.10 generator (in-domain bins). Play and evaluation pools are disjoint:
singles: play = SPLITS_210B 'train', evaluation = SPLITS_210B 'id'; pairs: play seeds from 700000, evaluation seeds from 800000 with every recipe
>= 0.08 (normalised signature distance) from the play pairs. -> docs/cross_effector_wm_3_2/FIXTURE_POOLS_32.json
  python scripts/v32/fixtures32.py"""
import hashlib, json, sys
from pathlib import Path

sys.path.insert(0, "src")
from opportunistic_play.bench210.fixtures210 import make_set

CATS = ("none", "wall", "step", "block", "rail", "corner", "channel", "gap"); ARR = dict(corner="perpendicular", channel="opposing", gap="aligned")


def main():
    SP = json.load(open("docs/cross_effector_wm_2_11/SPLITS_210B.json"))["fixtures"]; pools = {"play": {}, "eval": {}}
    for k in ("wall", "step", "block", "rail"):
        pools["play"][k] = [r for r in SP["train"] if r["fixtures"][0]["kind"] == k]; pools["eval"][k] = [r for r in SP["id"] if r["fixtures"][0]["kind"] == k]
    play2, _ = make_set(700000, 0, 360, False); ev2, skipped = make_set(800000, 0, 360, False, avoid=play2)
    for cat, arr in ARR.items():
        pools["play"][cat] = [r for r in play2 if r["arrangement"] == arr]; pools["eval"][cat] = [r for r in ev2 if r["arrangement"] == arr]
    body = dict(kind="phase32_fixture_pools", categories=list(CATS), pools=pools, counts={s: {c: len(v) for c, v in p.items()} for s, p in pools.items()}, eval_pairs_skipped_near_play=skipped)
    body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True, default=float).encode()).hexdigest(); out = Path("docs/cross_effector_wm_3_2/FIXTURE_POOLS_32.json"); tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(body, default=float)); tmp.replace(out)
    print(body["counts"], body["sha256"][:12])


if __name__ == "__main__":
    main()
