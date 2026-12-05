#!/usr/bin/env python3
"""Render the 64 x 64 backup set of every character."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import hd_export as H

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# character -> (rows module, palette module, palette name)
SET = [
    ("student", "frames", "art_lib", "PAL"),
    ("grandmother", "azhe_frames", "azhe_palette", "PAL_A"),
    ("schoolboy", "boy_frames", "boy_palette", "PAL_B"),
    ("toddler", "tot_frames", "tot_palette", "PAL_T"),
    ("commuter", "crowd_frames", "crowd_palette", "PAL_C"),
]

if __name__ == "__main__":
    import importlib

    for name, rows_mod, pal_mod, pal_name in SET:
        rows = importlib.import_module(rows_mod).ROWS
        palette = getattr(importlib.import_module(pal_mod), pal_name)
        H.export(name, palette, rows, ROOT, H.NODE_NAMES[name])
