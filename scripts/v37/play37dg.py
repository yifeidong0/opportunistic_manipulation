"""Phase 3.7 arm DG37: global resets that jointly target fine-state diversity and under-covered contact-primitive (macro) transitions.
Same collector, contexts, seeds, K, horizon, proposer and archive/restore gates as the Phase 3.6 GR arm (play36gr.CollectorGR); only the
reset sampler changes. Pilot mixture (PLAN_37 §2, frozen before any outcome): 20 % fresh (5 % root + 15 % uniform over eligible entries),
40 % inverse-visit fine-state coverage (GR's score), 40 % under-covered macro-edge sources: entries whose macro node (support cell | tool
contact | settled) has the fewest distinct outgoing macro edges so far in the scene and the fewest archived states, softmax T = 0.3.
The model-disagreement component (20 % in the proposed default) is 0 in this pilot because no macro model existed at launch; realized
bucket counts are logged in index.json: the inherited counter names are kept, so **b_hold counts the macro bucket** (the hold bucket itself is off), b_root + b_rand = fresh, b_cov = coverage.
  OPLAY_SPLIT=... PYTHONPATH=src python scripts/v37/play37dg.py --tool ... --grasp ... --asset ... --fixture ... --ticks 12000 --seed 1 --out results/phase_3_7/play/DG/s1/<ctx>"""
import sys
sys.path.insert(0, "scripts/v36")
import numpy as np
import play36gr as GR

MIX = dict(root=0.05, rand=0.15, cov=0.40, macro=0.40); TEMP = 0.3


def phi(key36):
    """macro node of a key36 'cell|gap|yaw|touching|h|settled' -> 'cell|touching|settled'."""
    p = key36.split("|"); return f"{p[0]}|{p[3]}|{p[5]}" if len(p) >= 6 else key36


class CollectorDG(GR.CollectorGR):
    def sample(self, arch, rng, degree):
        ok = [e for e in arch if e["invalid"] < 2 and e["n_reset"] < GR.RESET_CAP and (GR.HOLD_BUCKET or e["kind"] != "hold")]
        if not ok:
            return arch[0], "root"
        r = rng.random(); b = "root" if r < MIX["root"] else "rand" if r < MIX["root"] + MIX["rand"] else "cov" if r < MIX["root"] + MIX["rand"] + MIX["cov"] else "macro"
        if b == "root":
            return arch[0], b
        if b == "rand":
            return ok[int(rng.integers(len(ok)))], b
        if b == "cov":
            keys = [e["key"] for e in ok]; nres = {k: sum(x["n_reset"] for x in arch if x["key"] == k) for k in set(keys)}
            S = np.array([1.0 / np.sqrt(1.0 + nres[e["key"]]) + 0.5 / np.sqrt(1.0 + len(degree.get(e["key"], set()))) for e in ok])
        else:
            mout = {}
            for k, dsts in degree.items():
                mout.setdefault(phi(k), set()).update(phi(d) for d in dsts)
            nphi = {}
            for e in arch:
                nphi[phi(e["key"])] = nphi.get(phi(e["key"]), 0) + 1
            S = np.array([1.0 / np.sqrt(1.0 + len(mout.get(phi(e["key"]), set()))) + 0.5 / np.sqrt(nphi[phi(e["key"])]) for e in ok])
        w = np.exp((S - S.max()) / TEMP); w /= w.sum(); return ok[int(rng.choice(len(ok), p=w))], ("hold" if b == "macro" else b)


if __name__ == "__main__":
    GR.CollectorGR = CollectorDG; GR.ENV_VERSION = "rigid_v2_inertia_floor_1e-3/play37dg_v1"; GR.main()
