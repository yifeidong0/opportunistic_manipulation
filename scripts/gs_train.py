"""Fit a 3D Gaussian splat to posed RGB(-D) views and evaluate held-out views (toolchain test for the
video -> reconstructed-scene direction). Runs in the `bdex-gs` env (CUDA PyTorch + gsplat).

  python scripts/gs_train.py results/gs/slot_s2 --iters 4000
Every 8th view is held out. Gaussians are initialised by back-projecting the training depth maps (synthetic capture
has exact depth; a real capture would use SfM points or monocular depth instead). Writes metrics.json,
heldout_*.png (GT | render) and orbit.mp4.
"""

import argparse
import json
import math
from pathlib import Path

import imageio.v2 as imageio
import numpy as np
import torch
from gsplat import rasterization

ap = argparse.ArgumentParser()
ap.add_argument("root")
ap.add_argument("--iters", type=int, default=4000)
ap.add_argument("--max-points", type=int, default=250000)
a = ap.parse_args()
root = Path(a.root)
dev = "cuda"
meta = json.loads((root / "cameras.json").read_text())
imgs = [imageio.imread(root / "frames" / f"{m['name']}.png")[..., :3] / 255.0 for m in meta]
deps = [np.load(root / "depth" / f"{m['name']}.npy") for m in meta]
K = np.array([m["K"] for m in meta], np.float32)
W2C = np.array([np.vstack([np.array(m["w2c"]), [0, 0, 0, 1]]) for m in meta], np.float32)
H, Wd = imgs[0].shape[:2]
test = [i for i in range(len(meta)) if i % 8 == 0]
train = [i for i in range(len(meta)) if i % 8 != 0]

# --- init from depth back-projection of training views (points within 1.5 m of the cameras' look-at region)
pts, cols = [], []
v, u = np.mgrid[0:H, 0:Wd]
for i in train:
    d = deps[i]
    m = (d > 0.05) & (d < 1.6)
    z = d[m]
    x = (u[m] - K[i][0, 2]) / K[i][0, 0] * z
    y = (v[m] - K[i][1, 2]) / K[i][1, 1] * z
    pc = np.stack([x, y, z, np.ones_like(z)], -1)
    pw = (np.linalg.inv(W2C[i]) @ pc.T).T[:, :3]
    pts.append(pw)
    cols.append(imgs[i][m])
pts = np.concatenate(pts)
cols = np.concatenate(cols)
sel = np.random.default_rng(0).choice(len(pts), min(a.max_points, len(pts)), replace=False)
pts, cols = pts[sel], cols[sel]
N = len(pts)
means = torch.tensor(pts, device=dev, dtype=torch.float32).requires_grad_()
scales = torch.full((N, 3), math.log(0.003), device=dev).requires_grad_()
quats = torch.tensor(np.tile([1.0, 0, 0, 0], (N, 1)), device=dev, dtype=torch.float32).requires_grad_()
opac = torch.full((N,), 2.0, device=dev).requires_grad_()
colr = torch.logit(torch.tensor(cols, device=dev, dtype=torch.float32).clamp(0.02, 0.98)).requires_grad_()
opt = torch.optim.Adam([dict(params=[means], lr=1.6e-4), dict(params=[scales], lr=5e-3), dict(params=[quats], lr=1e-3),
                        dict(params=[opac], lr=5e-2), dict(params=[colr], lr=2.5e-3)])
Kt = torch.tensor(K, device=dev)
Vt = torch.tensor(W2C, device=dev)
GT = torch.tensor(np.stack(imgs), device=dev, dtype=torch.float32)
bg = torch.tensor(GT.reshape(-1, 3).median(0).values, device=dev)


def render(idx):
    out, _, _ = rasterization(means, torch.nn.functional.normalize(quats, dim=-1), torch.exp(scales), torch.sigmoid(opac),
                              torch.sigmoid(colr), Vt[idx], Kt[idx], Wd, H, backgrounds=bg.expand(len(idx), 3))
    return out


def psnr(x, y):
    return float(-10 * torch.log10(torch.mean((x - y) ** 2)))


log = []
rng = np.random.default_rng(0)
for it in range(a.iters + 1):
    idx = torch.tensor(rng.choice(train, 4, replace=False), device=dev)
    img = render(idx)
    loss = torch.abs(img - GT[idx]).mean()
    opt.zero_grad()
    loss.backward()
    opt.step()
    if it % 500 == 0:
        with torch.no_grad():
            p = np.mean([psnr(render(torch.tensor([i], device=dev))[0], GT[i]) for i in test])
        log.append(dict(iter=it, loss=float(loss), heldout_psnr=p))
        print(it, round(float(loss), 4), "held-out PSNR", round(p, 2), flush=True)
with torch.no_grad():
    res = []
    for i in test:
        r = render(torch.tensor([i], device=dev))[0].clamp(0, 1)
        res.append(psnr(r, GT[i]))
        if len(res) <= 4:
            imageio.imwrite(root / f"heldout_{i:03d}.png", (np.concatenate([GT[i].cpu().numpy(), r.cpu().numpy()], 1) * 255).astype(np.uint8))
    # novel orbit (not in the capture): lower elevation, closer
    C2W0 = np.linalg.inv(W2C[0])
    ctr = np.array([np.linalg.inv(W2C[j])[:3, 3] for j in range(len(meta))]).mean(0)
    look = (np.linalg.inv(W2C[0])[:3, 3] + np.linalg.inv(W2C[0])[:3, 2] * 0.5)
    frames = []
    for t in np.linspace(0, 2 * np.pi, 90):
        eye = look + np.array([0.42 * np.cos(t), 0.42 * np.sin(t), 0.22])
        f = look - eye
        f /= np.linalg.norm(f)
        rgt = np.cross(f, [0, 0, 1.0])
        rgt /= np.linalg.norm(rgt)
        dn = np.cross(f, rgt)
        R = np.stack([rgt, dn, f])           # rows: camera x (right), y (down), z (forward) in world
        w2c = np.eye(4, dtype=np.float32)
        w2c[:3, :3] = R
        w2c[:3, 3] = -R @ eye
        out, _, _ = rasterization(means, torch.nn.functional.normalize(quats, dim=-1), torch.exp(scales), torch.sigmoid(opac),
                                  torch.sigmoid(colr), torch.tensor(w2c, device=dev)[None], Kt[:1], Wd, H, backgrounds=bg[None])
        frames.append((out[0].clamp(0, 1).cpu().numpy() * 255).astype(np.uint8))
    imageio.mimsave(root / "orbit.mp4", frames, fps=20)
json.dump(dict(n_gaussians=N, n_train=len(train), n_test=len(test), iters=a.iters, heldout_psnr=float(np.mean(res)),
               heldout_psnr_per_view=res, log=log), open(root / "metrics.json", "w"), indent=1)
print("held-out PSNR", np.mean(res))
