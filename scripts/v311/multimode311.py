"""Phase 3.11 step 2 prerequisite (user plan 2026-11-17 23:16): are primitive outcomes multimodal from (nearly) the same start? PRIVILEGED test.
Pairs: depth-1 executions of the SMOKE311B coverage searches (pool new2; executed from the settled start, parameters recorded), up to --per
per family group (tpivot, slide, poke, yawarc, eflip5, to_edge), no entry failures, chosen in sha256(cell|nid) order before any rerun.
Each pair is executed --reps times from a freshly built scene: repetition 0 at the nominal start, the others from starts perturbed by
N(0, 2 mm) in x / y and N(0, 1.5 deg) in yaw (fixed seeds, as second311.perturbed). Per execution: contact mode (0 settled without a
support change, 1 support change, 2 interrupted: no contact / aborted / timeout / safety / lost / stalled), destination face, settled
rotation magnitude (deg), displacement (cm), duration (ticks), endpoint, reason, phase events. Output results/phase_3_11/analysis/multimode311.json.
  PYTHONPATH=src OMP_NUM_THREADS=1 OPLAY_OBJ_COLLISION=decomp python scripts/v311/multimode311.py [--per 8 --reps 6]"""
import argparse, glob, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v311")
import coverage311b as CB
import coverage311 as C
import second311 as SF
from opportunistic_play.common import wxyz_to_R
from opportunistic_play.phase311 import prims311 as P, scene311 as S

INTR = ("lost", "stalled", "aborted", "timeout", "safety", "no_contact")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--per", type=int, default=8); ap.add_argument("--reps", type=int, default=6); ap.add_argument("--out", default="results/phase_3_11/analysis/multimode311.json"); a = ap.parse_args()
    S.install(); man = json.loads(Path(SF.MANS["SMOKE311B"]).read_text()); cells = {x["id"]: x for p_ in man["pairs"] for x in p_["cells"]}; groups = {}
    for f in sorted(glob.glob("results/phase_3_11/coverage/SMOKE311B/new2_s2/*.json")):
        r = json.loads(Path(f).read_text())
        if r.get("status") != "done":
            continue
        for w in r["rows"]:
            if w.get("depth") == 1 and w.get("endpoint") != "entry_fail" and "u" in w:
                g = {"tpivot": "tpivot", "slide": "slide", "poke": "poke", "yawarc": "yawarc", "eflip5": "eflip5"}.get(w["family"], w["family"])
                g = "to_edge" if w.get("tag") == "to_edge" else g
                groups.setdefault(g, []).append((hashlib.sha256(f"{r['id']}|{w['nid']}".encode()).hexdigest(), r["id"], w))
    pairs = [x for g in sorted(groups) for x in sorted(groups[g])[:a.per]]
    out = Path(a.out); res = json.loads(out.read_text()) if out.exists() else dict(pairs=[]); done = {p_["key"] for p_ in res["pairs"]}; t0 = time.time()
    for h, cid, w in pairs:
        key = f"{cid}|{w['nid']}"
        if key in done:
            continue
        sc = C.cell_scene(cells[cid], man); uu = dict(w["u"], family=w["family"], tag=w.get("tag")); ex = []
        for k in range(a.reps):
            sck = sc if k == 0 else SF.perturbed(sc, k)
            env, u, g, obj, bx = SF.build(sck); m0 = u.measure(); R0 = R.from_quat(np.roll(np.asarray(m0["q"], float), -1)); f0 = int(obj.pose_bin(wxyz_to_R(m0["q"]))[0])
            rr, _, st = P.run_prim(env, u, g, obj, bx, uu, saved=None, log=False); m1 = u.measure(); s1 = SF.face_state(obj, m1); env.close()
            R1 = R.from_quat(np.roll(np.asarray(m1["q"], float), -1)); rot = float(np.degrees((R1 * R0.inv()).magnitude())); disp = float(100 * np.linalg.norm(np.asarray(m1["p"])[:2] - np.asarray(m0["p"])[:2]))
            mode = 1 if (s1["face"] != f0 and s1["tilt"] == 0) else (2 if rr["endpoint"] in INTR or rr["endpoint"] == "entry_fail" else 0)
            ex.append(dict(k=k, mode=mode, face0=f0, face=s1["face"], tilt=s1["tilt"], lost=s1["lost"], rot_deg=round(rot, 1), disp_cm=round(disp, 2), ticks=int(rr["charged"]), endpoint=rr["endpoint"], reason=rr["reason"], theta_max=round(float(rr.get("theta_max_deg") or 0.0), 1)))
        modes_ = [e["mode"] for e in ex]; faces = [e["face"] for e in ex]; rots = [e["rot_deg"] for e in ex]; tk = [e["ticks"] for e in ex]
        res["pairs"].append(dict(key=key, cell=cid, family=w["family"], tag=w.get("tag"), search_endpoint=w.get("endpoint"), n_modes=len(set(modes_)), n_faces=len(set(faces)), rot_spread=round(max(rots) - min(rots), 1), ticks_spread=int(max(tk) - min(tk)), ex=ex))
        P_ = res["pairs"]; res["summary"] = dict(n_pairs=len(P_), multimodal=sum(p_["n_modes"] > 1 for p_ in P_), multi_face=sum(p_["n_faces"] > 1 for p_ in P_), median_rot_spread=float(np.median([p_["rot_spread"] for p_ in P_])),
                                               by_family={f_: dict(n=sum(p_["family"] == f_ for p_ in P_), multimodal=sum(p_["n_modes"] > 1 for p_ in P_ if p_["family"] == f_)) for f_ in sorted({p_["family"] for p_ in P_})}, wall_s=round(time.time() - t0, 1))
        out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(res, indent=1)); os.replace(tmp, out)
        print(f"[multimode] {key} {w['family']} modes={modes_} faces={faces} rot={rots}", flush=True)
    print(json.dumps(res.get("summary")), flush=True)


if __name__ == "__main__":
    main()
