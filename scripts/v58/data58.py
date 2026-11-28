"""Phase 5.8 per-tick dataset builder (EXECUTION_58 Gate A / B; DECISIONS_58 I1, I2, I6, I7).

Joins every per-tick branch episode (scripts/v54/branch54.py store: rec_<k>.json + sc_<k>.npz) to its outcome-model sample of the same
candidate (pc55b.build: X = the 705-d C_all input features, Y = terminal labels) by (record tag, task, root, decision, candidate j), where j is the
candidate's index in the decision's valid list in both stores. Perturbation branches (no outcome-model sample) are skipped, so O and L1 models see
the identical candidate set.

Per-tick state (interaction frame F of the outcome model: origin = object COM at the decision, z up, x towards the pre-contact TCP; RF, com0, R0
from Y), from the first tick of the primitive's contact window (t_acq of the record = first tick after NAV; DECISIONS_58 I7) to the last logged tick:
  S (30): object COM offset p = RF^T (c_t - com0) / 0.1 | rot6d(RF^T R_t) | RF^T v_t / 0.1 | RF^T w_t | TCP offset RF^T (tcp_t - c_t) / 0.1 |
          rot6d(RF^T R_tcp) | RF^T tcp_v / 0.1 | RF^T tcp_w
  MODE (3): per-tick contact-mode label of the pairs (robot/tool, table, rail) from contacts.extract.label_modes (8 classes)
  ACT (7): realised executed command (pd_ee_delta_pose, after the reflex; NaN at the last tick) -- offline diagnostic only (I6)
  LOST: physical loss of the COM at that tick (mpc57s.phys_lost rule: |dz| > 0.12 m, beyond the table edge, or > 0.6 m from the origin)
Episode table: pool index, root, task, decision, j, family, split (root % 8 == 7 -> val), nominal flag, A_nom (40, 7) dry-run nominal command
(the L1 action input, I6), static context C (365 = the C_all ctx | hist | appr | desc | prim segments of X, i.e. X without the 20 act tokens),
RF / com0 / R0, edge_y, start / length into the tick arrays, terminal labels (face, lost, mode, family).
Checks written into the output: number of unmatched branch episodes, max |end state - recorded terminal| (COM cm, rotation deg), nominal-vs-realised
command alignment (mean cosine for tick shifts -3..+3).

  python scripts/v58/data58.py ga   -> results/phase_5_8/data/ga58.pt   (Gate A: block + Phillips, Phase 5.5 branch stores, C_all pool)
  python scripts/v58/data58.py gb   -> results/phase_5_8/data/gb58_<combo>.pt (Gate B; after collect58)"""
import glob, json, os, sys, time
from collections import Counter
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as Rot

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b"); sys.path.insert(0, "scripts/v57")
from opportunistic_play.models import so3

OUT = Path("results/phase_5_8/data"); LOSS = dict(dz_m=0.12, xy_max_m=0.6)
SEG_C = [(0, 304), (304, 313), (653, 705)]                     # X segments kept as L1 static context: ctx + hist (0:304), appr (304:313), desc + prim (653:705)
PHASES = ("NAV", "ACQ", "PIVOT", "SEAT", "PUSH", "RELEASE", "SETTLE", "DONE", "ALIGN", "LIFT_NAV", "LIFT_ACQ", "LIFT", "OTHER")
is_val = lambda r: int(r) % 8 == 7


def rot6(M):
    return so3.rot6d(torch.as_tensor(np.asarray(M), dtype=torch.float32)).numpy()


def phys_lost(c, com0, edge_y):
    return (np.abs(c[:, 2] - com0[2]) > LOSS["dz_m"]) | (c[:, 1] < edge_y) | (np.linalg.norm(c[:, :2], axis=1) > LOSS["xy_max_m"])


