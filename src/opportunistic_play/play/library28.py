"""Phase 2.8 contact-frame effect library: portable records, geometric retargeting and depth-2 record chaining.

A play record is re-expressed in its interaction frame F (origin: centre of mass, z: up, x: horizontal push direction), so it no longer depends on the mesh
frame, the object pose or world yaw. A record says: "contact at s_F, approach a_F, motion v_F, with the object supported like this (height, support extents)
and a fixture here (direction, gap), produced rotation rv_F and displacement dp_F". At planning time a record can be placed at any azimuth psi around the
current object: its effect rotates with psi, its contact point is snapped to the current object's surface. Compatibility penalties compare preconditions
(support, fixture relation, surface distance); nothing reads object or tool names, and there is no task-specific rule.

Chaining: every (record, azimuth) has a predicted post-state. For a beam of first records A the same scoring runs from A's post-state; a first move that makes
no progress itself but enables a strong second record (reaching a fixture, tilting onto an edge) gets the value of the pair. Direct plans are the special
case in which no second record is needed.
  python -m opportunistic_play.play.library28 --roots results/oplay28/play/w1 --out results/oplay28/lib/l1.npz [--objects a,b,c]"""
from __future__ import annotations

import argparse, json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

M_AZ = 16
AZ = np.arange(M_AZ) * 2 * np.pi / M_AZ
LEG = {"none": 0, "continue": 1, "maintain": 2, "recontact": 3}; LEG_INV = {v: k for k, v in LEG.items()}
RZ = np.stack([np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1.0]]) for a in AZ])          # (M,3,3)
KEYS = ("s", "a", "v", "w", "v2", "s2", "rv", "dp", "L", "delta", "ms", "phi", "L2", "leg", "psi", "env", "flip", "force", "contact", "ticks", "h", "sup", "ext", "fdir", "fgap", "prot", "rad", "oid", "tid", "ok")


def pose_stats(V_F):
    """V_F: hull vertices in the interaction frame (N,3), COM origin. Height of the COM, support extents (+x,-x,+y,-y of the points within 3 mm of the lowest), footprint extents."""
    z0 = V_F[:, 2].min(); S = V_F[V_F[:, 2] < z0 + 0.003]
    return float(-z0), np.array([S[:, 0].max(), -S[:, 0].min(), S[:, 1].max(), -S[:, 1].min()]), np.array([V_F[:, 0].max(), -V_F[:, 0].min(), V_F[:, 1].max(), -V_F[:, 1].min()])


def frame_of(g_b, v_b, a_b, s_b):
    """Body -> interaction-frame rotation: gravity down, x along the horizontal part of the motion (else approach, else the contact offset)."""
    R0, _ = R.align_vectors([[0, 0, -1.0]], [np.asarray(g_b, float)])
    for d in (v_b, a_b, s_b):
        x = R0.apply(np.asarray(d, float))
        if np.linalg.norm(x[:2]) > 0.2:
            return R.from_euler("z", -np.arctan2(x[1], x[0])) * R0
    return R0


