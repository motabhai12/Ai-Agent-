"""Kirana Store Backend Entrypoint."""

import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from services.kirana_service import KiranaEngine

__all__ = ["KiranaEngine"]
