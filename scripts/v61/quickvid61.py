"""Phase 6.1 quick overview (user request 11-28 09:3x): 100 transitions of the collected play data, ONE transition from each of 100
DIFFERENT training cells, concatenated, 3x real time (one frame per 0.1 s tick at 30 fps), 0.4 s white separators; same scene + sidebar as
scripts/v61/datavid61.py (six-coloured goal / current cubes, tool, grasp, object, fixture, physics, task, primitive, measured outcome).
Selection (fixed, seed 61): cells with data in a seeded order, round-robin over tools so tools and objects are spread; per cell one
transition, target classes rotating rare / mid / common (face change or pivot >= 20 deg / yaw or >= 5 deg / other), falling back to any class.
Rendered in 4 parallel parts (--part k of 4), then concatenated.
  P39_CTX=p55 ... PYTHONPATH=src python scripts/v61/quickvid61.py part --k 0   (k = 0..3);   python scripts/v61/quickvid61.py concat"""
import argparse, glob, json, os, random, subprocess, sys
from pathlib import Path

sys.path.insert(0, "scripts/v61")
OUT = Path("results/phase_6_1/videos/quick100"); PIV = {"tpivot", "hpivot", "eflip5", "seat"}


def cls(e):
    th = float(e.get("theta_rel_deg") or 0.0)
    return "rare" if e.get("face_change") in (True, "True") or (e.get("family") in PIV and th >= 20) else ("mid" if e.get("family") == "yawarc" or th >= 5 else "common")


def selection_all():
    return selection(cap=300)


def selection(cap=100):
    C = json.loads(Path("docs/cross_effector_wm_6_1/CELLS_61.json").read_text())["cells"]; rng = random.Random(61); by_tool = {}
    for c in sorted(C):
        if glob.glob(f"results/phase_6_1/data/br/{c}/*/j*/index.json"):
            by_tool.setdefault(C[c]["tool"], []).append(c)
    for v in by_tool.values():
        rng.shuffle(v)
    order = []; used_obj = {}
    while len(order) < 200 and any(by_tool.values()):
        for t in sorted(by_tool):
            if by_tool[t] and len(order) < 200:
                cs = sorted(by_tool[t], key=lambda c: used_obj.get(C[c]["system"], 0)); c = cs[0]; by_tool[t].remove(c); order.append(c); used_obj[C[c]["system"]] = used_obj.get(C[c]["system"], 0) + 1
    out = []; want = ["rare", "mid", "common"]
    for i, c in enumerate(order):
        cand = []
        for ix in sorted(glob.glob(f"results/phase_6_1/data/br/{c}/*/j*/index.json")):
            I = json.loads(Path(ix).read_text())
            for r, k in I["roots"].items():
                for e in json.loads((Path(ix).parent / f"rec_{k:05d}.json").read_text()):
                    if not (e.get("branch") or {}).get("perturb_of") and int(e.get("ticks") or 0) >= 15:
                        cand.append((cls(e), Path(ix).parent, int(r), e["transition_id"]))
        if not cand:
            continue
        pref = [x for x in cand if x[0] == want[i % 3]] or cand; out.append((c,) + rng.choice(pref))
        if len(out) >= cap:
            break
    return out


def part(a):
    import imageio
    from PIL import ImageFont
    import datavid61 as DV
    import mpc61 as X
    X.inject_grasps()
    if a.k == 4:                                                                                        # top-up part: cells not yet shown in parts 0-3, until 100 distinct cells
        used = {d["cell"] for k in range(4) for d in json.load(open(OUT / f"part{k}.json"))}; S = [x for x in selection_all() if x[0] not in used][:100 - len(used)]
    else:
        S = selection()[:91][a.k::4]
    C = json.loads(Path("docs/cross_effector_wm_6_1/CELLS_61.json").read_text())["cells"]; OUT.mkdir(parents=True, exist_ok=True)
    fonts = (ImageFont.truetype(DV.FONT, 16), ImageFont.truetype(DV.FONT, 12)); f = OUT / f"part{a.k}.mp4"; tmp = str(f) + ".tmp.mp4"
    w = imageio.get_writer(tmp, fps=DV.FPS, codec="libx264", quality=8, macro_block_size=2, pixelformat="yuv420p"); n = 0
    for c, kl, jd, r, tid in S:
        try:
            DV.render_root(c, jd, r, C, fonts, w, 10 ** 9, pick={tid}, header=f"Collected play data ({kl} outcome)"); n += 1
        except Exception as ex:
            print("render error", c, tid, repr(ex)[:200], flush=True)
    w.close(); os.replace(tmp, f); json.dump([dict(cell=c, cls=kl, root=r, tid=tid) for c, kl, jd, r, tid in S], open(OUT / f"part{a.k}.json", "w"), indent=1); print("PART_DONE", a.k, n, flush=True)


def concat(a):
    lst = OUT / "list.txt"; lst.write_text("".join(f"file 'part{k}.mp4'\n" for k in range(5))); out = Path("results/phase_6_1/videos/play_data_100.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out) + ".tmp.mp4"], check=True); os.replace(str(out) + ".tmp.mp4", out); print(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["part", "concat"]); ap.add_argument("--k", type=int, default=0); a = ap.parse_args()
    part(a) if a.mode == "part" else concat(a)
