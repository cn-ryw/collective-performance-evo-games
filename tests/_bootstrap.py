"""Bootstrap imports for test modules."""

from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LOCAL_LIB = ROOT / ".venv_lib"
SRC = ROOT / "src"

if LOCAL_LIB.exists() and str(LOCAL_LIB) not in sys.path:
    sys.path.insert(0, str(LOCAL_LIB))

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
