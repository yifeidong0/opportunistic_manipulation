"""Gate B comparator: L1 closed-loop imagination (imagine38) evaluated on held-out seg38 rows against the simulator truth, with the same metrics as
the macro model (macro38.metrics). No simulator is used: the start measurement is rebuilt from tick 0 of the segment's shard, the tool
geometry from the cached tool assets, the object from its mesh, the fixture from the scene. Also reports the L1 open-loop mismatch proxy
(imagined duration vs measured). Rows: all validation face-change rows plus a hash-selected subset of the others (--n).
  OPLAY_SPLIT=... PYTHONPATH=src OPLAY_DEVICE=cpu python scripts/v38/l1imag38.py --seg results/phase_3_8/segments/seg38_pilot.npz --wm results/phase_3_8/models/l1_pilot --tag l1_pilot --n 400 --out results/phase_3_8/analysis/l1imag_pilot.json"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src")
from opportunistic_play.common import R_to_wxyz, wxyz_to_R
from opportunistic_play.envs.effectors import EFFECTORS, ensure_registered
from opportunistic_play.envs.physical_tool import PhysicalToolGeometry, tool_assets
from opportunistic_play.models.wm28 import load_any
from opportunistic_play.objects import ObjectModel
from opportunistic_play.phase38.imagine38 import endpoint_summary, imagine
from opportunistic_play.phase38.macro38 import load_seg, metrics, N_Y
from opportunistic_play.phase38.prims38 import FAMILIES

SPLIT = json.load(open(os.environ.get("OPLAY_SPLIT", "docs/cross_object_2_8b/SPLIT_V3.json"))); CAT = json.load(open("docs/cross_effector_wm_3_5/CATALOG_35.json"))


def u_from_x(x):
    """Inverse of prims38.u_vec (body-frame parameters)."""
    fam = FAMILIES[int(np.argmax(x[0:6]))]; return dict(family=fam, s=x[6:9].copy(), a=x[9:12].copy(), d=x[12:15].copy(), psi=float(np.arctan2(x[15], x[16])), delta=float(x[17] * 0.01), ms=float(x[18]), Phi=float(x[19]), L=float(x[20] * 0.1))


def measure_from_x(x, oid_name, tool):
    R0 = R.from_matrix(x[0:9].reshape(3, 3)); p0 = np.array([0.0, 0.0, x[9]]); T = x[110:126].reshape(4, 4)
    return dict(p=p0, q=R_to_wxyz(R0), v=x[10:13].copy(), w=x[13:16].copy(), tcp_p=x[16:19] + p0, tcp_q=R_to_wxyz(R.from_matrix(x[19:28].reshape(3, 3))), tcp_v=x[28:31].copy(), tcp_w=x[31:34].copy(), tool_p=x[34:37] + p0, tool_q=R_to_wxyz(R.from_matrix(x[37:46].reshape(3, 3))), qpos=x[46:59].copy(), T_GT=T, jaw_cmd=1.0, contacts=[], retained=True)


def fixture_from_x(x):
    if x[134] < 0.5:
        return [], None
    c = x[126:129] + np.array([0.0, 0.0, x[9]]); h = x[129:132]; yaw = float(np.arctan2(x[132], x[133])); b = dict(center=c.tolist(), half=h.tolist(), yaw=yaw); return [b], b


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--seg", required=True); ap.add_argument("--wm", required=True); ap.add_argument("--tag", required=True); ap.add_argument("--n", type=int, default=400); ap.add_argument("--out", required=True); ap.add_argument("--H", type=int, default=160); x = ap.parse_args()
    D = load_seg(x.seg); meta = json.loads(Path(x.seg).with_suffix(".json").read_text()); wm = load_any(x.wm); wm.freeze_rel = True
    val = np.where(D["split"] != "train")[0]; face = val[D["FL"][val, 0] > 0.5]; rest = val[D["FL"][val, 0] <= 0.5]; rest = np.array(sorted(rest, key=lambda i: hashlib.sha256(f"{i}:{x.tag}".encode()).hexdigest()))[: max(0, x.n - len(face))]; idx = np.concatenate([face, rest]).astype(int)
    objs = {}; geoms = {}; M = wm.n_members; MU = np.zeros((M, len(idx), N_Y), np.float32); EP = np.zeros((M, len(idx), 8), np.float32); ok = np.zeros(len(idx), bool); dur = []; t0 = time.time()
    for n, i in enumerate(idx):
        asset = meta["assets"][D["oid"][i]] if D["oid"][i] < len(meta["assets"]) else None; tool = meta["tools"][D["tid"][i]]
        if asset not in objs:
            objs[asset] = ObjectModel.from_spec(dict(kind="mesh", asset=asset, name=asset, stable=SPLIT["objects"][asset]["poses"])); wm.set_object(objs[asset])
        if tool not in geoms:
            ensure_registered(tool); geoms[tool] = tool_assets(EFFECTORS[tool]["asset"], CAT["tools"][tool]["collision"])
        wm.set_object(objs[asset]); wm.ensure_effector(tool); xr = D["X"][i]; m0 = measure_from_x(xr, asset, tool); g = PhysicalToolGeometry(tool, geoms[tool], m0["T_GT"], working=(0.0, 0.3)); bx, sg = fixture_from_x(xr); u = u_from_x(xr[135:157])
        ends, info = imagine(wm, m0, sg, u, g, objs[asset], bx, H=x.H)
        if ends is None:
            continue
        es = endpoint_summary(ends, m0, np.asarray(objs[asset].hull.center_mass, float))
        if not es:
            continue
        ok[n] = True
        for k, e in enumerate(es[:M]):
            MU[k, n, 6:9] = e["rotvec"]; MU[k, n, 0:3] = e["rotvec"]; MU[k, n, 9:12] = e["dp"]; MU[k, n, 3:6] = e["dp"]; MU[k, n, 24] = np.log1p(e["ticks"]); EP[k, n, ("released_settled", "handoff", "lost", "stalled", "aborted", "timeout", "safety", "no_contact").index(e["endpoint"])] = 1.0
        dur.append((es[0]["ticks"], float(np.expm1(D["Y"][i, 24]))))
        if n % 50 == 0:
            print(n, len(idx), f"{time.time() - t0:.0f}s", flush=True)
    sel = idx[ok]; P = dict(mu=MU[:, ok], ep=EP[:, ok]); res = dict(tag=x.tag, wm=x.wm, n_rows=int(len(sel)), n_face=int((D["FL"][sel, 0] > 0.5).sum()), failed=int((~ok).sum()), wall_s=time.time() - t0, rows=sel.tolist())
    res["val"] = metrics(P, D, sel, x.tag); fm = D["FL"][sel, 0] > 0.5
    res["val_face_only"] = metrics(dict(mu=P["mu"][:, fm], ep=P["ep"][:, fm]), D, sel[fm], x.tag) if fm.any() else None
    nm = dict(mu=np.zeros((1, len(sel), N_Y), np.float32)); nm["mu"][:, :, 24] = D["Y"][:, 24].mean(); res["no_motion_same_rows"] = metrics(nm, D, sel, "no_motion"); res["duration_imag_vs_true"] = dict(mean_imag=float(np.mean([a for a, b in dur])), mean_true=float(np.mean([b for a, b in dur])), mae=float(np.mean([abs(a - b) for a, b in dur])))
    Path(x.out).parent.mkdir(parents=True, exist_ok=True); tmp = Path(x.out + ".tmp"); tmp.write_text(json.dumps(res, indent=1, default=float)); tmp.replace(x.out); print(json.dumps({k: res[k] for k in ("n_rows", "n_face", "failed", "val", "no_motion_same_rows", "duration_imag_vs_true")}, indent=1, default=float))
    # per-row predictions (added 2026-11-13 for the matched-row L1 / L2 audit, RESULTS §4.9): rows, member means of every target, endpoint probabilities
    pf = Path(x.out).with_name(Path(x.out).stem + "_pred.npz"); Path(x.out).parent.mkdir(parents=True, exist_ok=True)
    with open(str(pf) + ".tmp", "wb") as fh:
        np.savez(fh, rows=sel, mu=P["mu"].astype(np.float32), ep=P["ep"].astype(np.float32))
    os.replace(str(pf) + ".tmp", pf)


if __name__ == "__main__":
    main()
