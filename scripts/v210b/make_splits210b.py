"""Phase 2.10b splits (frozen at the start of the run): 15 training / 5 held-out held tools, the Phase 2.10 targets (21 train / 15 test / 3 dev),
and single-fixture recipe sets (0 or 1 fixture per scene; never two).
  python scripts/v210b/make_splits210b.py -> docs/cross_effector_wm_2_11/SPLITS_210B.json
Tools: the 10 Phase 2.10 training tools + 5 added (geometry-stratified: round, flat elongated, hollow cylinder, flat box, curved elongated); the 4
Phase 2.10 held-out tools + 1 added held-out tool that appears in no play data of any phase and in no target set. No previously evaluated test tool moves
into training. Fixtures: Phase 2.10 recipe sets restricted to single boxes: train (play, development), val (official in-domain), ood (official OOD),
plus a new development-OOD set drawn from the OOD bins with other seeds and kept apart from every existing recipe (min normalised distance 0.08)."""
import hashlib, json, subprocess, sys
from pathlib import Path

sys.path.insert(0, "src")
from opportunistic_play.bench210.fixtures210 import make_set

S10 = json.loads(Path("docs/cross_effector_wm_2_10/SPLITS_210.json").read_text()); OUT = Path("docs/cross_effector_wm_2_11/SPLITS_210B.json")
NEW_TRAIN = ["ycb:056_tennis_ball", "ycb:044_flat_screwdriver", "ycb:065-a_cups", "ycb:026_sponge", "ycb:011_banana"]
NEW_TEST = ["ycb:055_baseball"]
B_EFFECTORS = ["ycb:011_banana", "ycb:026_sponge"]                # H1 adaptation effectors: training tools with no play data in any phase


def main():
    F = S10["fixtures"]; single = lambda L: [r for r in L if r["n"] == 1]
    dev_ood, skipped = make_set(500000, 40, 0, True, avoid=F["train"] + F["val"] + F["ood"])
    tools_train = S10["tools"]["train"] + NEW_TRAIN; tools_test = S10["tools"]["test"] + NEW_TEST
    targets = S10["targets"]; allt = set(targets["train"] + targets["test"] + targets["dev"])
    assert not set(tools_train) & set(tools_test) and not {t.split(":")[1] for t in tools_train + tools_test} & allt
    kind = dict(S10["tools"]["kind"]); kind["ycb:055_baseball"] = "unseen instance of a training family (round: apple, tennis ball)"
    body = dict(version="2.10b", frozen="2026-11-04 14:30 CET", parent_commit=subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip(),
                tools=dict(train=tools_train, test=tools_test, kind=kind, added_train=NEW_TRAIN, added_test=NEW_TEST, b_effectors=B_EFFECTORS,
                           rationale=("Training = the 10 Phase 2.10 training tools + tennis ball (round), flat screwdriver (flat elongated), cup 065-a (hollow cylinder), "
                                      "sponge (flat box), banana (curved elongated); the first three have Phase 2.9 round-g play data that no Phase 2.10 model used, sponge "
                                      "and banana have none (the H1 adaptation effectors B). Test = the 4 Phase 2.10 held-out tools + baseball (round), which appears in no "
                                      "play data of any phase and in no target set. No previously evaluated test tool moves into training."),
                           excluded_play_tools=["010_potted_meat_can", "015_peach", "017_orange"]),
                targets=targets,
                fixtures=dict(per_scene="0 or 1", train=single(F["train"]), id=single(F["val"]), ood=single(F["ood"]), dev_ood=dev_ood, dev_ood_skipped=skipped,
                              bins=F["bins"], min_dist=F["min_dist"],
                              use=dict(train="play and development (in-domain)", id="official in-domain fixture cells", ood="official OOD fixture cells", dev_ood="development OOD fixture cells only")))
    body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    tmp = OUT.with_suffix(".tmp"); tmp.write_text(json.dumps(body, indent=1)); tmp.replace(OUT)
    print(OUT, len(tools_train), len(tools_test), {k: len(v) for k, v in body["fixtures"].items() if isinstance(v, list)}, body["sha256"][:12])


if __name__ == "__main__":
    main()
