"""Phase 6.2 test-route controller for Table IV selection runs: scripts/v61/wscheck61.py unchanged (trials, outputs, resume), except that each
trial job runs scripts/v62/q62sel.sh (entry `scripts/v62/sel62.py run`) instead of scripts/v61/q61.sh. Trial lists come from sel62.py
(score-trials / joint-trials / exec-trials); the support kind travels in the trial's suite field "<label>@<support>"."""
import runpy, subprocess, sys
import types

sys.path.insert(0, "scripts/v61")
_run = subprocess.run


def run(cmd, *a, **k):
    return _run([("scripts/v62/q62sel.sh" if c == "scripts/v61/q61.sh" else c) for c in cmd], *a, **k)


shim = types.ModuleType("subprocess"); shim.__dict__.update(subprocess.__dict__); shim.run = run; sys.modules["subprocess"] = shim
runpy.run_path("scripts/v61/wscheck61.py", run_name="__main__")
