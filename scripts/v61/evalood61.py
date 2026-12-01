"""Phase 6.1 offline prediction error of the four models on OOD transitions vs in-domain held-out transitions (user request 2026-11-29 17:45).
Rows (pc55b.build on the record directories, so every model gets exactly the planning-time inputs of the recorded candidate):
  in_domain_v3        collection v3 roots of the training cells in train61's validation split (sha256(cell|task|root) % 32 == 7; never trained on)
  in_domain_v1v2      the same split, collection v1 / v2 roots (larger reference sample)
  unseen_combination / ood_tool / ood_object / heldout_physics   results/phase_6_1/oodeval (scripts/v61/oodset61.py; same v3 teacher)
Predictions as at planning time: outcome DiT 8 samples (representative = D7.plan_dict), outcome MLP 3 members (pc55b face-head decode),
per-step MLP 3 members / per-step DiT 2 samples rolled out from l158.plan_state on the nominal command (end rule cum, clamp), as pred61.L61Pred.
Metrics: evalwm61.metrics (settled rotation error deg, planar COM error cm, face-change AUROC / accuracy, loss AUROC) + the no-motion baseline.
  OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v61/evalood61.py --models W4_L1200_o_dit,W4_L1200_o_mlp,W4_L1200_l1mlp,W4_L1200_l1dit
  -> results/phase_6_1/evalood/{rows.pt, <model>.json, summary.md}"""
import argparse, glob, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

for p in ("src", "scripts/v55", "scripts/v55b", "scripts/v57", "scripts/v58", "scripts/v61"):
    sys.path.insert(0, p)
import dit57 as D7
import evalwm61 as EW
import l158 as L
import pc55b as PC
import pred58 as P58
import train61 as T61

OUT = Path(os.environ.get("EVALOOD_OUT", "results/phase_6_1/evalood")); REC = Path("results/phase_6_1/data/rec"); OOD = Path("results/phase_6_1/oodeval/rec")
CF = json.loads(Path("docs/cross_effector_wm_6_1/CELLS_61.json").read_text()); CELL = dict(CF["cells"])
for suite, L_ in CF["test"].items():
    for e in L_:
        CELL.setdefault(e["cell"], dict(system=e["system"], grasp=e["grasp"]))


def rows_of(cell_dir, cell, keep_root):
    """(X, Y, meta, A, nominal) of the recorded candidates of one cell directory, roots filtered by keep_root(task, root, root_json)."""
    fx = {}; ok = set()
    for f in glob.glob(str(cell_dir / "*" / "T61" / "root_*.json")):
        if f.endswith("_goal.json"):
            continue
        R = json.loads(Path(f).read_text()); t = Path(f).parent.parent.name; v = ((R.get("phase61") or {}).get("variant") or {})
        fx[(t, int(R["root"]))] = v.get("fixture", {}).get("kind", "none"); suite = keep_root(t, int(R["root"]), R)
        if suite:
            ok.add((t, int(R["root"]), suite))
    if not ok:
        return None
    G, X, Y = PC.build([str(cell_dir)], "any"); su = {(t, r): s for t, r, s in ok}; out = ([], [], [], [], [], [])
    for i, y in enumerate(Y):
        k = (y["task"], int(y["root"]))
        if k not in su:
            continue
        g = G.groups[y["g"]]; j = int(y["j"]); f = fx.get(k, "none")
        out[0].append(X[i]); out[1].append(y); out[2].append((CELL[cell]["system"], CELL[cell]["grasp"], f if f != "none" else "rail10", cell)); out[3].append(np.asarray(g["A"][j], np.float32)); out[4].append(bool(g["nominal"][j])); out[5].append(su[k])
    return out


