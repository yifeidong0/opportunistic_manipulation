"""Phase 5.4 A6 calibration (CLAUDE_INSTRUCTIONS_54 §10): Platt scaling of a model's predicted object-loss probability, fitted ONLY on the frozen
development on-policy set (results/phase_5_4/eval/onpol_base54__<tag>_rows.npz; Base54 development decision states, roots 100-123), written to
<model dir>/calib_loss.json. Applied only when a controller is launched with the 'p54cal:' model prefix (mpc54.load_predictor).
  python scripts/v54/calib54.py --tags A5_mix"""
import argparse, json
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tags", nargs="+", required=True); a = ap.parse_args()
    for tag in a.tags:
        z = np.load(f"results/phase_5_4/eval/onpol_base54__{tag}_rows.npz"); rows = json.loads(str(z["rows"])); p = np.clip(np.array([r["lost_p"] for r in rows]), 1e-4, 1 - 1e-4); y = np.array([r["lost_t"] for r in rows]) > 0.5
        x = np.log(p / (1 - p))[:, None]; lr = LogisticRegression(C=1e4).fit(x, y); A = float(lr.coef_[0, 0]); B = float(lr.intercept_[0]); q = 1 / (1 + np.exp(-(A * x[:, 0] + B)))
        rec = dict(a=A, b=B, fit_set="onpol_base54 (development roots 100-123)", n=int(len(y)), true_rate=float(y.mean()), mean_p_raw=float(p.mean()), mean_p_cal=float(q.mean()), brier_raw=float(((p - y) ** 2).mean()), brier_cal=float(((q - y) ** 2).mean()))
        (Path("results/phase_5_4/wm/models") / tag / "calib_loss.json").write_text(json.dumps(rec, indent=1)); print(tag, rec)


if __name__ == "__main__":
    main()
