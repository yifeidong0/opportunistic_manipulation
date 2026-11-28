"""Phase 3.11 step 3 diagnostic (user plan 2026-11-17 23:16): where do ranking errors concentrate? Same-start sibling groups of the held-out
play (val + ctx_holdout lineages of the four seed-0 collectors; >= 3 siblings, measured settled-rotation magnitudes not all equal). For each
model the top-1 pick is compared with the best sibling (largest measured settled rotation, the quantity of the registered ranking metric);
a group is a ranking error when the regret exceeds 10 deg. Errors are classified by the contact modes of the picked and the best sibling
(settled without support change / support change / interrupted) and by the picked sibling's family.
  python scripts/v311/rankanal311.py --models pool_avg_s0h pool_axisprior_s0h G2_s0h"""
import argparse, json, os, sys
from collections import Counter
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v311")
import train311_l2m as TM
from opportunistic_play.phase38.macro38 import FeatWM, Macro38
from opportunistic_play.phase311.exec311 import FAMILIES311
from opportunistic_play.phase311.macro311 import Macro311
from opportunistic_play.phase311.macro311m import Macro311M, modes

MODE = {0: "settled", 1: "support change", 2: "interrupted"}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--models", nargs="+", required=True); ap.add_argument("--out", default="results/phase_3_11/analysis/rankanal311.json"); a = ap.parse_args()
    dev = os.environ.get("OPLAY_DEVICE", "cpu"); D = TM.load(); feat = FeatWM("results/phase_3_6/models/w36_G", dev); feat.ensure(sorted(set(D["asset"])), sorted(set(D["tool"])), TM.T.SPLIT); oid, tid = feat.ids(list(D["asset"]), list(D["tool"]))
    idx = np.where(D["split"] != "train")[0]; MO = modes(D)[idx]; t = np.degrees(np.linalg.norm(D["Y"][idx, 6:9], axis=1)); g = D["grp_key"][idx]; fam = D["FAM"][idx]; res = {}
    groups = [np.where(g == u)[0] for u in np.unique(g)]; groups = [ii for ii in groups if len(ii) >= 3 and t[ii].std() > 1.0]
    for name in a.models:
        d_ = torch.load(TM.MD / f"l2_{name}" / "model.pt", map_location="cpu", weights_only=False); is_mode = d_["cfg"].get("family") == "mode"
        m = (Macro311M if is_mode else Macro311).load(TM.MD / f"l2_{name}", feat, dev); P = m.predict(D["X"][idx], oid[idx], tid[idx])
        score = ((P["pk"].mean(0) * np.degrees(np.linalg.norm(P["mu_modes"].mean(0)[..., 6:9], axis=-1))).sum(1) if is_mode else np.degrees(np.linalg.norm(P["mu"].mean(0)[:, 6:9], axis=1)))
        err = Counter(); fams = Counter(); n_err = 0; reg = []
        for ii in groups:
            k = ii[np.argmax(score[ii])]; b = ii[np.argmax(t[ii])]; r = t[b] - t[k]; reg.append(r)
            if r > 10.0:
                n_err += 1; err[f"picked {MODE[int(MO[k])]} / best {MODE[int(MO[b])]}"] += 1; fams[FAMILIES311[int(fam[k])]] += 1
        res[name] = dict(groups=len(groups), errors=n_err, mean_regret=round(float(np.mean(reg)), 2), by_modes=dict(err.most_common()), picked_family=dict(fams.most_common()))
        print(name, json.dumps(res[name]), flush=True)
    base = dict(groups=len(groups), best_mode=dict(Counter(MODE[int(MO[ii[np.argmax(t[ii])]])] for ii in groups)))
    o = Path(a.out); tmp = o.with_suffix(".tmp"); tmp.write_text(json.dumps(dict(base=base, models=res), indent=1)); os.replace(tmp, o); print(json.dumps(base))


if __name__ == "__main__":
    main()
