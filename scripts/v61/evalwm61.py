"""Phase 6.1 offline evaluation of the skill-level world model (outcome DiT + PointNet) per milestone model, on COMMON unseen transitions.
Rows: every shard row whose (cell, task, root) is in the validation split of train61.py (sha256(cell|task|root) % 32 == 7). The split does not
depend on the milestone, so no milestone model has trained on any of these rows (all models are compared on the same rows).
Per model (8 DDIM samples x 10 steps, seed 0, as in planning):
  face change   label = support face after the transition != before (pc55b.face_of on the recorded settled pose);
                score = fraction of the 8 samples that land on another face; AUROC, Brier score, and accuracy of the representative pose.
  pose          representative pose = the sample the planner uses (D7.plan_dict: closest to the sample mean); settled rotation error (deg,
                geodesic) and planar COM error (cm) vs the recorded settled pose; also best of 8 (min over samples, coverage of the outcome).
                Non-lost rows only; split by face-change / no face-change rows.
  object loss   p_lost head: AUROC and Brier on all rows.
Baseline "no motion": settled pose = pose before the skill (face score 0, rotation / COM error of standing still).
  OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v61/evalwm61.py --models D61_L100,D61_L200,D61_L300,D61_L500
  -> results/phase_6_1/evalwm/<model>.json (one per model, written atomically; finished models are skipped) and evalwm/summary.md"""
import argparse, glob, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "scripts/v61"); sys.path.insert(0, "scripts/v57"); sys.path.insert(0, "scripts/v55b")
import train61 as T61
import dit57 as D7
import pc55b as PC

OUT = Path("results/phase_6_1/evalwm"); SH = Path("results/phase_6_1/shards")


def geod(Ra, Rb):
    return np.degrees(np.arccos(np.clip((np.einsum("...ij,...ij->...", Ra, Rb) - 1) / 2, -1, 1)))


