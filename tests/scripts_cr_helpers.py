"""Test helper: expose annotation_from() from the run_teacher_import script."""
import importlib.util
from pathlib import Path

_p = Path(__file__).resolve().parents[1] / "scripts" / "contact_redistribution" / "run_teacher_import.py"
_spec = importlib.util.spec_from_file_location("run_teacher_import", _p)
_m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_m)
annotation_from = _m.annotation_from
