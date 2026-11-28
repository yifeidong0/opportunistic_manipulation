"""Phase 5.7 video 1 -- training-data composition of the C_all outcome model (results/phase_5_5b/data/grid_pool.pt, N = 90 206 candidates).
Each panel replays ONE recorded training candidate exactly from its saved decision snapshot (canonical restore, then the recorded primitive
parameters through run_prim_full with full state logging, as scripts/v55b/predvid55b.py does) and is rendered at 1.0x by the unchanged Phase 5.5
renderer (scripts/v55/mpcvid55.py / scripts/v5/vid5.py grid5: synchronized freeze, 0.4 s white separators) with a data sidebar.
Pool definition = scripts/v55b/grid55b.py: training-range decision groups (roots 1000-1999, >= 3 admissible candidates) of the sources
  old    = Phase 5.5 teacher / aggregation decision groups (results/phase_5_5/data/{t0,t1,bagg,dagger1/labels})
  T1flip = T1 teacher with face-change goals (results/phase_5_5b/data/flip)
  edge   = edge-state flip-seek collection (results/phase_5_5b/data/edge)
  refine = refinement-state seek collection (results/phase_5_5b/data/refine)
and categories grid55b.cat_of (face change = support face changes and not lost; refinement = slide / poke / yaw-arc without face change or loss;
other = everything else, including lost). The scan recomputes the per-source counts and must reproduce results/phase_5_5b/analysis/grid_pool.json.
Selection rule (fixed): per cell (source x category, plus one 'lost' cell over all sources), candidates whose trial has a saved snapshot, ordered
by sha256(file|decision|candidate); a candidate is accepted when its exact replay reproduces the recorded settled end (same support face,
< 3 deg, < 1.5 cm planar COM); otherwise it is skipped and listed. Round r of the video shows the r-th accepted candidate of every cell; a cell
without enough accepted candidates is dropped (the grid shrinks, never a blank panel).
  select: P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src python scripts/v57/datavid57.py select --out results/phase_5_7/videos/data
  render: ... python scripts/v57/datavid57.py grid --spec results/phase_5_7/videos/data/spec_data.json --out results/phase_5_7/videos/data_composition.mp4"""
import argparse, glob, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]; os.chdir(ROOT)
sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b")

SRC_NAME = {"old": "Phase 5.5 teacher decision groups", "T1flip": "teacher with face-change goals", "edge": "edge-state flip-seek collection", "refine": "refinement-state seek collection"}
SRC_SHORT = {"old": "Phase 5.5 teacher", "T1flip": "teacher, face-change goals", "edge": "edge-state flip-seek", "refine": "refinement-state seek"}
CAT_NAME = {"face": "face change", "refine": "refinement", "other": "other motion", "lost": "lost (off table or out of range)"}
CAT_COL = {"face": (255, 170, 60), "refine": (110, 220, 130), "other": (170, 200, 255), "lost": (240, 100, 90)}
SRC_COL = {"old": (230, 230, 120), "T1flip": (255, 150, 200), "edge": (120, 210, 255), "refine": (160, 240, 170)}
CELLS = [("old", "refine"), ("old", "other"), ("old", "face"), ("T1flip", "refine"), ("T1flip", "face"), ("refine", "refine"), ("edge", "other"), ("edge", "face"), (None, "lost")]
DATA = Path("results/phase_5_5b/data"); P56 = dict(onpol=dict(n=7370, face=284, refine=3904, other=3182, lost=140), teach=dict(n=6528, face=317, refine=2904, other=3307, lost=234))
TOL = dict(deg=3.0, cm=1.5)


def key_of(f, d, j):
    return hashlib.sha256(f"{f}|{d}|{j}".encode()).hexdigest()