def build_rows():
    f = OUT / "rows.pt"
    if f.exists():
        return torch.load(f, weights_only=False)
    acc = ([], [], [], [], [], [])
    ver = lambda R: ((R.get("phase61") or {}).get("variant") or {}).get("collection_version", "v1")
    val = lambda c: (lambda t, r, R: (("in_domain_v3" if ver(R) == "v3" else "in_domain_v1v2") if int(hashlib.sha256(f"{c}|{t}|{r}".encode()).hexdigest(), 16) % 32 == 7 else None))
    for d in sorted(REC.iterdir()):
        o = rows_of(d, d.name, val(d.name))
        if o:
            [a.extend(b) for a, b in zip(acc, o)]
    for d in sorted(OOD.iterdir()):
        o = rows_of(d, d.name, lambda t, r, R: ((R.get("phase61") or {}).get("splits") or {}).get("suite", "ood"))
        if o:
            [a.extend(b) for a, b in zip(acc, o)]
    R = dict(X=np.stack(acc[0]).astype(np.float32), Y=acc[1], meta=acc[2], A=np.stack(acc[3]), nominal=np.array(acc[4]), suite=np.array(acc[5]))
    OUT.mkdir(parents=True, exist_ok=True); t = Path(str(f) + ".tmp"); torch.save(R, t); os.replace(t, f); return R


def ids_of(meta, ids, dev):
    return [torch.as_tensor([ids[k][m[i]] for m in meta], device=dev) for k, i in (("obj", 0), ("grasp", 1), ("fix", 2))]


