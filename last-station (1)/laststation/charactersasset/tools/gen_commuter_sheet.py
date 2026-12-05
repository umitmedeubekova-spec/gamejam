#!/usr/bin/env python3
"""Render the commuter sprite sheet + Godot SpriteFrames resource."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import crowd_frames as F
import sheet_export as X
from crowd_palette import PAL_C

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    problems = X.export("commuter", PAL_C, F.ROWS, ROOT)
    sys.exit(1 if problems else 0)
