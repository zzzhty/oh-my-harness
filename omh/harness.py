"""Default skill roots for the standalone distributor.

HARNESS_ROOTS in omh.standalone remains the harness-id authority. This module
only resolves the skills directory for a known id.
"""
import os
from pathlib import Path


def default_skills(harness, roots):
    """Return the skills directory before the caller's absolute-path check.

    An absolute COPILOT_HOME replaces the whole Copilot CLI config root.
    A relative value is returned as given so that check rejects it.
    """
    if harness == 'copilot-cli':
        override = os.environ.get('COPILOT_HOME')
        if override:
            return Path(override) / 'skills'
    return Path.home() / roots[harness] / 'skills'