def auroc(score, label):
    score = np.asarray(score, float); label = np.asarray(label, bool); n1 = label.sum(); n0 = (~label).sum()
    if n1 == 0 or n0 == 0:
        return float("nan")
    order = np.argsort(score, kind="mergesort"); ranks = np.empty(len(score)); s = score[order]; i = 0
    while i < len(s):                                                                                   # average ranks for ties
        j = i
        while j + 1 < len(s) and s[j + 1] == s[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2 + 1; i = j + 1
    return float((ranks[label].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def val_rows(max_rows=None):
    """(X, Y, meta) of all validation rows of the current shards, in a fixed order; frozen to evalwm/rows.json (shard file + row index + sha
    of the shard file) on first use so later calls evaluate the same rows even after the shards are rebuilt."""
    fr = OUT / "rows.json"
    if fr.exists():
        R = json.loads(fr.read_text())
    else:
        R = []
        for f in sorted(SH.glob("*.pt")):
            S = torch.load(f, weights_only=False); c = S["cell"]
            for i, y in enumerate(S["Y"]):
                if int(hashlib.sha256(f"{c}|{y['task']}|{y['root']}".encode()).hexdigest(), 16) % 32 == 7:
                    R.append((c, y["task"], int(y["root"]), int(y["d"]), int(y["j"])))
        if max_rows and len(R) > max_rows:
            R = sorted(R, key=lambda k: hashlib.sha256(repr(k).encode()).hexdigest())[:max_rows]
        OUT.mkdir(parents=True, exist_ok=True); t = fr.with_suffix(".tmp"); t.write_text(json.dumps(R)); os.replace(t, fr)
    want = {}
    for k in R:
        want.setdefault(k[0], set()).add(tuple(k[1:]))
    X, Y, meta = [], [], []
    for c in sorted(want):
        S = torch.load(SH / f"{c}.pt", weights_only=False)
        for i, y in enumerate(S["Y"]):
            if (y["task"], int(y["root"]), int(y["d"]), int(y["j"])) in want[c]:
                X.append(S["X"][i]); Y.append(y); meta.append((S["system"], S["grasp"], S["fix"][i] if S["fix"][i] != "none" else "rail10", c))
    return np.stack(X).astype(np.float32), Y, meta


def evaluate(tag, X, Y, meta, dev, K=8, steps=10, chunk=2048):
    model, B = T61.load(f"results/phase_6_1/models/{tag}", dev); T, ids = T61.tables(dev)
    for k in ("obj", "grasp", "fix"):
        assert list(B["ids"][k]) == list(ids[k]), f"{tag}: geometry table ids differ for {k}"
    N = len(Y); com_r = np.zeros((N, 3)); R_r = np.zeros((N, 3, 3)); best_rot = np.zeros(N); best_com = np.zeros(N); face_score = np.zeros(N); pl = np.zeros(N)
    f0 = [PC.face_of(np.asarray(y["R0"])) for y in Y]
    for a in range(0, N, chunk):
        b = slice(a, min(N, a + chunk)); n = b.stop - b.start
        xn = torch.as_tensor(np.clip((X[b] - B["mu"]) / B["sd"], -8, 8), dtype=torch.float32, device=dev)
        oid = torch.as_tensor([ids["obj"][m[0]] for m in meta[b]], device=dev); gid = torch.as_tensor([ids["grasp"][m[1]] for m in meta[b]], device=dev); fid = torch.as_tensor([ids["fix"][m[2]] for m in meta[b]], device=dev)
        with torch.no_grad():
            xf = torch.cat([xn, model.geo(oid, gid, fid, T)], -1); pl[b] = D7.p_lost(model.dit, xf).cpu().numpy(); ys = D7.sample(model.dit, xf, K, steps, 0)
        Yb = [dict(RF=np.asarray(y["RF"], float), R0=np.asarray(y["R0"], float), com0=np.asarray(y["com0"], float)) for y in Y[b]]
        com, Rm = D7.decode_samples(ys, Yb, B["y_mu"], B["y_sd"]); P = D7.plan_dict(com, Rm, pl[b])
        com_r[b] = np.asarray(P["com"]); R_r[b] = np.asarray(P["R"])
        Re = np.stack([np.asarray(y["Re"], float) for y in Y[b]]); ce = np.stack([np.asarray(y["ce"], float) for y in Y[b]])
        best_rot[b] = geod(Rm, Re[None]).min(0); best_com[b] = (100 * np.linalg.norm(com[..., :2] - ce[None, :, :2], axis=-1)).min(0)
        face_score[b] = np.mean([[PC.face_of(Rm[k, i]) != f0[b.start + i] for i in range(n)] for k in range(K)], 0)
    return dict(com_r=com_r, R_r=R_r, best_rot=best_rot, best_com=best_com, face_score=face_score, p_lost=pl, info=B["info"])


def metrics(Y, pred=None):
    Re = np.stack([np.asarray(y["Re"], float) for y in Y]); ce = np.stack([np.asarray(y["ce"], float) for y in Y]); R0 = np.stack([np.asarray(y["R0"], float) for y in Y]); c0 = np.stack([np.asarray(y["com0"], float) for y in Y])
    lost = np.array([float(y["lost"]) > 0.5 for y in Y]); fc = np.array([PC.face_of(Re[i]) != PC.face_of(R0[i]) for i in range(len(Y))]); ok = ~lost
    if pred is None:                                                                                    # no-motion baseline
        Rr, cr, fs, pl, br, bc = R0, c0, np.zeros(len(Y)), np.zeros(len(Y)), None, None
    else:
        Rr, cr, fs, pl, br, bc = pred["R_r"], pred["com_r"], pred["face_score"], pred["p_lost"], pred["best_rot"], pred["best_com"]
    er = geod(Rr, Re); ec = 100 * np.linalg.norm(cr[:, :2] - ce[:, :2], axis=-1); fr = np.array([PC.face_of(Rr[i]) != PC.face_of(R0[i]) for i in range(len(Y))])
    q = lambda v, m: dict(median=round(float(np.median(v[m])), 2), mean=round(float(np.mean(v[m])), 2), n=int(m.sum())) if m.sum() else None
    out = dict(n=len(Y), n_lost=int(lost.sum()), n_face=int((fc & ok).sum()),
               face=dict(auroc=round(auroc(fs[ok], fc[ok]), 4) if pred is not None else 0.5, brier=round(float(np.mean((fs[ok] - fc[ok]) ** 2)), 4),
                         rep_acc=round(float(np.mean(fr[ok] == fc[ok])), 4), rep_recall=round(float(np.mean(fr[ok & fc])), 4) if (ok & fc).sum() else None,
                         rep_precision=round(float(np.mean(fc[ok & fr])), 4) if (ok & fr).sum() else None),
               rot_deg=dict(all=q(er, ok), face=q(er, ok & fc), no_face=q(er, ok & ~fc)), com_cm=dict(all=q(ec, ok), face=q(ec, ok & fc), no_face=q(ec, ok & ~fc)),
               lost=dict(auroc=round(auroc(pl, lost), 4) if pred is not None else 0.5, brier=round(float(np.mean((pl - lost) ** 2)), 4)))
    if br is not None:
        out["best_of_8"] = dict(rot_deg=q(br, ok), com_cm=q(bc, ok), rot_deg_face=q(br, ok & fc))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--models", default="D61_L100,D61_L200,D61_L300,D61_L500"); ap.add_argument("--max-rows", type=int, default=None); a = ap.parse_args()
    dev = os.environ.get("OPLAY_DEVICE", "cuda" if torch.cuda.is_available() else "cpu"); t0 = time.time(); X, Y, meta = val_rows(a.max_rows); print("rows", len(Y), "cells", len({m[3] for m in meta}), flush=True)
    OUT.mkdir(parents=True, exist_ok=True); res = {}
    fb = OUT / "no_motion.json"
    if not fb.exists():
        t = fb.with_suffix(".tmp"); t.write_text(json.dumps(dict(model="no motion", **metrics(Y)), indent=1)); os.replace(t, fb)
    res["no motion"] = json.loads(fb.read_text())
    for tag in a.models.split(","):
        f = OUT / f"{tag}.json"
        if not f.exists():
            t1 = time.time(); P = evaluate(tag, X, Y, meta, dev); M = dict(model=tag, train_samples=P["info"]["n_train"], milestone=P["info"]["milestone"], eval_s=round(time.time() - t1, 1), **metrics(Y, P))
            t = f.with_suffix(".tmp"); t.write_text(json.dumps(M, indent=1)); os.replace(t, f); print(tag, json.dumps(M)[:300], flush=True)
        res[tag] = json.loads(f.read_text())
    g = lambda d, *k: (lambda v: "-" if v is None else v)(__import__("functools").reduce(lambda x, y: x.get(y) if isinstance(x, dict) else None, k, d))
    lines = ["| Model | Train samples | Face AUROC | Face Brier | Rep. face acc. | Rot. err. median (deg) | Rot. median, face rows | COM err. median (cm) | Best-of-8 rot. median | Loss AUROC |", "|---|---|---|---|---|---|---|---|---|---|"]
    for k, M in res.items():
        lines.append(f"| {k} | {M.get('train_samples', '-')} | {g(M, 'face', 'auroc')} | {g(M, 'face', 'brier')} | {g(M, 'face', 'rep_acc')} | {g(M, 'rot_deg', 'all', 'median')} | {g(M, 'rot_deg', 'face', 'median')} | "
                     f"{g(M, 'com_cm', 'all', 'median')} | {g(M, 'best_of_8', 'rot_deg', 'median')} | {g(M, 'lost', 'auroc')} |")
    M0 = res["no motion"]; hdr = (f"Offline evaluation on {M0['n']} unseen validation transitions ({M0['n_face']} face changes, {M0['n_lost']} object losses; "
                                  f"rows frozen in results/phase_6_1/evalwm/rows.json), {time.strftime('%Y-%m-%d %H:%M')}, scripts/v61/evalwm61.py.\n\n")
    t = (OUT / "summary.md").with_suffix(".tmp"); t.write_text(hdr + "\n".join(lines) + "\n"); os.replace(t, OUT / "summary.md"); print((OUT / "summary.md").read_text()); print("EVALWM_DONE", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