def predict(tag, R, dev, chunk=1024):
    B = torch.load(Path(os.environ.get("EVALOOD_MODELS", "results/phase_6_1/models")) / tag / "model.pt", weights_only=False, map_location="cpu"); fam = B["family"]; T, ids = T61.tables(dev)
    X, Y, meta = R["X"], R["Y"], R["meta"]; N = len(Y); com_r = np.zeros((N, 3)); R_r = np.zeros((N, 3, 3)); fs = np.zeros(N); pl = np.zeros(N)
    if fam in ("mlp", "dit"):
        import l161 as L61
        model, B = L61.load(Path(os.environ.get("EVALOOD_MODELS", "results/phase_6_1/models")) / tag, dev); m0 = np.asarray(B["m0_prior"])
    else:
        model, B = T61.load(str(Path(os.environ.get("EVALOOD_MODELS", "results/phase_6_1/models")) / tag), dev)
    for a in range(0, N, chunk):
        b = slice(a, min(N, a + chunk)); n = b.stop - b.start; oid, gid, fid = ids_of(meta[b], ids, dev)
        Yb = [dict(RF=np.asarray(y["RF"], float), R0=np.asarray(y["R0"], float), com0=np.asarray(y["com0"], float)) for y in Y[b]]; f0 = [PC.face_of(y["R0"]) for y in Yb]
        with torch.no_grad():
            if fam in ("mlp", "dit"):                                                               # per-step rollout from the planning-time start state
                C = torch.as_tensor(np.concatenate([X[b][:, s:e] for s, e in P58.SEG_C], 1), dtype=torch.float32, device=dev); s0, mm0 = L.plan_state(C, m0)
                c = torch.cat([C, model.geo(oid, gid, fid, T)], 1)
                o = L.rollout(model.core, s0, mm0, torch.as_tensor(R["A"][b], device=dev), torch.as_tensor(R["nominal"][b], device=dev), c, samples=2, steps=2, seed=0, end_rule="cum", clamp=True)
                com, Rm = P58.world_pose(o["S_end"].cpu(), np.stack([y["RF"] for y in Yb]), np.stack([y["com0"] for y in Yb])); Rm = D7.proj_so3(Rm); plb = o["p_lost"].mean(0).cpu().numpy()
            else:
                xn = torch.as_tensor(np.clip((X[b] - B["mu"]) / B["sd"], -8, 8), dtype=torch.float32, device=dev)
                if fam.startswith("o_mlp"):
                    P = PC.decode(torch.stack([model.member(k, xn, oid, gid, fid, T) for k in range(len(model.nets))]).cpu(), Yb, "face")
                    com_r[b] = P["com"]; R_r[b] = P["R"]; pl[b] = P["p_lost"]; fs[b] = [1.0 - P["face_prob"][i][PC.FACES.index(f0[i])] for i in range(n)]; continue
                xf = torch.cat([xn, model.geo(oid, gid, fid, T)], -1); plb = D7.p_lost(model.dit, xf).cpu().numpy()
                if fam.startswith("o_fm"):                                                          # GiC-style flow matching (scripts/v62/fm62.py): Euler sampler, never DDIM
                    sys.path.insert(0, "scripts/v62"); import fm62 as FM; ys = FM.fm_sample(model.dit, xf, 8, 10, 0)
                else:
                    ys = D7.sample(model.dit, xf, 8, 10, 0)
                com, Rm = D7.decode_samples(ys.cpu() if torch.is_tensor(ys) else ys, Yb, B["y_mu"], B["y_sd"])
        P = D7.plan_dict(com, Rm, plb); com_r[b] = np.asarray(P["com"]); R_r[b] = np.asarray(P["R"]); pl[b] = plb
        fs[b] = np.mean([[PC.face_of(Rm[k, i]) != f0[i] for i in range(n)] for k in range(Rm.shape[0])], 0)
    return dict(com_r=com_r, R_r=R_r, face_score=fs, p_lost=pl, best_rot=None, best_com=None)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--models", default="W4_L1200_o_dit,W4_L1200_o_mlp,W4_L1200_l1mlp,W4_L1200_l1dit"); a = ap.parse_args()
    dev = os.environ.get("OPLAY_DEVICE", "cuda" if torch.cuda.is_available() else "cpu"); t0 = time.time(); R = build_rows(); suites = list(dict.fromkeys(R["suite"]))
    print("rows", len(R["Y"]), {s: int((R["suite"] == s).sum()) for s in suites}, flush=True); res = {}
    sub = lambda P, m: None if P is None else {k: (v[m] if isinstance(v, np.ndarray) else v) for k, v in P.items()}
    for tag in ["no motion"] + a.models.split(","):
        f = OUT / f"{tag.replace(' ', '_')}.json"
        if not f.exists():
            P = None if tag == "no motion" else predict(tag, R, dev)
            M = {s: EW.metrics([y for y, q in zip(R["Y"], R["suite"]) if q == s], sub(P, R["suite"] == s)) for s in suites}
            t = Path(str(f) + ".tmp"); t.write_text(json.dumps(dict(model=tag, **M), indent=1)); os.replace(t, f); print(tag, "done", round(time.time() - t0), "s", flush=True)
        res[tag] = json.loads(f.read_text())
    lines = []
    for s in suites:
        M0 = res["no motion"][s]; lines += [f"\n### {s}: {M0['n']} transitions ({M0['n_face']} face changes, {M0['n_lost']} object losses)\n",
                                            "| Model | Rot. err. median (deg) | Rot. median, face-change rows | COM err. median (cm) | Face AUROC | Face acc. | Loss AUROC |", "|---|---|---|---|---|---|---|"]
        for tag, M in res.items():
            m = M[s]; g = lambda *k: (lambda v: "-" if v is None else v)(__import__("functools").reduce(lambda x, y: x.get(y) if isinstance(x, dict) else None, k, m))
            lines.append(f"| {tag} | {g('rot_deg', 'all', 'median')} | {g('rot_deg', 'face', 'median')} | {g('com_cm', 'all', 'median')} | {g('face', 'auroc')} | {g('face', 'rep_acc')} | {g('lost', 'auroc')} |")
    t = OUT / "summary.md.tmp"; t.write_text(f"Offline prediction error, {time.strftime('%Y-%m-%d %H:%M')}, scripts/v61/evalood61.py\n" + "\n".join(lines) + "\n"); os.replace(t, OUT / "summary.md")
    print((OUT / "summary.md").read_text()); print("EVALOOD_DONE", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
