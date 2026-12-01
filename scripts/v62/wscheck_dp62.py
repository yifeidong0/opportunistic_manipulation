"""Phase 6.2 test-route controller for the Diffusion Policy baseline (E1.9): scripts/v61/wscheck61.py unchanged (same trials, outputs, resume),
except that each trial job runs scripts/v62/q62dp.sh (entry scripts/v62/dp62.py run) instead of scripts/v61/q61.sh. --method wm with the dp62
model directory as --model (wscheck61 passes it as g61:<dir>|<system>|<grasp>; dp62 recognises family "dp62"), e.g.
  python scripts/v62/wscheck_dp62.py --method wm --tag E19h1_DP62m_s0 --model results/phase_6_2/models/DP62m_s0 --trials docs/cross_effector_wm_6_2/TEST62.json \
      --decisions 48 --contact3 --collect 0 --restore 0 --units 8"""
import runpy, subprocess, sys
import types

sys.path.insert(0, "scripts/v61")
_run = subprocess.run


def run(cmd, *a, **k):
    return _run([("scripts/v62/q62dp.sh" if c == "scripts/v61/q61.sh" else c) for c in cmd], *a, **k)


shim = types.ModuleType("subprocess"); shim.__dict__.update(subprocess.__dict__); shim.run = run; sys.modules["subprocess"] = shim
runpy.run_path("scripts/v61/wscheck61.py", run_name="__main__")
