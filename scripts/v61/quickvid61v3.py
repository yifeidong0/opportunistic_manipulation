"""Phase 6.1 quick overview of collection v3 (user request 11-29 11:4x): 100 transitions of the play data collected with the CURRENT policy
(collection v3, DECISIONS_61 DW4 / D30: surface-sampled tool contacts, inclined upper-rim contacts, proposal-time feasibility; v2 low fixtures and
sources), one transition from each of up to 100 different training cells (QV3_MIN_CELLS: if fewer cells have v3 data, the remaining transitions
are second transitions from other roots of the same cells, never a repeated transition), concatenated, 3x real time, 0.4 s white separators; scene and sidebar as
scripts/v61/datavid61.py. The header of every transition names the tool contact point used (tip / side+ / side- = the three v1 working faces,
s0..s11 = v3 surface points) and the approach elevation (degrees below horizontal; v3 inclined contacts are 30-60 deg from above).
Selection (fixed, seed 61; not curated by outcome or by contact type): roots whose record says phase61.variant.collection_version == "v3";
cells in a seeded order, round-robin over tools; per cell one transition, target outcome classes rotating rare / mid / common as in quickvid61
(falling back to any class). The selection is computed once and stored in OUT/selection.json, so the parts cannot overlap.
  PYTHONPATH=src ... python scripts/v61/quickvid61v3.py run          (waits for >= 100 cells with v3 transitions, renders 4 parts, 2 at a time)
  -> results/phase_6_1/videos/play_data_100_v3.mp4 (+ copy in interesting_results/61)"""
import argparse, glob, json, math, os, random, shutil, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, "scripts/v61")
from quickvid61 import cls

OUT = Path("results/phase_6_1/videos/quick100_v3"); FINAL = Path("results/phase_6_1/videos/play_data_100_v3.mp4"); N = 100; PARTS = 4; MIN_CELLS = int(os.environ.get("QV3_MIN_CELLS", "100"))
ENV = ["env", "P39_CTX=p55", "P39_SCALE=1.0", "OPLAY_OBJ_COLLISION=decomp", "OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json", "PYTHONPATH=src", "OMP_NUM_THREADS=1"]


def v3_candidates(c):
    out = []
    for ix in sorted(glob.glob(f"results/phase_6_1/data/br/{c}/*/j*/index.json")):
        jd = Path(ix).parent; task = jd.parent.name; I = json.loads(Path(ix).read_text())
        for r, k in I["roots"].items():
            rf = Path(f"results/phase_6_1/data/rec/{c}/{task}/T61/root_{int(r):03d}.json")
            if not rf.exists() or json.loads(rf.read_text()).get("phase61", {}).get("variant", {}).get("collection_version") != "v3":
                continue
            for e in json.loads((jd / f"rec_{k:05d}.json").read_text()):
                if not (e.get("branch") or {}).get("perturb_of") and int(e.get("ticks") or 0) >= 15:
                    u = e.get("u") or {}; a = u.get("a") or [0, 0, 0]; elev = math.degrees(math.asin(max(-1.0, min(1.0, -float(a[2])))))
                    out.append((cls(e), str(jd), int(r), e["transition_id"], str(u.get("face", "?")), round(elev)))
    return out


def select():
    C = json.loads(Path("docs/cross_effector_wm_6_1/CELLS_61.json").read_text())["cells"]; rng = random.Random(61); by_tool = {}
    for c in sorted(C):
        by_tool.setdefault(C[c]["tool"], []).append(c)
    for v in by_tool.values():
        rng.shuffle(v)
    order = []
    while any(by_tool.values()):
        for t in sorted(by_tool):
            if by_tool[t]:
                order.append(by_tool[t].pop(0))
    out = []; want = ["rare", "mid", "common"]; cands = {}
    for c in order:
        cand = v3_candidates(c)
        if not cand:
            continue
        cands[c] = cand; pref = [x for x in cand if x[0] == want[len(out) % 3]] or cand; out.append((c,) + rng.choice(sorted(pref)))
        if len(out) >= N:
            return out
    if len(out) >= MIN_CELLS:                                                                           # fewer than N cells have v3 data: second transitions from other roots of the same cells
        for c in [x[0] for x in out[:]]:
            if len(out) >= N:
                break
            r1 = next(x[3] for x in out if x[0] == c); rest = [x for x in cands[c] if x[2] != r1] or [x for x in cands[c] if x[3] not in {y[4] for y in out if y[0] == c}]
            if rest:
                pref = [x for x in rest if x[0] == want[len(out) % 3]] or rest; out.append((c,) + rng.choice(sorted(pref)))
    return out


