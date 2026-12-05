#!/usr/bin/env python3
"""Render the student sprite sheet + Godot SpriteFrames resource."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from art_lib import PAL
import frames as F
import sheet_export as X

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    problems = X.export("student", PAL, F.ROWS, ROOT, airborne=("victory_exit",))
    sys.exit(1 if problems else 0)
