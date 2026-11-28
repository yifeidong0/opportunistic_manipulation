"""Phase 5.8 Gate A: L1 contact-viability gate of the hybrid planner, calibrated and tested offline on the held-out candidates of a data58 file
(DECISIONS_58 I12). For an L1 model run exactly as in closed loop (scripts/v58/pred58.L1Core settings: planning-time start state, training-split
first-tick mode prior, cumulative end rule, clamp; --samples / --steps as in the closed loop):
  * gate signals per candidate: fraction of members predicting any tool contact, loss probability, member spread of the end rotation (deg);
  * the uncertainty threshold = 95th percentile of that spread on these candidates -> results/phase_5_8/models/gate58.json[<L1 tag>];
  * what the gates catch: true tool contact, true loss and true no-motion (object moved < 0.5 cm and < 2 deg) among gated vs ungated candidates;
  * hybrid ranking: the outcome model's prediction with p_lost = 1 on gated candidates (exactly HPred) -> eval58.terminal_metrics, against the
    outcome model alone on the same candidates.
Also writes the first-tick mode prior results/phase_5_8/models/m0_prior_ga58.json (training split) if missing.
  python scripts/v58/gate58.py --data results/phase_5_8/data/ga58.pt --l1 GA_L1_MLP_PS --o GA_O_MLP [--samples 1 --steps 2]"""
import argparse, json, os, sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b"); sys.path.insert(0, "scripts/v57"); sys.path.insert(0, "scripts/v58")
import dit57 as D7
import eval58 as E
import l158 as L
import pc55b as PC
import pred58 as PR
from opportunistic_play.phase54.model54 import rot6d_inv

OUT = Path("results/phase_5_8/analysis/gateA_hybrid.json")


def atomic(p, obj):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True); t = p.with_suffix(".tmp"); t.write_text(json.dumps(obj, indent=1, default=float)); os.replace(t, p)


@torch.no_grad()
def o_pred(tag, X, Yv, va_pool):
    M = torch.load(E.MD / tag / "model.pt", weights_only=False, map_location="cpu")
    if "nets" in M:
        nets = [PC.Net(M["d_in"], "face", h=M["h"], depth=M["depth"]) for _ in M["nets"]]
        for n_, sd in zip(nets, M["nets"]):
            n_.load_state_dict(sd); n_.eval()
        xn = torch.as_tensor(np.clip((X[va_pool] - M["mu"]) / M["sd"], -8, 8), dtype=torch.float32); return PC.decode(torch.stack([n_(xn) for n_ in nets]), Yv, "face")
    model, M = D7.load_model(E.MD / tag, "cpu"); xn = torch.as_tensor(np.clip((X[va_pool] - M["mu"]) / M["sd"], -8, 8), dtype=torch.float32); pl = D7.p_lost(model, xn).numpy()
    ys = D7.sample(model, xn, K=8, steps=10, seed=0); com, Rm = D7.decode_samples(ys, Yv, M["y_mu"], M["y_sd"]); return D7.pc_dict(com, Rm, pl)


