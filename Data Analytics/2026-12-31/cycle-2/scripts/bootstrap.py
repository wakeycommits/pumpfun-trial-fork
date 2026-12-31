"""Wire cycle 2 to cycle 1's frozen modules, and nothing else.

Cycle 2 reuses `common.py` and `probes.py` verbatim from cycle 1 rather than
copying them. Copies drift; a shared module cannot. The cycle-1 folder is
treated as read-only from here -- if a fix is needed it goes into cycle 1 and
gets its own commit, so the diff between cycles stays meaningful.

Importing this module has one job: make `common`, `probes` and `stream`
importable, then hand them back.
"""
from __future__ import annotations

import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_DATE_DIR = _HERE.parents[1]              # .../2026-12-31
_CYCLE1_SCRIPTS = _DATE_DIR / "scripts"   # .../2026-12-31/scripts

for _p in (str(_HERE), str(_CYCLE1_SCRIPTS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import common as C      # noqa: E402
import probes as P      # noqa: E402
import stream as S      # noqa: E402

CYCLE1_SCRIPTS = _CYCLE1_SCRIPTS

__all__ = ["C", "P", "S", "CYCLE1_SCRIPTS"]
