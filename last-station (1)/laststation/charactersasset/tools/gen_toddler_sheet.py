#!/usr/bin/env python3
"""Render the toddler sprite sheet + Godot SpriteFrames resource."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import sheet_export as X
import tot_frames as F
from tot_palette import PAL_T

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# sitting on the invisible bench: his boots never reach the floor
AIRBORNE = ("sit_down", "sit_front_idle", "sit_side_idle", "sit_cry_loud",
            "sit_sleep")

if __name__ == "__main__":
    problems = X.export("toddler", PAL_T, F.ROWS, ROOT, airborne=AIRBORNE)
    sys.exit(1 if problems else 0)
