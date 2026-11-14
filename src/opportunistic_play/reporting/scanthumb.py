"""Sidebar object thumbnails drawn from the textured scan (added 2026-11-14 with the geometry fix): the object's true shape and colours at a
logged orientation, replacing the planner-hull thumbnail with facets coloured by body axis (mosaic.Thumb). Surface points are sampled once
with their texture colour; each frame rotates them, culls back-facing points, shades them (Lambert, same light as mosaic.Thumb), z-buffers
2 x 2 pixel splats at twice the size, closes sampling gaps from the nearest neighbour and downsamples. Same view direction, centring (bounds centre) and size rule as mosaic.Thumb, so goal
and current thumbnails of either kind are drawn the same way."""
from __future__ import annotations

import numpy as np
from PIL import Image


class ScanThumb:
    def __init__(self, asset, scale, size, n=None, seed=0, fill_passes=4, fill_min=4):
        import trimesh
        from opportunistic_play.objdecomp import asset_dir
        m = trimesh.load(asset_dir(asset) / "textured.obj", force="mesh"); m.apply_scale(scale)
        # about three visible points per pixel at twice the size; fewer leave gaps the fill cannot close
        n = n or int(120000 * (size / 90) ** 2)
        X, fi, col = trimesh.sample.sample_surface(m, n, sample_color=True, seed=seed)
        c = np.asarray(m.bounds).mean(0); self.X = np.asarray(X) - c; self.N = np.asarray(m.face_normals)[fi]; self.C = np.asarray(col, float)[:, :3]
        self.size = size; self.r = float(np.linalg.norm(np.asarray(m.vertices) - c, axis=1).max())
        az, el = np.radians(35), np.radians(25); self.V = np.array([[np.cos(az), np.sin(az), 0], [-np.sin(az) * np.sin(el), np.cos(az) * np.sin(el), np.cos(el)], [-np.sin(az) * np.cos(el), np.cos(az) * np.cos(el), -np.sin(el)]])          # right, up, into the screen
        li = np.array([0.3, 0.5, -0.8]); self.li = li / np.linalg.norm(li); self.fill_passes = fill_passes; self.fill_min = fill_min

    def draw(self, Rm, bg=(245, 245, 242)):
        S = 2 * self.size; P = self.X @ Rm.T @ self.V.T; n = self.N @ Rm.T @ self.V.T; vis = n[:, 2] < 0
        P = P[vis]; col = self.C[vis] * (0.55 + 0.45 * np.clip(n[vis] @ self.li, 0.0, None))[:, None]; sc = 0.45 * S / self.r
        xi = np.floor(S / 2 + sc * P[:, 0]).astype(int); yi = np.floor(S / 2 - sc * P[:, 1]).astype(int)
        pix = np.concatenate([(yi + dy) * S + (xi + dx) for dy in (0, 1) for dx in (0, 1)]); ok = np.concatenate([(xi + dx >= 0) & (xi + dx < S) & (yi + dy >= 0) & (yi + dy < S) for dy in (0, 1) for dx in (0, 1)])
        z = np.tile(P[:, 2], 4)[ok]; pix = pix[ok]; cc = np.tile(col, (4, 1))[ok]
        o = np.lexsort((z, pix)); ps = pix[o]; first = np.r_[True, ps[1:] != ps[:-1]]                       # nearest point per pixel
        D = np.full(S * S, np.inf); D[ps[first]] = z[o][first]; C = np.zeros((S * S, 3)); C[ps[first]] = cc[o][first]; D = D.reshape(S, S); C = C.reshape(S, S, 3)
        for _ in range(self.fill_passes):                                                                   # close sampling gaps: an empty pixel with >= fill_min of 8 filled neighbours takes the nearest one
            Dp = np.pad(D, 1, constant_values=np.inf); Cp = np.pad(C, ((1, 1), (1, 1), (0, 0)))
            sh = [(dy, dx) for dy in (0, 1, 2) for dx in (0, 1, 2) if (dy, dx) != (1, 1)]
            DS = np.stack([Dp[dy:dy + S, dx:dx + S] for dy, dx in sh]); k = DS.argmin(0); hole = np.isinf(D) & (np.isfinite(DS).sum(0) >= self.fill_min)
            if not hole.any():
                break
            CS = np.stack([Cp[dy:dy + S, dx:dx + S] for dy, dx in sh]); yy, xx = np.nonzero(hole); D[yy, xx] = DS[k[yy, xx], yy, xx]; C[yy, xx] = CS[k[yy, xx], yy, xx]
        img = np.where(np.isinf(D)[..., None], np.asarray(bg, float), C)
        return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((self.size, self.size), Image.LANCZOS)
