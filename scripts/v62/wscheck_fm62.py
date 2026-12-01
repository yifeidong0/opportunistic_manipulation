"""Phase 6.2 test-route controller for flow-matching outcome models (fmrun62): scripts/v61/wscheck61.py unchanged (same trials, outputs, resume, --extra), except that
each trial job runs scripts/v62/q62fm.sh (entry scripts/v62/h2_62.py) instead of scripts/v61/q61.sh. Pass the H = 2 flags with --extra, e.g.
  python scripts/v62/wscheck62.py --method wm --tag E16h2_O62m_s0 --model results/phase_6_2/models/O62m_s0 --trials docs/cross_effector_wm_6_2/TEST62.json \
      --decisions 48 --contact3 --collect 0 --restore 0 --units 8 --extra "--horizon 2 --beam 3 --n2 12 --k2 4 --gamma 0.9" """
import runpy, subprocess, sys
import types

sys.path.insert(0, "scripts/v61")
_run = subprocess.run


def run(cmd, *a, **k):
    return _run([("scripts/v62/q62fm.sh" if c == "scripts/v61/q61.sh" else c) for c in cmd], *a, **k)


shim = types.ModuleType("subprocess"); shim.__dict__.update(subprocess.__dict__); shim.run = run; sys.modules["subprocess"] = shim
runpy.run_path("scripts/v61/wscheck61.py", run_name="__main__")
