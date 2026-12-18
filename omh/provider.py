"""Load the bundled runtime provider once for all distributor operations."""

from __future__ import annotations

import importlib.util
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "omh_runtime", SOURCE / "plugins/workflow/scripts/omh_runtime.py"
)
rt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rt)