def part(a):
    import imageio
    from PIL import ImageFont
    import datavid61 as DV
    import mpc61 as X
    X.inject_grasps(); S = json.loads((OUT / "selection.json").read_text())[a.k::PARTS]; C = json.loads(Path("docs/cross_effector_wm_6_1/CELLS_61.json").read_text())["cells"]
    fonts = (ImageFont.truetype(DV.FONT, 16), ImageFont.truetype(DV.FONT, 12)); f = OUT / f"part{a.k}.mp4"; tmp = str(f) + ".tmp.mp4"
    w = imageio.get_writer(tmp, fps=DV.FPS, codec="libx264", quality=8, macro_block_size=2, pixelformat="yuv420p"); n = 0
    for c, kl, jd, r, tid, face, elev in S:
        kind = "v3 surface point" if face.startswith("s") and face[1:].isdigit() else "working face"
        try:
            DV.render_root(c, Path(jd), r, C, fonts, w, 10 ** 9, pick={tid}, header=f"Play data, collection v3 ({kl} outcome); tool contact {face} ({kind}), approach {elev} deg from horizontal"); n += 1
        except Exception as ex:
            print("render error", c, tid, repr(ex)[:200], flush=True)
    w.close(); os.replace(tmp, f); print("PANEL_DONE part", a.k, n, flush=True)


def run(a):
    OUT.mkdir(parents=True, exist_ok=True); fs = OUT / "selection.json"
    while not fs.exists():
        S = select(); print(time.strftime("%H:%M:%S"), "transitions in the selection:", len(S), "distinct cells:", len({x[0] for x in S}), flush=True)
        if len(S) >= N:
            t = fs.with_suffix(".tmp"); t.write_text(json.dumps(S, indent=0)); os.replace(t, fs); break
        time.sleep(300)
    S = json.loads(fs.read_text()); print("selection", len(S), "distinct cells", len({x[0] for x in S}), "classes", {k: sum(x[1] == k for x in S) for k in ("rare", "mid", "common")},
                                           "v3 surface contacts", sum(x[5].startswith("s") and x[5][1:].isdigit() for x in S), flush=True)
    pend = [k for k in range(PARTS) if not (OUT / f"part{k}.mp4").exists()]; live = []
    while pend or live:
        live = [u for u in live if subprocess.run(["systemctl", "--user", "is-active", "--quiet", f"bdex-{u}.service"]).returncode == 0]
        while pend and len(live) < 2:
            k = pend.pop(0); u = f"p61_qv3_{k}"; subprocess.run(["bash", "scripts/guard/launch.sh", u, "5G", "--env", "opman", "--"] + ENV + ["python", "scripts/v61/quickvid61v3.py", "part", "--k", str(k)]); live.append(u); time.sleep(2)
        time.sleep(15)
    missing = [k for k in range(PARTS) if not (OUT / f"part{k}.mp4").exists()]
    if missing:
        print("PARTS MISSING", missing, "-- rerun `quickvid61v3.py run` (finished parts are kept)", flush=True); return
    lst = OUT / "list.txt"; lst.write_text("".join(f"file 'part{k}.mp4'\n" for k in range(PARTS)))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(FINAL) + ".tmp.mp4"], check=True); os.replace(str(FINAL) + ".tmp.mp4", FINAL)
    d = Path("interesting_results/61"); d.mkdir(parents=True, exist_ok=True); shutil.copy2(FINAL, d / FINAL.name); print("QV3_DONE", FINAL, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["run", "part"]); ap.add_argument("--k", type=int, default=0); a = ap.parse_args()
    run(a) if a.mode == "run" else part(a)
