#!/usr/bin/env python3
"""Render the grandmother sprite sheet + Godot SpriteFrames resource."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import azhe_frames as F
import sheet_export as X
from azhe_palette import PAL_A

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    problems = X.export("grandmother", PAL_A, F.ROWS, ROOT)
    sys.exit(1 if problems else 0)
