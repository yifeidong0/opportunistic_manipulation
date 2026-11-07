"""Phase 2.15 same-scene play videos: the Phase 2.13 renderer (scripts/v213/video213.py: kinematic replay of logged simulator states, simulated
contact forces, grid synchronised by charged tick) with the 2.15 design (60 contexts over 15 tools x 21 objects, fixture families none / i / ii / iii)
and the 2.15 arm names. Two arms give a 1 x 2 grid, four arms the 2 x 2 grid of Phase 2.14.
  PYTHONPATH=src python scripts/v215/video215.py pair --ctx t00-008_pudding_bo-ii --seed 1 --scene 0 --arms G0c G0cw --root results/phase_2_15/play --out results/phase_2_15/videos/pair_wedge_<ctx>_s1_sc0.mp4"""
import argparse, importlib.util, json, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve(); sys.path.insert(0, str(HERE.parents[2] / "src")); sys.argv_backup = list(sys.argv); sys.argv = [sys.argv[0]]
spec = importlib.util.spec_from_file_location("video213", HERE.parents[1] / "v213" / "video213.py"); v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v); sys.argv = sys.argv_backup


def pretty(s):
    s = re.sub(r"^\d+(-[a-z])?_", "", s); s = s.replace("_", " "); return s if len(s) <= 28 else s[:26] + "…"


def setup(design):
    D = json.load(open(design)); v.D = D
    for o in D.get("objects", []):
        v.NAMES.setdefault(o, pretty(o))
    for t in D.get("tools", []):
        v.TOOLN.setdefault(t, pretty(t.split(":")[-1]))
    for c in D["contexts"].values():
        v.NAMES.setdefault(c["object"], pretty(c["object"])); v.TOOLN.setdefault(c["tool"], pretty(c["tool"].split(":")[-1]))
    v.FIXN.update({"none": "no fixture", "i": "straight wall (i)", "ii": "low step (ii)", "iii": "turned wall (iii)"})
    v.ARMN.update({"U": "U · uniform play", "Uw": "Uw · uniform play + wedge family", "G0c": "G0c · local rule, no wedge family", "G0cw": "G0cw · local rule + wedge family (ours)", "Gvw": "Gvw · value transfer + wedge family (ours, wave 2)"})
    orig = v.render_grid
    def render(tr, out, rows, cols, *rest):
        return orig(tr, out, (1 if len(tr) <= 2 else rows), cols, *rest)
    v.render_grid = render


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["pair"]); ap.add_argument("--ctx", required=True); ap.add_argument("--seed", type=int, required=True); ap.add_argument("--scene", type=int, default=0); ap.add_argument("--arms", nargs="+", required=True); ap.add_argument("--root", required=True); ap.add_argument("--out", required=True); ap.add_argument("--design", default="results/phase_2_15/DESIGN_215.json"); a = ap.parse_args()
    setup(a.design); Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    if Path(a.out).exists():
        print("exists", a.out); return
    v.pair(a.ctx, a.seed, a.scene, a.out, arms=tuple(a.arms), root=a.root)
    if Path(a.out).exists():
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "3", "-i", a.out, "-frames:v", "1", "-vf", "scale=1100:-2", a.out[:-4] + ".jpg"], check=False); print("wrote", a.out)


if __name__ == "__main__":
    main()