@torch.no_grad()
def main(a):
    torch.set_num_threads(int(os.environ.get("OMP_NUM_THREADS", "4"))); D = torch.load(a.data, weights_only=False); P = torch.load(a.pool, weights_only=False)
    if not PR.M0_PRIOR.exists():
        atomic(PR.M0_PRIOR, dict(prior=L.m0_prior_of(D).tolist(), data=str(a.data), split="train", rule="training-split marginal of the first-tick contact modes (tool, table, rail) x 8"))
    m0 = np.asarray(json.loads(PR.M0_PRIOR.read_text())["prior"]); va = np.where(D["split"] == "val")[0]; va_pool = D["pool"][va]; Yv = [P["Y"][i] for i in va_pool]
    model, B = L.load(E.MD / a.l1, "cpu"); C = torch.as_tensor(D["C"][va]); s0, m0b = L.plan_state(C, m0); A = torch.as_tensor(D["A_nom"][va]); nom = torch.as_tensor(D["nominal"][va])
    contact, pl, spread = [], [], []
    for i in range(0, len(va), 256):
        sl = slice(i, min(len(va), i + 256))
        o = L.rollout(model, s0[sl], m0b[sl], A[sl], nom[sl], C[sl], samples=a.samples, steps=a.steps, seed=0, end_rule="cum", clamp=True, record=True)
        com, Rw = PR.world_pose(o["S_end"], D["RF"][va[sl]], D["com0"][va[sl]]); Rw = D7.proj_so3(Rw); pl.append(o["p_lost"].mean(0).numpy())
        tool = o["M_seq"][:, :, :, 0, list(PR.CONTACT)].sum(-1); alive = torch.arange(tool.shape[2])[None, None] < o["n_ticks"][..., None]
        contact.append(((tool > 0.5) & alive).any(-1).float().mean(0).numpy()); spread.append(D7.plan_dict(com, Rw, pl[-1])["spread"])
    contact, pl, spread = map(np.concatenate, (contact, pl, spread)); th = float(np.percentile(spread, 95)) if spread.max() > 0 else float("inf")
    g = json.loads(PR.GATE.read_text()) if PR.GATE.exists() else {}; g[a.l1] = dict(spread_p95=th, samples=a.samples, steps=a.steps, n=int(len(va)), data=str(a.data), split="val"); atomic(PR.GATE, g)
    # truth per candidate
    st, Ln = D["start"][va], D["length"][va]; S0, S1 = D["S"][st], D["S"][st + Ln - 1]
    true_contact = np.array([np.isin(D["MODE"][s:s + l, 0], PR.CONTACT).any() for s, l in zip(st, Ln)]); true_lost = D["lost"][va] > 0
    ang = np.degrees(np.linalg.norm(E.so3.log(rot6d_inv(torch.as_tensor(S1[:, 3:9])) @ rot6d_inv(torch.as_tensor(S0[:, 3:9])).transpose(-1, -2)).numpy(), axis=1))
    still = (0.1 * np.linalg.norm(S1[:, 0:3] - S0[:, 0:3], axis=1) < 0.005) & (ang < 2.0)
    gates = dict(no_contact=contact < 0.5, lost=pl > 0.5, unc=spread > th); gates["any"] = gates["no_contact"] | gates["lost"] | gates["unc"]
    rate = lambda m, t: (float(t[m].mean()) if m.any() else None)
    stats = {k: dict(n=int(m.sum()), frac=float(m.mean()), true_no_contact=rate(m, ~true_contact), true_lost=rate(m, true_lost), true_still=rate(m, still),
                     ungated_true_no_contact=rate(~m, ~true_contact), ungated_true_lost=rate(~m, true_lost), ungated_true_still=rate(~m, still)) for k, m in gates.items()}
    Po = o_pred(a.o, P["X"], Yv, va_pool); base = E.terminal_metrics(P["G"], Yv, Po); Ph = dict(Po); Ph["p_lost"] = np.where(gates["any"], 1.0, np.asarray(Po["p_lost"], float))
    hyb = E.terminal_metrics(P["G"], Yv, Ph)
    res = json.loads(OUT.read_text()) if OUT.exists() else {}; key = f"{a.l1}|{a.o}|s{a.samples}k{a.steps}"
    res[key] = dict(l1=a.l1, o=a.o, samples=a.samples, steps=a.steps, spread_p95=th, base_rates=dict(no_contact=float((~true_contact).mean()), lost=float(true_lost.mean()), still=float(still.mean())),
                    gates=stats, outcome_only=base, hybrid=hyb); atomic(OUT, res)
    pick = lambda t: dict(regret_mean=t["regret_mean"], regret_median=t["regret_median"], top1=t["top1_recall"], rho=t["spearman_mean"], flip_recall=t["flip_recall"], brier=t["brier"])
    print(json.dumps(dict(key=key, gates=stats, outcome_only=pick(base), hybrid=pick(hyb)), indent=1, default=float))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--data", required=True); ap.add_argument("--pool", default="results/phase_5_5b/data/grid_pool.pt"); ap.add_argument("--l1", required=True); ap.add_argument("--o", required=True)
    ap.add_argument("--samples", type=int, default=1); ap.add_argument("--steps", type=int, default=2); main(ap.parse_args())
