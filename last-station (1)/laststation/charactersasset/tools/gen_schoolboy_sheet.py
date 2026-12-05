#!/usr/bin/env python3
"""Render the schoolboy sprite sheet + Godot SpriteFrames resource."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import boy_frames as F
import sheet_export as X
from boy_palette import PAL_B

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    problems = X.export("schoolboy", PAL_B, F.ROWS, ROOT)
    sys.exit(1 if problems else 0)
