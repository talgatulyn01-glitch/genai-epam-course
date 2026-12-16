"""Evidence-level evaluation harness for syllabus-rag (see REPORT.md)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:  # allow `python evaluation/run_eval.py` from the repo root
    sys.path.insert(0, str(ROOT))

from syllabus_rag import console as _console  # noqa: E402

_console.init()