def per_tick(tr, t0, com_b, RF, com0, edge_y):
    q = tr["cube_q"][t0:].astype(np.float64); Rt = Rot.from_quat(q[:, [1, 2, 3, 0]]).as_matrix(); c = tr["cube_p"][t0:].astype(np.float64) + Rt @ com_b
    qt = tr["tcp_q"][t0:].astype(np.float64); Rtc = Rot.from_quat(qt[:, [1, 2, 3, 0]]).as_matrix(); RFt = RF.T
    S = np.concatenate([(c - com0) @ RF / 0.1, rot6(RFt[None] @ Rt), tr["cube_v"][t0:] @ RF / 0.1, tr["cube_w"][t0:] @ RF,
                        (tr["tcp_p"][t0:] - c) @ RF / 0.1, rot6(RFt[None] @ Rtc), tr["tcp_v"][t0:] @ RF / 0.1, tr["tcp_w"][t0:] @ RF], 1).astype(np.float32)
    act = np.full((len(c), 7), np.nan, np.float32); a = tr["action"][t0:]; act[:len(a)] = a[:len(c)]
    ph = np.array([PHASES.index(p) if p in PHASES else len(PHASES) - 1 for p in tr["phase"][t0:]], np.int8)
    return S, tr["modes"][t0:].astype(np.int8), act, ph, phys_lost(c, com0, edge_y), c, Rt


