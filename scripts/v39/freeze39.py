"""Phase 3.9 freeze (PLAN_39 §5e): writes `ours39` into CONTROLLERS_39.json as an exact copy of the chosen DEV39 configuration (never changed
afterwards) and prints the LOCKED39 job lines for it.
  python scripts/v39/freeze39.py <base controller> "<short name>" "<reason>" > <jobs file>"""
import copy, json, os, subprocess, sys
from pathlib import Path

D = Path("docs/cross_effector_wm_3_9")


def main():
    base, short, why = sys.argv[1], sys.argv[2], sys.argv[3]; f = D / "CONTROLLERS_39.json"; C = json.loads(f.read_text())
    assert "ours39" not in C, "ours39 is already frozen"
    o = copy.deepcopy(C[base]); o["short"] = short; o["frozen_from"] = base
    o["desc"] = f"FROZEN Phase 3.9 controller (PLAN_39 §5e): identical to {base}. {why} Original description of {base}: {C[base]['desc']}"
    C["ours39"] = o; tmp = f.with_suffix(".tmp"); tmp.write_text(json.dumps(C, indent=1)); os.replace(tmp, f)
    print(subprocess.run([sys.executable, "scripts/v39/jobs39.py", "--set", "locked39", "--ctrls", "ours39", "--chunk", "3"], capture_output=True, text=True, check=True).stdout, end="")


if __name__ == "__main__":
    main()
