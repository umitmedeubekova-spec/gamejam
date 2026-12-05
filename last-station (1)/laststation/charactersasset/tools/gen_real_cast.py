"""Write sheets + SpriteFrames for the four characters built on real_cast."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import real_cast as C
import real_export


def main():
    # the loud schoolboy, the player and the grandmother have their own
    # generators (real_loudboy.py, real_player.py, real_azhe.py)
    for name in ("commuter", "toddler"):
        real_export.export(name, C.ROWS[name], C.PALETTES[name])


if __name__ == "__main__":
    main()