def scan():
    import pc55b as PC
    from grid55b import REFINE_FAMS
    srcs = [(s, "old") for s in PC.TRAIN_SRC] + [(str(DATA / "flip"), "T1flip"), (str(DATA / "edge"), "edge"), (str(DATA / "refine"), "refine")]; rows = []; t0 = time.time()
    for src, sname in srcs:
        for f in sorted(glob.glob(f"{src}/*/*/root_*.json")):
            if not Path(f).stem.split("_")[-1].isdigit():
                continue
            r = json.loads(Path(f).read_text()); rt = int(r["root"])
            if r.get("status") != "DONE" or not r.get("record") or not (1000 <= rt <= 1999):
                continue
            z = np.load(Path(f).parent / r["record"]); decs = {int(x["decision"]): x for x in r["decisions"]}; fs = set(z.files); snap = bool(r.get("snapshots")) and (Path(f).parent / str(r.get("snapshots"))).exists()
            for d in sorted({int(k.split("/")[0][1:]) for k in z.files}):
                if f"d{d}/valid" not in fs or d not in decs:
                    continue
                ok = z[f"d{d}/ok"].astype(bool); valid = z[f"d{d}/valid"]
                if ok.sum() < 3:
                    continue
                eR = z[f"d{d}/end_R"].astype(float); ec = z[f"d{d}/end_com"].astype(float); lo = z[f"d{d}/lost"]; cR = z[f"d{d}/st_cR"].astype(float); cm = z[f"d{d}/st_com"].astype(float)
                for j in range(len(valid)):
                    if not ok[j]:
                        continue
                    R0 = cR[min(j, len(cR) - 1)]; c0 = cm[min(j, len(cm) - 1)]; lost = bool(lo[j]); fam = decs[d]["cands"][int(valid[j])]["u"]["family"]; mode = PC.pmode(R0, eR[j], c0, ec[j], lost)
                    cat = "face" if mode == 3 else ("refine" if (fam in REFINE_FAMS and mode in (0, 1, 2)) else "other")
                    rows.append(dict(key=key_of(f, d, j), file=f, src=sname, task=r["task"], root=rt, d=d, j=j, ci=int(valid[j]), family=fam, mode=int(mode), cat=cat, lost=lost, snap=snap, R0=R0, c0=c0, Re=eR[j], ce=ec[j]))
        print(f"scan {src}: {len(rows)} rows, {time.time() - t0:.0f} s", flush=True)
    return rows


def counts(rows):
    out = dict(n=len(rows), **{c: sum(r["cat"] == c for r in rows) for c in ("face", "refine", "other")}, lost=sum(r["lost"] for r in rows), by_source={})
    for s in ("old", "T1flip", "edge", "refine"):
        rs = [r for r in rows if r["src"] == s]; out["by_source"][s] = dict(n=len(rs), **{c: sum(r["cat"] == c for r in rs) for c in ("face", "refine", "other")}, lost=sum(r["lost"] for r in rs), with_snapshot=sum(r["snap"] for r in rs))
    return out


def replay(Cc, row, out, ctx):
    """Exact replay of one recorded candidate from its decision snapshot (predvid55b machinery). Returns (accepted, info, log arrays)."""
    import torch
    from scipy.spatial.transform import Rotation as R
    PB = ctx["PB"]; PC = ctx["PC"]; P38 = PB.MP.P38; P311 = PB.MP.P311
    f = Path(row["file"]); r = json.loads(f.read_text()); snap = torch.load(f.parent / r["snapshots"], weights_only=False)[row["d"]]; com_b = np.asarray(json.loads((f.parent / "manifest.json").read_text())["com_b"], float)
    dec = next(x for x in r["decisions"] if int(x["decision"]) == row["d"]); uu = {k: (np.asarray(v, float) if isinstance(v, list) else v) for k, v in dec["cands"][row["ci"]]["u"].items() if k not in ("route", "stage", "src")}
    sc = r["scene"]; PB.MP.P39._cur["phys"] = Cc.phys5; fx = [dict(name=f"fx{q}", center=f_["center"], half=f_["half"], yaw=f_.get("yaw", 0.0), mu=f_.get("mu", 0.6)) for q, f_ in enumerate(sc["fixtures"])]; bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]
    env = P38.make_rigid_env(Cc.a.tool, Cc.T_GT, grasp_width=Cc.grasp["width"], tool_collision="coacd", object_spec=Cc.spec, fixtures=fx); u = env.unwrapped; env.reset(seed=int(sc["seed"]))
    try:
        u.set_state_dict(PB.to_torch(snap, u.get_state_dict())); u.agent.controller.reset(); m0 = u.measure(); geom = P311.PhysicalToolGeometry(Cc.a.tool, u.tool_info, m0["T_GT"], working=(0.0, 0.3))
        rec, tr, _ = PB.run_prim_full(env, u, geom, u.obj, bx, dict(uu), saved=None, log=True); m1 = u.measure(); R1 = PB.wxyz_to_R(m1["q"]).as_matrix(); c1 = np.asarray(m1["p"], float) + R1 @ com_b
    finally:
        env.close()
    e_r = PB.geod(R1, row["Re"]); e_p = 100 * float(np.linalg.norm(c1[:2] - row["ce"][:2])); same = PC.face_of(R1) == PC.face_of(row["Re"])
    L = {kk: np.asarray(tr[kk]) for kk in ("qpos", "cube_p", "cube_q", "tool_p", "tool_q", "tokens", "agg_J", "phase")}; n = len(L["phase"]); L["family"] = np.array([uu["family"]] * n); L["decision"] = np.full(n, row["d"])
    Rm0 = R.from_quat(L["cube_q"][0][[1, 2, 3, 0]]); com = L["cube_p"][0] + Rm0.apply(com_b)
    info = dict(replay_err_deg=float(e_r), replay_err_cm=float(e_p), same_face=bool(same), ticks=int(n), start_com=com.tolist(), start_p=L["cube_p"][0].tolist(), start_q=L["cube_q"][0].tolist(), scene=sc, com_b=com_b.tolist())
    return bool(same and e_r < TOL["deg"] and e_p < TOL["cm"]), info, L


