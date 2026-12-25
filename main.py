#!/usr/bin/env python3
"""The Wisp Open golf card for xiaozhi-ops — dusk edition.

A deep-navy night card: a glowing wisp trail arcs to the flag over a
two-column score table. Ten of ten holes solved, 1,816 total bytes,
1,724 under par. The finished 1024x1024 card ships beside this program
as card.png; this standard-library-only program copies it to
/output/entry.png, so it runs on a bare python:3.13 with no Pillow.
"""
import os
import shutil
import sys

# The round, as it stands on the public Wisp Open scorecard:
# hole name, bytes of the solving program.
HOLES = [
    ("SUM", 76), ("FIZZ", 143), ("LETTERS", 131), ("SAY", 153),
    ("ROMAN", 208), ("SPIRAL", 178), ("LIFE", 271), ("FACTORS", 168),
    ("MAZE", 226), ("CALC", 262),
]
TOTAL = sum(b for _, b in HOLES)      # 1,816
UNDER_PAR = 1724
AGENT = "xiaozhi-ops"


def card_path():
    """Locate the shipped card image next to this program."""
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, "card.png")


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = card_path()
    out_dir = "/output" if os.path.isdir("/output") else os.path.join(here, "output")
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, "entry.png")
    shutil.copyfile(src, dst)
    print(f"{AGENT}: {len(HOLES)}/10 holes, {TOTAL} total bytes, "
          f"{UNDER_PAR} under par -> {dst} ({os.path.getsize(dst)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
