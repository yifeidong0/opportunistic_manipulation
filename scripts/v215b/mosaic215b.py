"""3x3 overall MPC rollout mosaic (Phase 2.15 / 2.15b) by the Phase 2.10b rule (scripts/v210b/make_videos210b.py, revised 2026-11-05): rows = task
family reorientation / reposition / repose; columns = in-domain (training object and tool, no or in-domain fixture) / one held-out axis (object, tool
or OOD fixture) / all held out (held-out object and tool, OOD fixture); per panel N_S successes that finished by tick 400 then N_F failures (first
200 ticks shown), by trial id; no blank panels (N_S / N_F lowered to what every panel can fill, reported). Slim style (video215b.py) with the slim
force annotation. Writes the spec, one render job per synchronised slot and a concat command.
  python scripts/v215b/mosaic215b.py --ctrl ours215c --root results/phase_2_15/mpc --name "ours215c" [--ns 6 --nf 2] -> results/phase_2_15b/videos/mosaic_<ctrl>.json, jobs/p215b_mosaic_<ctrl>.txt"""
import argparse, json
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument("--ctrl", required=True); ap.add_argument("--root", default="results/phase_2_15/mpc"); ap.add_argument("--name", default=None); ap.add_argument("--ns", type=int, default=6); ap.add_argument("--nf", type=int, default=2); ap.add_argument("--style", default="slimforce"); ap.add_argument("--out", default="results/phase_2_15b/videos"); a = ap.parse_args()
M = json.load(open("docs/cross_effector_wm_2_11/MANIFEST_210B_official.json")); FAM = ("reorientation", "reposition", "repose"); CAP = 200; O = Path(a.out); O.mkdir(parents=True, exist_ok=True); name = a.name or a.ctrl
R = {}
for f in sorted((Path(a.root) / a.ctrl / "official_t600").glob("*.json")):
    r = json.loads(f.read_text())
    if not r.get("invalid_start"):
        R[r["id"]] = dict(path=str(f), ok=bool(r["success"]), t=r["t_success"], fam=r["family"], cell=r["id"].rsplit("_", 1)[0])


def col_of(cell):
    o = cell.split("_")[1]; fx = cell.split("_")[2]
    if o == "trtr" and fx in ("none", "id"):
        return 0
    if o == "tete" and fx == "ood":
        return 2
    held = (o[:2] == "te") + (o[2:] == "te") + (fx == "ood"); return 1 if held == 1 else None


P = {}; ns, nf = a.ns, a.nf
for fi, fam in enumerate(FAM):
    for c in range(3):
        pool = [r for i, r in sorted(R.items()) if r["fam"] == fam and col_of(r["cell"]) == c]
        P[(fi, c)] = ([r for r in pool if r["ok"] and r["t"] is not None and r["t"] <= 400], [r for r in pool if not r["ok"]])
ns = min(ns, min(len(v[0]) for v in P.values())); nf = min(nf, min(len(v[1]) for v in P.values()))
slots = [[dict(rec=(P[(fi, c)][0] + P[(fi, c)][1])[k]["path"] if k < ns else P[(fi, c)][1][k - ns]["path"], manifest="official", style=a.style, label=f"{name} · {['in-domain', 'one held-out axis', 'all held out'][c]}") for fi in range(3) for c in range(3)] for k in range(ns + nf)]
spec = dict(cols=3, cap=400, slot_caps=[400] * ns + [CAP] * nf, title=f"{name}: rows reorientation / reposition / repose; columns in-domain / one held-out axis / all held out; {ns} successes then {nf} failures per panel", slots=slots, rule="make_videos210b.py mosaic rule (2026-11-05 revision), slim style", ns=ns, nf=nf, available={f"{FAM[fi]}|col{c}": [len(v[0]), len(v[1])] for (fi, c), v in P.items()})
sf = O / f"mosaic_{a.ctrl}.json"; sf.write_text(json.dumps(spec, indent=1)); E = "env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src"; L = [f"p215bm_{a.ctrl}_{i} 5G -- {E} python scripts/v215b/video215b.py grid --spec {sf} --out {O / f'mosaic_{a.ctrl}.mp4'} --only {i}" for i in range(ns + nf)]
jf = Path(f"jobs/p215b_mosaic_{a.ctrl}.txt"); jf.write_text("".join(x + "\n" for x in L)); Path(str(jf) + ".done").unlink(missing_ok=True); (O / f"mosaic_{a.ctrl}_concat.sh").write_text(f"{E} python scripts/v215b/video215b.py concat --spec {sf} --out {O / f'mosaic_{a.ctrl}.mp4'}\n")
print(f"{a.ctrl}: {len(R)} valid records; per panel successes/failures available", spec["available"], "-> ns", ns, "nf", nf, ";", len(L), "slot jobs")