def build(G, X, Y, branch_dirs, out_path, rec_tag_of=None, limit=None):
    t_start = time.time(); key = {}
    for i, y in enumerate(Y):
        g = G.groups[y["g"]]; key[(g["tag"], g["task"], int(y["root"]), int(y["d"]), int(y["j"]))] = i
    t_acq = {}; com_b = {}; nominal = {}; A_nom = {}
    for gi, g in enumerate(G.groups):                                                                  # t_acq and com_b from the decision records
        f = Path(g["file"]); z = np.load(f.parent / json.loads(f.read_text())["record"]); pre = f"d{g['d']}/"
        t_acq[gi] = z[pre + "t_acq"].astype(int) if pre + "t_acq" in z.files else None
        if str(f.parent) not in com_b:
            com_b[str(f.parent)] = np.asarray(json.loads((f.parent / "manifest.json").read_text())["com_b"], float)
    E = dict(pool=[], root=[], task=[], d=[], j=[], family=[], split=[], nominal=[], A_nom=[], C=[], RF=[], com0=[], R0=[], edge_y=[], start=[], length=[], face=[], lost=[], mode=[], dcom=[], rel6=[], t0=[])
    TT = dict(S=[], MODE=[], ACT=[], PH=[], LOST=[]); n_tick = 0; miss = Counter(); chk = dict(com_cm=[], rot_deg=[]); align = {s: [] for s in range(-3, 4)}
    for bd in branch_dirs:
        if not (Path(bd) / "index.json").exists():                                                 # run directory created but no branch flushed (interrupted worker)
            miss["empty_branch_dir"] += 1; continue
        ix = json.loads((Path(bd) / "index.json").read_text()); man = ix["manifest"]; tag = rec_tag_of(man) if rec_tag_of else man["tag"]; task = man["task"]
        edge = {int(s["root"]): float(s["edge_y"]) for s in ix["scenes"]}
        for rf in sorted(Path(bd).glob("rec_*.json")):
            recs = json.loads(rf.read_text()); z = None
            for e in recs:
                if e["branch"].get("perturb_of"):
                    miss["perturb"] += 1; continue
                r = int(str(e["root"]).lstrip("r")); d = int(e["decision"]); j = int(e["transition_id"].split("b")[-1]); i = key.get((tag, task, r, d, j))
                if i is None:
                    miss["no_pool_sample"] += 1; continue
                if z is None:
                    z = np.load(rf.with_name(rf.name.replace("rec_", "sc_").replace(".json", ".npz")))
                tr = {n: z[f"{e['traj']}/{n}"] for n in ("cube_p", "cube_q", "cube_v", "cube_w", "tcp_p", "tcp_q", "tcp_v", "tcp_w", "modes", "action", "phase")}
                y = Y[i]; g = G.groups[y["g"]]; ta = t_acq[y["g"]]; t0 = int(ta[j]) if ta is not None else int(np.argmax(np.asarray(tr["phase"]) != "NAV"))
                if t0 >= len(tr["cube_p"]) - 1:
                    miss["empty_window"] += 1; continue
                cb = com_b[str(Path(g["file"]).parent)]; RF = np.asarray(y["RF"], float); com0 = np.asarray(y["com0"], float)
                S, M, A, P, L, c, Rt = per_tick(tr, t0, cb, RF, com0, edge.get(r, -0.22))
                chk["com_cm"].append(float(np.linalg.norm(c[-1] - np.asarray(y["ce"])) * 100)); chk["rot_deg"].append(float(np.degrees(np.arccos(np.clip((np.trace(Rt[-1] @ np.asarray(y["Re"]).T) - 1) / 2, -1, 1)))))
                if g["nominal"][j] and len(A) > 8:
                    an = g["A"][j][:, :6]; ar = np.nan_to_num(A[:, :6])
                    for s in align:
                        ks = [k for k in range(len(an)) if 0 <= k + s < len(ar)]; a1 = an[ks]; a2 = ar[[k + s for k in ks]]
                        nz = (np.linalg.norm(a1, axis=1) > 1e-3) & (np.linalg.norm(a2, axis=1) > 1e-3)
                        if nz.sum() >= 3:
                            align[s].append(float(np.mean(np.sum(a1[nz] * a2[nz], 1) / (np.linalg.norm(a1[nz], axis=1) * np.linalg.norm(a2[nz], axis=1)))))
                for k_, v in zip(("S", "MODE", "ACT", "PH", "LOST"), (S, M, A, P, L)):
                    TT[k_].append(v)
                E["pool"].append(i); E["root"].append(r); E["task"].append(task); E["d"].append(d); E["j"].append(j); E["family"].append(y["family"]); E["split"].append("val" if is_val(r) else "train")
                E["nominal"].append(bool(g["nominal"][j])); E["A_nom"].append(np.asarray(g["A"][j], np.float32)); E["C"].append(np.concatenate([X[i][a:b] for a, b in SEG_C]).astype(np.float32))
                E["RF"].append(RF.astype(np.float32)); E["com0"].append(com0.astype(np.float32)); E["R0"].append(np.asarray(y["R0"], np.float32)); E["edge_y"].append(edge.get(r, -0.22))
                E["start"].append(n_tick); E["length"].append(len(S)); n_tick += len(S); E["face"].append(int(y["face"])); E["lost"].append(float(y["lost"])); E["mode"].append(int(y["mode"]))
                E["dcom"].append(np.asarray(y["dcom"], np.float32)); E["rel6"].append(np.asarray(y["rel6"], np.float32)); E["t0"].append(t0)
                if limit and len(E["pool"]) >= limit:
                    break
            if limit and len(E["pool"]) >= limit:
                break
    D = {k: (np.stack(v) if k in ("A_nom", "C", "RF", "com0", "R0", "dcom", "rel6") else np.asarray(v)) for k, v in E.items()}
    D.update({k: np.concatenate(v) for k, v in TT.items()})
    cc, rr = np.asarray(chk["com_cm"]), np.asarray(chk["rot_deg"])
    D["checks"] = dict(n_episodes=len(E["pool"]), n_ticks=int(n_tick), missing=dict(miss), end_vs_label=dict(com_cm_max=float(cc.max()), com_cm_p99=float(np.percentile(cc, 99)), rot_deg_max=float(rr.max()), rot_deg_p99=float(np.percentile(rr, 99))),
                       nominal_alignment_cos={s: (float(np.mean(v)) if v else None) for s, v in align.items()}, split=dict(Counter(E["split"])), family=dict(Counter(E["family"])),
                       length=dict(p10=float(np.percentile(D["length"], 10)), p50=float(np.percentile(D["length"], 50)), p90=float(np.percentile(D["length"], 90)), p99=float(np.percentile(D["length"], 99)), max=int(D["length"].max())),
                       wall_s=round(time.time() - t_start, 1))
    tmp = Path(str(out_path) + ".tmp"); torch.save(D, tmp); os.replace(tmp, out_path); print(json.dumps(D["checks"], indent=1)); return D


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True); mode = sys.argv[1]
    if mode == "ga":
        assert not (OUT / "ga58.pt").exists(), "ga58.pt exists (immutable)"
        P = torch.load("results/phase_5_5b/data/grid_pool.pt", weights_only=False)
        dirs = sorted(glob.glob("results/phase_5_5/data/branches/T0_*_b1") + glob.glob("results/phase_5_5/data/branches/T1rec_*") + glob.glob("results/phase_5_5/data/branches/Bagg1_*"))
        build(P["G"], P["X"], P["Y"], dirs, OUT / "ga58.pt", limit=int(os.environ.get("GA_LIMIT", "0")) or None)
    elif mode == "gb":
        import traingeo57 as TG
        for combo in sys.argv[2].split(","):
            f = OUT / f"gb58_{combo}.pt"
            if f.exists():
                continue
            import pc55b as PC
            G, X, Y = PC.build([f"results/phase_5_8/data/gb/{combo}"], "any"); dirs = sorted(glob.glob(f"results/phase_5_8/data/gb_br/{combo}/*/c*"))
            build(G, X, Y, dirs, f, rec_tag_of=lambda man: "T58")
