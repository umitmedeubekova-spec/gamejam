#!/usr/bin/env python3
"""Render the 24-row 64 x 64 realistic crowd commuter sheet."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import crowd_base_frames as F
import real_export
from crowd_base_palette import PAL

# the shared real_actor.gd controller expects these names; the walk_side row
# already exists, only the front idle and the mirrored walk need aliases
ALIASES = {
    "idle": "idle_front",
    "walk_side_left": "walk_side",
}

if __name__ == "__main__":
    real_export.export("crowd", F.ROWS, PAL, aliases=ALIASES)