def select(a):
    import torch
    import pc55b as PC
    import predict55b as PB
    from scipy.spatial.transform import Rotation as R
    out = Path(a.out); (out / "cache").mkdir(parents=True, exist_ok=True); rows = scan(); C = counts(rows); ref = json.loads(Path("results/phase_5_5b/analysis/grid_pool.json").read_text())["pool"]
    match = all(C["by_source"][s][k] == ref["by_source"][s][k] for s in ref["by_source"] for k in ("n", "face", "refine", "other")) and C["n"] == ref["n"]; print("counts", json.dumps(C), "match grid_pool.json:", match, flush=True)
    if not match:
        raise SystemExit("scan does not reproduce grid_pool.json counts -- refusing to label shares")
    P5 = PB.MP.P5; P38 = PB.MP.P38; split = json.loads(P38.P31.split_file().read_text()); sysd = P5.ASSETS["systems"]["B"]; grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]
    ns = argparse.Namespace(asset=sysd["asset"], tool=P5.ASSETS["tool"], seed=5590, pool=30, k=8, decisions=10, settle=14, scene_limit=900, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    Cc = P5.Collector5(ns, split, grasp, "B"); ctx = dict(PB=PB, PC=PC)
    pools = {}
    for s, c in CELLS:
        rs = [r for r in rows if r["snap"] and ((r["lost"]) if c == "lost" else (r["src"] == s and r["cat"] == c and not r["lost"]))]; pools[(s, c)] = sorted(rs, key=lambda r: r["key"]); print("cell", s, c, len(rs), "with snapshot", flush=True)
    acc = {k: [] for k in pools}; skipped = []; tried = {k: 0 for k in pools}
    for rnd in range(a.rounds):
        for k, pool in pools.items():
            while len(acc[k]) <= rnd and tried[k] < min(len(pool), a.max_tries):
                row = pool[tried[k]]; tried[k] += 1; cf = out / "cache" / f"{row['key'][:16]}.json"; fn = f"data_{row['src']}_{k[1]}_r{row['root']}_d{row['d']}_c{row['ci']}"
                if cf.exists():
                    res = json.loads(cf.read_text())
                else:
                    t0 = time.time(); ok, info, L = replay(Cc, row, out, ctx); res = dict(ok=ok, key=row["key"], fn=fn, **{kk: info[kk] for kk in ("replay_err_deg", "replay_err_cm", "same_face", "ticks")}, wall_s=round(time.time() - t0, 1))
                    if ok:
                        np.savez_compressed(out / f"{fn}_log.npz", **L); R0 = row["R0"]; Re = row["Re"]
                        di = dict(src=row["src"], src_name=SRC_NAME[row["src"]], cat=("lost" if row["lost"] else row["cat"]), pool_cat=row["cat"], lost=row["lost"], family=row["family"], task=row["task"], root=row["root"], d=row["d"], ci=row["ci"], file=row["file"],
                                  rot_deg=PB.geod(Re, R0), com_cm=100 * float(np.linalg.norm(row["ce"][:2] - row["c0"][:2])), face0=PC.face_of(R0), face_end=PC.face_of(Re), replay_err_deg=info["replay_err_deg"], replay_err_cm=info["replay_err_cm"])
                        q = R.from_matrix(Re).as_quat(); pr = dict(task=row["task"], tag="TrainData", root=row["root"], arm="sim", goal=dict(kind="full", scored_pos=False, needs_face=False, q_wxyz=[float(q[3]), float(q[0]), float(q[1]), float(q[2])], xy=row["ce"][:2].tolist()),
                                      data_info=di, pool="full", start=dict(p=info["start_p"], q=info["start_q"], com=info["start_com"], face=di["face0"]), decisions=[], n_decisions=row["d"] + 1, success=False, lost=row["lost"], face_change=row["cat"] == "face", log=f"{fn}_log.npz", log_ticks=info["ticks"], scene=info["scene"], status="DONE")
                        tmp = out / f"{fn}.json.tmp"; tmp.write_text(json.dumps(pr)); os.replace(tmp, out / f"{fn}.json")
                    tmp = Path(str(cf) + ".tmp"); tmp.write_text(json.dumps(res)); os.replace(tmp, cf)
                print("round", rnd, k, "ok" if res["ok"] else "SKIP", json.dumps({kk: res[kk] for kk in ("replay_err_deg", "replay_err_cm", "same_face", "ticks")}), res.get("wall_s"), flush=True)
                if res["ok"]:
                    acc[k].append(dict(rec=str(out / f"{res['fn']}.json"), ticks=res["ticks"], key=row["key"], replay_err_deg=res["replay_err_deg"], replay_err_cm=res["replay_err_cm"]))
                else:
                    skipped.append(dict(cell=f"{k[0] or 'any source'} / {k[1]}", file=row["file"], root=row["root"], d=row["d"], candidate=row["ci"], replay_err_deg=res["replay_err_deg"], replay_err_cm=res["replay_err_cm"], same_face=res["same_face"], reason="replay did not reproduce the recorded settled end (" + ("different support face" if not res["same_face"] else f"{res['replay_err_deg']:.1f} deg / {res['replay_err_cm']:.2f} cm") + f"; tolerance {TOL['deg']} deg / {TOL['cm']} cm, same face)"))
    write_spec(out, pools, acc, skipped, C, a.rounds)


def write_spec(out, pools, acc, skipped, C, rounds):
    keep = [k for k in pools if len(acc[k]) >= rounds]; dropped = [f"{k[0] or 'any source'} / {k[1]}" for k in pools if len(acc[k]) < rounds]
    for n_ok, cols in ((9, 3), (8, 4), (6, 3), (4, 2), (3, 3), (2, 2), (1, 1)):
        if len(keep) >= n_ok:
            dropped += [f"{k[0] or 'any source'} / {k[1]} (grid shape)" for k in keep[n_ok:]]; keep = keep[:n_ok]; break
    slots = []; ticks = []; shown = []
    for rnd in range(rounds):
        sl = []
        for k in keep:
            e = acc[k][rnd]; r = json.loads(Path(e["rec"]).read_text()); di = r["data_info"]; sl.append(dict(rec=e["rec"], style="slimforce", label=f"training · {di['task']} root {di['root']} · dec {di['d']} · cand {di['ci']}")); shown.append(dict(round=rnd + 1, cell=f"{k[0] or 'any source'} / {k[1]}", **{kk: di[kk] for kk in ("src", "src_name", "cat", "lost", "family", "task", "root", "d", "ci", "file", "rot_deg", "com_cm", "face0", "face_end", "replay_err_deg", "replay_err_cm")}, ticks=e["ticks"]))
        slots.append(sl); ticks.append(min(max(json.loads(Path(p["rec"]).read_text())["log_ticks"] for p in sl), 901))
    rule = (f"per cell (source x outcome category, plus one 'lost' cell over all sources), candidates of trials with a saved decision snapshot ordered by sha256(file|decision|candidate); "
            f"accepted when the exact replay from the snapshot reproduces the recorded settled end (same support face, < {TOL['deg']} deg, < {TOL['cm']} cm planar COM); round r shows the r-th accepted candidate of each cell")
    spec = dict(cols=dict({9: 3, 8: 4, 6: 3, 4: 2, 3: 3, 2: 2, 1: 1})[len(keep)], cap=900, episode="data", slots=slots, slot_ticks=ticks, rule=rule)
    (out / "spec_data.json").write_text(json.dumps(spec, indent=1))
    cap = dict(video="results/phase_5_7/videos/data_composition.mp4", what="Training-data composition of the C_all outcome model (planning-consistent face head, results/phase_5_5b/models/ctl/C_all): each panel is one recorded training candidate re-executed exactly from its saved decision snapshot at 1.0x simulation speed; the sidebar names its source and outcome and shows the measured dataset shares.",
               selection_rule=rule, cells=[f"{k[0] or 'any source'} / {k[1]}" for k in keep], cells_dropped=dropped, rounds=rounds, shown=shown, skipped=skipped,
               proportions=dict(note="pool = results/phase_5_5b/data/grid_pool.pt (summary results/phase_5_5b/analysis/grid_pool.json), categories scripts/v55b/grid55b.py cat_of; 'lost' is a flag counted inside 'other' (recomputed by this script's scan, which reproduces grid_pool.json exactly)", **C),
               phase56_increments=dict(note="Phase 5.6 additions (results/phase_5_6/analysis/collect56.md); NOT part of N = 90 206", **P56),
               source_names=SRC_NAME, category_definitions=dict(face="support face changes and the object is not lost", refine="slide / poke / yaw-arc primitive without face change or loss", other="any other candidate (other families, larger motions without face change, and lost)", lost="settled end classified physically lost by the recorder (phys_lost: COM height changed beyond the threshold, COM past the table edge, or COM beyond the workspace radius)"),
               rendering="scripts/v57/datavid57.py grid -> scripts/v5/vid5.py grid5 (video210b.render_slot): 3 frames per 0.1 s simulation tick at 30 fps (1.0x), early-ending panels hold their final frame until the longest panel ends, 0.4 s white separator after every round")
    (out / "caption_data.json").write_text(json.dumps(cap, indent=1)); print("SPEC_DONE", len(keep), "cells x", rounds, "rounds; skipped", len(skipped), "; dropped", dropped, flush=True)


def grid(a):
    from PIL import Image, ImageDraw, ImageFont
    import vid55b as VB
    V = VB.V; V.v.SB = 330; FONT = V.v.FONT; FC = {}
    sys.path.insert(0, "scripts/v57"); import lowmem57; lowmem57.install(V.v)                     # low-memory, resumable grid stacking

    def font(sz):
        if sz not in FC:
            FC[sz] = ImageFont.truetype(FONT, sz)
        return FC[sz]

    class DataEpisode(V.Episode52):
        def frame(self, k, fonts):
            can = super().frame(k, fonts); k = min(k, self.n - 1); dc = ImageDraw.Draw(can); x0 = V.v.VW + 8; W = V.v.SB - 14; dc.rectangle([V.v.VW, 0, V.v.VW + V.v.SB, V.v.VH], fill=(18, 20, 24)); di = self.r["data_info"]; lg = self.r["legend"]; y = 6

            def put(s, col, sz=13, dx=0, right=None, step=16):
                nonlocal y
                f = font(sz)
                while dc.textlength(s, font=f) > W - dx and sz > 10:
                    sz -= 1; f = font(sz)
                if dc.textlength(s, font=f) > W - dx:
                    print("TRUNCATION", s, flush=True)
                dc.text((x0 + dx, y), s, font=f, fill=col)
                if right is not None:
                    dc.text((x0 + W - dc.textlength(right, font=f), y), right, font=f, fill=col)
                y += step
            Rk = V.wxyz_to_R(self.L["cube_q"][k]); R0 = V.wxyz_to_R(self.L["cube_q"][0]); ck = np.asarray(self.L["cube_p"][k], float) + Rk.apply(self.com_b); c0 = np.asarray(self.L["cube_p"][0], float) + R0.apply(self.com_b)
            put("Training data: one recorded candidate", (120, 180, 255), 16, step=20); put("exact replay from its saved decision snapshot", (170, 170, 170), 12)
            put("source: " + di["src_name"], SRC_COL[di["src"]], 13); put("outcome: " + CAT_NAME[di["cat"]].upper(), CAT_COL[di["cat"]], 14, step=18); put("primitive: " + V.FAM.get(di["family"], di["family"]), (215, 215, 215))
            put("recorded settled change (start -> end):", (200, 200, 200), 12); put(f"rotation {di['rot_deg']:.0f}°  ·  COM shift {di['com_cm']:.1f} cm", (255, 225, 130), 13, dx=8)
            put(f"support face {di['face0']} -> {di['face_end']}" + ("  (changed)" if di["face0"] != di["face_end"] else "  (same)"), (255, 225, 130), 13, dx=8)
            put(f"now: {V.geodesic_deg(Rk, R0):.0f}°  ·  {100 * np.linalg.norm(ck[:2] - c0[:2]):.1f} cm from start", (205, 205, 205), 12, dx=8)
            put(f"replay vs record: {di['replay_err_deg']:.1f}° · {di['replay_err_cm']:.2f} cm", (150, 150, 150), 12, dx=8)
            y += 3; dc.line([(x0, y), (x0 + W, y), ], fill=(80, 80, 90)); y += 5
            put(f"C_all training pool: N = {lg['n']:,} candidates".replace(",", " "), (235, 235, 235), 13, step=17); put("by source", (150, 150, 150), 11, step=14)
            for s in ("edge", "old", "T1flip", "refine"):
                b = lg["by_source"][s]; me = s == di["src"]; put(("▶ " if me else "   ") + SRC_SHORT[s], SRC_COL[s] if me else (175, 175, 175), 12, right=f"{b['n']:,}  {100 * b['n'] / lg['n']:.1f} %".replace(",", " "), step=15)
            put("by outcome", (150, 150, 150), 11, step=14)
            for c in ("other", "refine", "face"):
                me = c == di["cat"] or (c == "other" and di["cat"] == "lost"); put(("▶ " if me else "   ") + CAT_NAME[c], CAT_COL[c] if me else (175, 175, 175), 12, right=f"{lg[c]:,}  {100 * lg[c] / lg['n']:.1f} %".replace(",", " "), step=15)
            me = di["cat"] == "lost"; put(("▶ " if me else "   ") + "  of which lost", CAT_COL["lost"] if me else (175, 175, 175), 12, right=f"{lg['lost']:,}  {100 * lg['lost'] / lg['n']:.1f} %".replace(",", " "), step=15)
            put("Phase 5.6 added (not in N): on-policy 7 370,", (150, 150, 150), 11, step=13); put("teacher 6 528 candidates", (150, 150, 150), 11, dx=8, step=16)
            y = V.v.VH - 50; xx = x0
            for txt, sq in (("simulated contact force (N):", None), ("", (255, 140, 30)), ("tool", None), ("", (40, 210, 90)), ("rail", None)):
                if sq:
                    dc.rectangle([xx + 2, y + 3, xx + 12, y + 13], fill=sq); xx += 16
                else:
                    dc.text((xx, y), txt, font=font(11), fill=(170, 170, 170)); xx += dc.textlength(txt + " ", font=font(11))
            y += 15
            put(self.label, (130, 130, 130), 11, step=14); put(f"sim {k / 10:.1f} s · tick {k} · playback 1.0×", (130, 130, 130), 11)
            return can

    spec = json.loads(Path(a.spec).read_text()); cap = json.loads((Path(a.spec).parent / "caption_data.json").read_text()); lg = cap["proportions"]
    for sl in spec["slots"]:
        for p in sl:
            r = json.loads(Path(p["rec"]).read_text())
            if r.get("legend") != lg:
                r["legend"] = lg; tmp = Path(p["rec"] + ".tmp"); tmp.write_text(json.dumps(r)); os.replace(tmp, p["rec"])
    V.V5.Episode5 = DataEpisode; Path(a.out).parent.mkdir(parents=True, exist_ok=True); V.V5.grid5(spec, a.out, a.only, False)
    print("GRID_DONE", a.out, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["select", "grid"]); ap.add_argument("--out", required=True); ap.add_argument("--spec", default=None); ap.add_argument("--rounds", type=int, default=3); ap.add_argument("--max-tries", type=int, default=12); ap.add_argument("--only", type=int, default=None); a = ap.parse_args()
    select(a) if a.mode == "select" else grid(a)
