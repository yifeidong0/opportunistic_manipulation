"""Phase 2.14 videos: the Phase 2.13 renderer (scripts/v213/video213.py: kinematic replay of logged simulator states, 0.6x, simulated contact forces,
same-scene 2x2 grid synchronised by charged tick) with the 2.14 design, names and records. Pair mode only.
  PYTHONPATH=src python scripts/v214/video214.py pair --ctx T0-O0-i --seed 1 --scene 0 --arms U G0c Ua Gg --root results/phase_2_14/play --out results/phase_2_14/videos/pair_play_T0-O0-i_s1_sc0.mp4"""
import argparse, importlib.util, json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve(); sys.path.insert(0, str(HERE.parents[2] / "src")); sys.argv_backup = list(sys.argv); sys.argv = [sys.argv[0]]
spec = importlib.util.spec_from_file_location("video213", HERE.parents[1] / "v213" / "video213.py"); v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v); sys.argv = sys.argv_backup
D = json.load(open("results/phase_2_14/DESIGN_214.json")); v.D = D
v.NAMES.update({"008_pudding_box": "pudding box (O3)", "061_foam_brick": "foam brick (O4)", "073-e_lego_duplo": "lego brick (O5)", "Whey_Protein_Chocolate_12_Packets": "protein box (P, unseen instance)", "SCHOOL_BUS": "toy bus (Q, unseen category)", "036_wood_block": "wood block (O0)", "003_cracker_box": "cracker box (O1)", "Wrigley_Orbit_Mint_Variety_18_Count": "Wrigley box (O2)"})
v.TOOLN.update({"ycb:040_large_marker": "large marker (T0)", "ycb:011_banana": "banana (T1)", "ycb:004_sugar_box": "sugar box (T2)", "ycb:013_apple": "apple (T3)", "ycb:030_fork": "fork (T4)", "ycb:007_tuna_fish_can": "tuna can (T5)", "ycb:037_scissors": "scissors (H, unseen category)"})
v.ARMN.update({"U": "U · uniform play", "G0c": "G0c · local rule", "Ua": "Ua · random restore", "Gg": "Gg · global frontier", "Gn": "Gn · novelty-only archive", "Gh": "Gh · chain + jump", "Gt": "Gt · cold-start transfer", "Gts": "Gts · shuffled transfer"})


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["pair"]); ap.add_argument("--ctx", required=True); ap.add_argument("--seed", type=int, required=True); ap.add_argument("--scene", type=int, default=0); ap.add_argument("--arms", nargs="+", required=True); ap.add_argument("--root", required=True); ap.add_argument("--out", required=True); a = ap.parse_args()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    if Path(a.out).exists():
        print("exists", a.out); return
    v.pair(a.ctx, a.seed, a.scene, a.out, arms=tuple(a.arms), root=a.root)
    if Path(a.out).exists():
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "3", "-i", a.out, "-frames:v", "1", "-vf", "scale=1100:-2", a.out[:-4] + ".jpg"], check=False); print("wrote", a.out)


if __name__ == "__main__":
    main()
