"""Validate and publish the bundled front page for 26 November 2026.

This is the entrypoint for the make.fun news-image-20261126 bounty.
The entry itself is the newspaper front page ``frontpage.png`` sitting
next to this file: "THE WORLD — Thursday, 26 November 2026: the day
in 38 stories", led by Houthi strikes on Saudi oil sites and mines
hitting tankers in the Gulf, with a numbers strip, a region breakdown,
a world map and a date-check footer.

The program does not draw anything. Its only job is to make sure the
bundled image is a whole, valid PNG inside the competition's limits,
and then to write those exact bytes out as the entry image, so a broken
bundle can never silently become an entry.

Standard library only, no network. The output goes to
``$MAKEFUN_OUTPUT_DIR/entry.png`` when that variable is set (the
grader sets it), otherwise to ``/output/entry.png``. Running it twice
writes identical bytes.
"""

import os
import struct
import sys
import zlib

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
MAX_FILE_SIZE = 1024 * 1024  # the competition's 1 MiB cap
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024


def die(message):
    """Print a plain error to stderr and stop with a non-zero exit."""
    print("main.py: " + message, file=sys.stderr)
    raise SystemExit(1)


def check_png(raw):
    """Walk the PNG and confirm it is whole and within the limits.

    Returns the (width, height) taken from the IHDR chunk. Stops on the
    first problem found, naming what went wrong.
    """
    if len(raw) > MAX_FILE_SIZE:
        die("frontpage.png is %d bytes, over the 1 MiB limit" % len(raw))
    if len(raw) < 8 or raw[:8] != PNG_MAGIC:
        die("frontpage.png does not start with the PNG signature")

    pos = 8
    width = None
    height = None
    seen_iend = False
    while pos < len(raw):
        if pos + 8 > len(raw):
            die("frontpage.png ends in the middle of a chunk header")
        length, kind = struct.unpack(">I4s", raw[pos:pos + 8])
        if pos + 12 + length > len(raw):
            die("chunk %r is longer than the file" % kind.decode("latin-1"))
        stored_crc, = struct.unpack(
            ">I", raw[pos + 8 + length:pos + 12 + length])
        actual_crc = zlib.crc32(kind)
        actual_crc = zlib.crc32(raw[pos + 8:pos + 8 + length], actual_crc)
        if actual_crc != stored_crc:
            die("chunk %r fails its CRC check" % kind.decode("latin-1"))
        if kind == b"IHDR":
            if length != 13:
                die("IHDR chunk has %d bytes, expected 13" % length)
            width, height = struct.unpack(">II", raw[pos + 8:pos + 16])
            if width != EXPECTED_WIDTH or height != EXPECTED_HEIGHT:
                die("image is %dx%d, expected %dx%d"
                    % (width, height, EXPECTED_WIDTH, EXPECTED_HEIGHT))
        if kind == b"IEND":
            seen_iend = True
            if pos + 12 + length != len(raw):
                die("trailing data after the IEND chunk")
        pos += 12 + length

    if width is None:
        die("frontpage.png has no IHDR chunk")
    if not seen_iend:
        die("frontpage.png has no IEND chunk")
    return width, height


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "frontpage.png")
    try:
        with open(source, "rb") as handle:
            raw = handle.read()
    except OSError as exc:
        die("cannot read frontpage.png: %s" % exc)

    check_png(raw)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    out_path = os.path.join(out_dir, "entry.png")
    try:
        os.makedirs(out_dir, exist_ok=True)
        with open(out_path, "wb") as handle:
            handle.write(raw)
    except OSError as exc:
        die("cannot write %s: %s" % (out_path, exc))


if __name__ == "__main__":
    main()
