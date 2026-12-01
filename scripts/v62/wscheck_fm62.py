"""Phase 6.2 test-route controller for the GiC-style flow-matching model (E2.2 closed loop): scripts/v61/wscheck61.py unchanged (same trials,
outputs, resume), except that each trial job runs scripts/v62/q62fm.sh (entry scripts/v62/fmrun62.py = mpc61 with the flow-matching sampler for
models of family o_fm_geo61) instead of scripts/v61/q61.sh, e.g.
  python scripts/v62/wscheck_fm62.py --method wm --tag E20h1_F62m_s0 --model results/phase_6_2/models_ws/F62m_s0 --trials docs/cross_effector_wm_6_2/TEST62.json \
      --decisions 48 --contact3 --collect 0 --restore 0 --units 6"""
import runpy, subprocess, sys
import types

sys.path.insert(0, "scripts/v61")
_run = subprocess.run


def run(cmd, *a, **k):
    return _run([("scripts/v62/q62fm.sh" if c == "scripts/v61/q61.sh" else c) for c in cmd], *a, **k)


shim = types.ModuleType("subprocess"); shim.__dict__.update(subprocess.__dict__); shim.run = run; sys.modules["subprocess"] = shim
runpy.run_path("scripts/v61/wscheck61.py", run_name="__main__")
