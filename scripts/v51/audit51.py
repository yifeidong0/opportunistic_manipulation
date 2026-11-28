"""Phase 5.1.0 repetition audit of the existing Phase 5 box play (matched-sibling collector): in a deterministic sample of sibling groups
(decision batches from one restored state) compute the frozen action signature of every sibling, the exact-key collision rate within a group,
the continuous nearest-neighbour signature distance within the group, and the share of groups with >= 4 siblings under the novelty threshold
("repeated visual families"). Source cell = desc51 cell of the recorded start state (shard tick 0; contacts from the recorded tokens).
-> results/phase_5_1/registry/audit51_phase5.json and the RESULTS_51 §B paragraph.
  OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v51/audit51.py"""
import hashlib, json, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "src")
from opportunistic_play.common import wxyz_to_R
from opportunistic_play.contacts.extract import MODES, PAIR_IDX as PI
from opportunistic_play.objects import ObjectModel
from opportunistic_play.phase51 import desc51 as D
from opportunistic_play.phase311.exec311 import VERSIONS
from opportunistic_play.phase38.prims38 import PRIMS38_SHA

ROOTS = ["results/phase_5/5.12/B/r0", "results/phase_5/5.12/B/r1", "results/phase_5/5.01/B/r0"]


def agg_from_tokens(tok, Rm, p):
    act = tok[:, 0] > 0.5; x_w = np.full((3, 3), np.nan); n_w = np.full((3, 3), np.nan)
    for i in range(3):
        if act[i]:
            x_w[i] = Rm.apply(tok[i, 1:4]) + p; n_w[i] = Rm.apply(tok[i, 4:7])
    modes = np.array([int(np.argmax(tok[i, 7:15])) if act[i] else 0 for i in range(3)]); return dict(active=act, J=np.expm1(tok[:, 16]), x_w=x_w, n_w=n_w, x_c=tok[:, 1:4], v_rel_t=tok[:, 15], v_pt=np.zeros(3)), modes


def main():
    groups = []; obj = None; perm = None
    for root in ROOTS:
        d = Path(root); I = json.loads((d / "index.json").read_text()); spec = I["manifest"]["object_spec"]
        if obj is None:
            obj = ObjectModel.from_spec(spec); perm = D.canon_perm(obj.hull)[0]
        for si, sc in enumerate(I["scenes"]):
            rf = d / f"rec_{si:05d}.json"
            if not rf.exists():
                continue
            Z = np.load(d / f"sc_{si:05d}.npz"); by = {}
            for r in json.loads(rf.read_text()):
                if r.get("traj") is None or r["endpoint"] == "entry_fail":
                    continue
                by.setdefault((si, r.get("decision"), r.get("parent")), []).append(r)
            edge_y = sc.get("edge_y"); boxes = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]
            for k, rs in by.items():
                if len(rs) < 3:
                    continue
                j0 = rs[0]["traj"]; q0 = Z[f"{j0}/cube_q"][0]; p0 = Z[f"{j0}/cube_p"][0]; tok0 = Z[f"{j0}/tokens"][0]; Rm = wxyz_to_R(q0); agg, modes = agg_from_tokens(tok0, Rm, p0)
                m = dict(q=q0, p=p0, v=Z[f"{j0}/cube_v"][0], w=Z[f"{j0}/cube_w"][0]); d0 = D.phi(m, agg, modes, obj, boxes, edge_y, perm); cell = D.cell_key(d0, 1, with_velocity=True)
                sigs = []
                for r in rs:
                    u = dict(r["u"], family=r["family"]); key, vec = D.action_signature(u, cell, None, VERSIONS.get(r["family"], PRIMS38_SHA)); sigs.append((key, vec, r["family"], r.get("sib")))
                keys = [s[0] for s in sigs]; vecs = np.stack([s[1] for s in sigs]); n = len(sigs); nn = []
                for i in range(n):
                    dd = [np.linalg.norm(vecs[i] - vecs[j]) for j in range(n) if j != i]; nn.append(min(dd))
                groups.append(dict(root=root, scene=si, decision=k[1], n=n, families=sorted({s[2] for s in sigs}), exact_collisions=n - len(set(keys)), nn_dist_mean=float(np.mean(nn)), under_threshold=int(sum(x < D.FREEZE["novelty_threshold"] for x in nn)), repeated_family=bool(sum(x < D.FREEZE["novelty_threshold"] for x in nn) >= 4)))
    groups.sort(key=lambda g: hashlib.sha256(f"audit51|{g['root']}|{g['scene']}|{g['decision']}".encode()).hexdigest()); sample = groups[:120]
    N = sum(g["n"] for g in sample); coll = sum(g["exact_collisions"] for g in sample); under = sum(g["under_threshold"] for g in sample); rep = sum(g["repeated_family"] for g in sample)
    out = dict(roots=ROOTS, groups_total=len(groups), groups_sampled=len(sample), siblings=N, exact_collision_rate=coll / max(N, 1), under_threshold_rate=under / max(N, 1), nn_dist_mean=float(np.mean([g["nn_dist_mean"] for g in sample])) if sample else None, groups_with_repeated_family=rep, groups_with_repeated_family_frac=rep / max(len(sample), 1), threshold=D.FREEZE["novelty_threshold"], sample=sample[:40])
    Path("results/phase_5_1/registry/audit51_phase5.json").write_text(json.dumps(out, indent=1)); print({k: v for k, v in out.items() if k != "sample"})


if __name__ == "__main__":
    main()
