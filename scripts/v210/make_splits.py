"""Write docs/cross_effector_wm_2_10/SPLITS_210.json: tools 10 / 4, targets 21 / 15 (+3 development), fixture recipes 600 train / 100 in-domain
validation / 200 OOD. Deterministic; refuses to overwrite a frozen file. python scripts/v210/make_splits.py"""
import hashlib, json, sys
from pathlib import Path
sys.path.insert(0, "src")
from opportunistic_play.bench210.fixtures210 import make_set, in_bins

OUT = Path("docs/cross_effector_wm_2_10/SPLITS_210.json")
if OUT.exists() and json.loads(OUT.read_text()).get("frozen"):
    sys.exit("SPLITS_210.json is frozen")
S = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json"))
bench8 = [t.split(":")[1] for t in S["tools"]]
train_tools = bench8 + ["042_adjustable_wrench", "005_tomato_soup_can"]
test_tools = ["051_large_clamp", "032_knife", "037_scissors", "072-b_toy_airplane"]
assert len(set(train_tools)) == 10 and len(set(test_tools)) == 4 and not set(train_tools) & set(test_tools)
train_rec, sk_t = make_set(0, 300, 300, ood=False)
val_rec, sk_v = make_set(100000, 50, 50, ood=False, avoid=train_rec)
ood_rec, sk_o = make_set(200000, 100, 100, ood=True, avoid=train_rec + val_rec)
assert all(in_bins(r) for r in train_rec + val_rec) and all(in_bins(r) for r in ood_rec)
out = dict(
    version="2.10", frozen="2026-11-03 18:10 CET", parent_commit="cc9e064",
    tools=dict(train=["ycb:" + t for t in train_tools], test=["ycb:" + t for t in test_tools],
               kind={"ycb:051_large_clamp": "unseen instance of a training family (clamp)", "ycb:032_knife": "unseen instance of a training family (utensil: fork, spoon)",
                     "ycb:037_scissors": "unseen category", "ycb:072-b_toy_airplane": "unseen category"},
               rationale="Training = the 8 tools of the Phase 2.8/2.9 benchmark (all models so far were trained on them) + 2 tools of the Phase 2.9 round g that have play data. "
                         "Test = 4 usable YCB meshes (effector_library.json usable=True) that appear in no play data of any phase used by 2.10 models: two unseen instances of training families and two unseen categories. "
                         "Round-g data of its other 6 tools (056_tennis_ball, 017_orange, 044_flat_screwdriver, 015_peach, 010_potted_meat_can, 065-a_cups) are excluded from 2.10 training.",
               excluded_play_tools=["056_tennis_ball", "017_orange", "044_flat_screwdriver", "015_peach", "010_potted_meat_can", "065-a_cups"]),
    targets=dict(train=S["train"], test=S["test"], dev=S["dev_exposed"], source="docs/cross_object_2_8b/SPLIT_V3.json (unchanged)",
                 note="Test objects are previously evaluated in Phases 2.8 and 2.9 (not pristine); the new axes are tools, fixtures and task families."),
    fixtures=dict(train=train_rec, val=val_rec, ood=ood_rec, skipped_near_duplicates=dict(train=sk_t, val=sk_v, ood=sk_o), min_dist=0.08,
                  bins="in-domain: every fixture turned <= 35 deg, walls <= 1.3 H, steps <= 0.6 H; OOD: every fixture turned 35-45 deg, walls 1.3-1.5 H, steps 0.6-0.7 H (the Phase 2.9 reserved bins, never in any play round)",
                  counts="0, 1 or 2 fixtures; zero-fixture control is its own stratum"),
    starts=dict(train_targets_dev="trial-table starts k 16-25 (reserve)", train_targets_official="k 0-15", test_targets_official="k 0-15", dev_objects="any k",
                region="x -0.19..-0.02, y -0.16..0.11 (Phase 2.9 start region without its reserved bins); yaw uniform"),
)
body = json.dumps(out, indent=1, default=float); out["sha256"] = hashlib.sha256(body.encode()).hexdigest()
tmp = OUT.with_suffix(".tmp"); tmp.write_text(json.dumps(out, indent=1, default=float)); tmp.replace(OUT)
print("train", len(train_rec), "val", len(val_rec), "ood", len(ood_rec), "skipped", sk_t, sk_v, sk_o, out["sha256"][:12])
