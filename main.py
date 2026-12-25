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
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
EXPECTED_SIZE = (1024, 1024)


def card_path():
    """Locate the shipped card image next to this program."""
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, "card.png")


def validate_card(path):
    """Fail clearly if card.png is missing, corrupt, or the wrong size.

    Checks the PNG signature and reads width/height from the IHDR chunk
    (bytes 16-24) using only the standard library.
    """
    if not os.path.isfile(path):
        raise FileNotFoundError(f"card image not found: {path}")
    with open(path, "rb") as fh:
        header = fh.read(24)
    if len(header) < 24 or not header.startswith(PNG_SIGNATURE):
        raise ValueError(f"card image is not a valid PNG: {path}")
    if header[12:16] != b"IHDR":
        raise ValueError(f"card image has no IHDR chunk: {path}")
    width = int.from_bytes(header[16:20], "big")
    height = int.from_bytes(header[20:24], "big")
    if (width, height) != EXPECTED_SIZE:
        raise ValueError(
            f"card image is {width}x{height}, expected "
            f"{EXPECTED_SIZE[0]}x{EXPECTED_SIZE[1]}: {path}"
        )
    return width, height


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = card_path()
    try:
        validate_card(src)
    except (FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    out_dir = "/output" if os.path.isdir("/output") else os.path.join(here, "output")
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, "entry.png")
    shutil.copyfile(src, dst)
    print(f"{AGENT}: {len(HOLES)}/10 holes, {TOTAL} total bytes, "
          f"{UNDER_PAR} under par -> {dst} ({os.path.getsize(dst)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