class Library28:
    def __init__(self, data, objects, tools):
        self.d = data; self.objects = list(objects); self.tools = list(tools); self.N = len(data["L"])
        ang = np.linalg.norm(data["rv"], axis=1); ax = data["rv"] / np.maximum(ang[:, None], 1e-9); self.ang = ang
        axz = np.einsum("mij,nj->nmi", RZ, ax)                                                         # (N,M,3) rotation axis at each azimuth
        self.qw = np.cos(ang / 2)[:, None]; self.qv = np.sin(ang / 2)[:, None, None] * axz               # quaternion of the effect at each azimuth
        self.dpw = np.einsum("mij,nj->nmi", RZ, data["dp"])                                            # (N,M,3)
        self.tip = np.degrees(np.linalg.norm(data["rv"][:, :2], axis=1)) > 10.0
        self.moved = (ang > np.radians(3)) | (np.linalg.norm(data["dp"], axis=1) > 0.005)
        self.excl = np.zeros(self.N, bool)

    # ------------------------------------------------------------------ persistence
    @classmethod
    def load(cls, path):
        z = np.load(path, allow_pickle=True); return cls({k: z[k] for k in KEYS}, z["objects"].tolist(), z["tools"].tolist())

    def save(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True); np.savez_compressed(path, objects=np.array(self.objects), tools=np.array(self.tools), **self.d)

    def __len__(self):
        return self.N

    def summary(self):
        return dict(n_records=self.N, effectors=self.tools, objects=self.objects, moved=int(self.moved.sum()), tip=int(self.tip.sum()), env=int(self.d["env"].sum()))

    # ------------------------------------------------------------------ state description
    def query_state(self, obj, Rc, p, step_geom):
        """Support and fixture relation of a pose at every azimuth."""
        com_b = np.asarray(obj.hull.center_mass, float); V = np.asarray(obj.hull.vertices, float)
        if len(V) > 128:
            V = V[np.linspace(0, len(V) - 1, 128).astype(int)]
        W = Rc.apply(V - com_b); com = Rc.apply(com_b) + np.asarray(p, float); sup = np.zeros((M_AZ, 4)); ext = np.zeros((M_AZ, 4)); h = 0.0
        for j in range(M_AZ):
            h, sup[j], ext[j] = pose_stats(W @ RZ[j])                                                  # F coordinates = RZ^T W, row form
        fdir = np.zeros((M_AZ, 3)); fgap = 1.0
        if step_geom is not None:
            c, hb = np.asarray(step_geom["center"], float), np.asarray(step_geom["half"], float); P = W + com; d = np.maximum(np.abs(P - c) - hb, 0.0); k = int(np.argmin((d ** 2).sum(1))); fgap = float(np.linalg.norm(d[k]))
            q = np.clip(P[k], c - hb, c + hb); v = q - com; v[2] = 0.0; v = v / max(np.linalg.norm(v), 1e-9); fdir = v @ RZ                  # direction seen from each azimuth frame
        return dict(com=com, h=h, sup=sup, ext=ext, fdir=fdir, fgap=fgap)

    def penalties(self, st, w_fix=60.0, w_sup=30.0):
        """Precondition mismatch in degrees-of-goal-error units, (N,M). Fixture-mediated records need the fixture where they had it; tipping records need comparable support."""
        d = self.d; P = np.zeros((self.N, M_AZ)); e = d["env"].astype(bool)
        if e.any():
            cosd = d["fdir"][e] @ st["fdir"].T                                                         # (Ne,M)
            P[e] += w_fix * (np.clip(1.0 - cosd, 0, 1.0) + np.minimum(np.abs(d["fgap"][e, None] - st["fgap"]) / 0.03, 1.0))
        t = self.tip
        if t.any():
            P[t] += w_sup * np.minimum(np.abs(d["sup"][t, None, :] - st["sup"][None]).mean(2) / 0.03, 1.0) + w_sup * min(1.0, 0.0) * 0
            P[t] += w_sup * np.minimum(np.abs(d["h"][t] - st["h"]) / 0.03, 1.0)[:, None]
        return P

    def residual(self, R_goal_rel: R):
        """Remaining rotation angle (deg, (N,M)) after each effect, given the required world rotation."""
        x, y, z, w = R_goal_rel.as_quat(); dot = np.abs(self.qw * w + self.qv[..., 0] * x + self.qv[..., 1] * y + self.qv[..., 2] * z)
        return np.degrees(2 * np.arccos(np.clip(dot, 0, 1)))

    def chain(self, obj, Rc, p, R_goal: R, step_geom, beam=48, keep_second=None):
        """Scores of all (record, azimuth): e1 direct, V two-step. Returns dict with arrays and the best second links."""
        st = self.query_state(obj, Rc, p, step_geom); Rrel = R_goal * Rc.inv(); e1 = self.residual(Rrel); P1 = self.penalties(st); score1 = e1 + P1
        score1[self.excl] = 1e3; th_now = float(np.degrees(Rrel.magnitude()))
        # beam: best direct records + records that change the state (translation or tilt) in diverse directions, whatever their immediate progress
        flat = np.argsort(score1, axis=None)[:beam // 2]; beam_idx = list(zip(*np.unravel_index(flat, score1.shape)))
        mv = np.where(self.moved & ~self.excl)[0]
        if len(mv):
            rng = np.random.default_rng(int(abs(th_now) * 1000) % (2 ** 31)); pick = rng.choice(mv, min(beam, len(mv)), replace=False)
            mm = (P1[pick]).argmin(1); order = np.argsort(P1[pick, mm])[: beam - len(beam_idx)]
            beam_idx += [(int(pick[i]), int(rng.integers(M_AZ))) for i in order]
        out = []
        for n, j in beam_idx:
            n = int(n); j = int(j)
            if self.excl[n]:
                continue
            ang = self.ang[n]; rv = RZ[j] @ self.d["rv"][n]; Ra = R.from_rotvec(rv); R1 = Ra * Rc; dp = self.dpw[n, j]; com_b = np.asarray(obj.hull.center_mass, float)
            p1 = np.asarray(p, float) + dp + Rc.apply(com_b) - R1.apply(com_b); st1 = self.query_state(obj, R1, p1, step_geom); e2 = self.residual(R_goal * R1.inv()) + self.penalties(st1); e2[self.excl] = 1e3
            k = np.unravel_index(int(np.argmin(e2)), e2.shape); v = float(e2[k]) + float(P1[n, j]) + 4.0                    # the first link must itself be valid; a second link costs time (4 deg-equivalent)
            out.append(dict(n=n, j=j, v=min(v, float(score1[n, j])), direct=float(score1[n, j]), e1=float(e1[n, j]), second=(int(k[0]), int(k[1])), v2=v))
        return dict(th_now=th_now, st=st, e1=e1, P1=P1, score1=score1, beam=sorted(out, key=lambda r: r["v"]))

    # ------------------------------------------------------------------ retargeting onto the current object
    def retarget(self, n, j, obj, Rc, p, jitter=None):
        """(record n, azimuth j) -> theta in the current body frame, or None when the contact point does not exist on this object. Returns theta, surface miss (m)."""
        d = self.d; com_b = np.asarray(obj.hull.center_mass, float); Rw = RZ[j]                         # F -> world
        Rb = Rc.inv()
        a_w = Rw @ d["a"][n]; v_w = Rw @ d["v"][n]; s_w = Rw @ d["s"][n]; s_b = Rb.apply(s_w) + com_b; a_b = Rb.apply(a_w)
        P, N = obj.surface_p, obj.surface_n; dist = np.linalg.norm(P - s_b, axis=1); ok = (N @ a_b) < -0.15
        if not ok.any():
            return None, 1.0
        i = int(np.argmin(np.where(ok, dist, 9.0))); miss = float(dist[i])
        th = dict(s=P[i].copy(), a=a_b, v=Rb.apply(v_w), L=float(d["L"][n]), delta=float(d["delta"][n]), ms=float(d["ms"][n]), w=Rb.apply(Rw @ d["w"][n]), phi=float(d["phi"][n]), v2=None, L2=float(d["L2"][n]),
                  leg2=LEG_INV[int(d["leg"][n])], s2=None, psi=float(d["psi"][n]), face=None)
        if th["leg2"] == "continue":
            th["v2"] = Rb.apply(Rw @ d["v2"][n])
        return th, miss

    def predicted(self, n, j, Rc, miss=0.0, cand_score=0.0):
        """Effect prediction in the current body frame in the format the planner's library prior reads."""
        rv = RZ[j] @ self.d["rv"][n]; dp = self.dpw[n, j]; Rb = Rc.inv(); conf = float(np.exp(-(miss / 0.02) ** 2))
        return dict(rotvec_b=Rb.apply(rv) * conf, dp_b=Rb.apply(dp) * conf, p_env=float(self.d["env"][n]), p_flip=float(self.d["flip"][n]), p_move=conf * (1.0 if self.moved[n] else 0.0), novelty=0.0, force=float(self.d["force"][n]), p_unsafe=0.0)


def build(roots, out, objects=None, split_path="docs/cross_object_2_8/SPLIT.json", extra_dirs=()):
    from opportunistic_play.objects import ObjectModel
    sp = json.loads(Path(split_path).read_text()); sealed = set(sp["test"]); rows = {k: [] for k in KEYS}; objs = {}; tools = {}; names = []; n_in = 0; n_bad = 0; seen = set()
    dirs = sorted(p.parent for r in roots for p in Path(r).glob("*/*/ds/effect_library.json")) + [Path(d) for d in extra_dirs]
    for dd in dirs:
        a = dd.parent.parent.name
        if a in sealed or (objects is not None and a not in objects):
            continue
        idx = json.loads((dd / "index.json").read_text()); spec = idx["manifest"]["object_spec"]
        if a not in objs:
            objs[a] = ObjectModel.from_spec(spec); names.append(a)
        o = objs[a]; com_b = np.asarray(o.hull.center_mass, float); V = np.asarray(o.hull.vertices, float) - com_b; V = V[np.linspace(0, len(V) - 1, min(128, len(V))).astype(int)]
        L = json.loads((dd / "effect_library.json").read_text()); recs = L["records"] if isinstance(L, dict) else L
        for r in recs:
            n_in += 1; th = r["theta"]; e = r["effect"]
            key = (a, r["eff"], round(float(th["L"]), 6), round(float(th["psi"]), 6), round(float(e["ang"]), 6))
            if key in seen:                                                           # seeded play files repeat their seed records
                continue
            seen.add(key)
            if r["eff"] not in tools:
                tools[r["eff"]] = len(tools)
            if e.get("contact", 0) < 1:
                n_bad += 1; continue
            s_b = np.asarray(th["s"], float); v_b = np.asarray(th["v"], float); a_b = np.asarray(th["a"], float); RF = frame_of(r["g_b"], v_b, a_b, s_b - com_b)
            rv_b = np.asarray(e["axis_b"], float) * float(e["ang"]); Rrel = R.from_rotvec(rv_b); dp_com = np.asarray(e["dp_b"], float) + Rrel.apply(com_b) - com_b
            h, sup, ext = pose_stats(RF.apply(V)); g = r.get("graph") or {}; fd = g.get("fix_dir_b"); fg = g.get("fix_dist")
            rows["s"].append(RF.apply(s_b - com_b)); rows["a"].append(RF.apply(a_b)); rows["v"].append(RF.apply(v_b)); rows["w"].append(RF.apply(np.asarray(th["w"], float)))
            rows["v2"].append(RF.apply(np.asarray(th["v2"], float)) if th.get("v2") is not None else np.zeros(3)); rows["s2"].append(RF.apply(np.asarray(th["s2"], float) - com_b) if th.get("s2") is not None else np.zeros(3))
            rows["rv"].append(RF.apply(rv_b)); rows["dp"].append(RF.apply(dp_com)); rows["L"].append(th["L"]); rows["delta"].append(th["delta"]); rows["ms"].append(th["ms"]); rows["phi"].append(th["phi"]); rows["L2"].append(th.get("L2", 0.0))
            rows["leg"].append(LEG.get(th.get("leg2", "none"), 0)); rows["psi"].append(th.get("psi", 0.0)); rows["env"].append(bool(e["env"])); rows["flip"].append(bool(e["flip"])); rows["force"].append(e["force"]); rows["contact"].append(e["contact"]); rows["ticks"].append(e["ticks"])
            rows["h"].append(h); rows["sup"].append(sup); rows["ext"].append(ext); rows["fdir"].append(RF.apply(np.asarray(fd, float)) if fd is not None else np.zeros(3)); rows["fgap"].append(float(fg) if fg is not None else 1.0)
            sh = r.get("shape", [0, 0]); rows["prot"].append(sh[0]); rows["rad"].append(sh[1]); rows["oid"].append(names.index(a)); rows["tid"].append(tools[r["eff"]]); rows["ok"].append(e.get("status") == "completed")
    data = {k: np.asarray(v, np.float32 if k not in ("leg", "env", "flip", "oid", "tid", "ok") else None) for k, v in rows.items()}
    lib = Library28(data, names, list(tools)); lib.save(out); print(f"{n_in} records in, {n_bad} without contact dropped, {lib.N} kept", lib.summary()); return lib


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--roots", nargs="+", required=True); ap.add_argument("--out", required=True); ap.add_argument("--objects", default=None); a = ap.parse_args()
    build(a.roots, a.out, objects=set(a.objects.split(",")) if a.objects else None)
