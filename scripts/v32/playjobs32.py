"""Phase 3.2 play job list: included tool i plays on objects OBJECTS[(3 i + 5 r) % 15], r = 0, 1, 2 (every object with >= 3 tools), seen grasps only,
--ticks per run, seed = 3 i + r (also rotates the constraint types). -> jobs/p32_play.txt
  python3 scripts/v32/playjobs32.py [--ticks 10000]"""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, "scripts/v32")

ap = argparse.ArgumentParser(); ap.add_argument("--ticks", type=int, default=10000); ap.add_argument("--mem", default="5G"); a = ap.parse_args()
BANK = json.load(open("docs/cross_effector_wm_3_2/GRASP_SPLIT_32.json")); tools = [t for t, v in BANK["tools"].items() if v["included"]]
OBJECTS = ["036_wood_block", "061_foam_brick", "Schleich_African_Black_Rhino", "008_pudding_box", "003_cracker_box", "071_nine_hole_peg_test", "073-a_lego_duplo", "COAST_GUARD_BOAT", "Lego_Friends_Mia",
           "Thomas_Friends_Woodan_Railway_Henry", "Ecoforms_Plant_Container_QP_Turquoise", "3D_Dollhouse_Swing", "Great_Dinos_Triceratops_Toy", "BlackBlack_Nintendo_3DSXL", "Circo_Fish_Toothbrush_Holder_14995988"]
E = "env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 MKL_NUM_THREADS=1"; L = []
for i, t in enumerate(tools):
    for r in range(3):
        o = OBJECTS[(3 * i + 5 * r) % 15]; out = f"results/phase_3_2/play/{t[4:]}/{o}/train"
        L.append(f"p32p_{t[4:16]}_{o[:10]} {a.mem} -- {E} python scripts/v32/play32.py --tool {t} --asset {o} --bank docs/cross_effector_wm_3_2/GRASP_SPLIT_32.json --split train --ticks {a.ticks} --seed {3 * i + r} --out {out}")
Path("jobs/p32_play.txt").write_text("".join(x + "\n" for x in L)); print(len(L), "play jobs,", len(tools), "tools")
