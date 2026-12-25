"""Default skill roots for the standalone distributor.

HARNESS_ROOTS in omh.standalone remains the harness-id authority. This module
only resolves the skills directory for a known id.
"""

import os
from pathlib import Path

CONFIG_ROOT_ENV = {"copilot": "COPILOT_HOME", "pi": "PI_CODING_AGENT_DIR", "opencode": "OPENCODE_CONFIG_DIR"}


def default_skills(harness, roots):
    """Resolve the complete config root. The caller validates absolute paths."""
    variable = CONFIG_ROOT_ENV.get(harness)
    override = os.environ.get(variable) if variable else None
    if harness == "opencode" and not override and os.environ.get("XDG_CONFIG_HOME"):
        root = Path(os.environ["XDG_CONFIG_HOME"]) / "opencode"
    else:
        root = Path(override) if override else Path.home() / roots[harness]
    return root / "skills"
