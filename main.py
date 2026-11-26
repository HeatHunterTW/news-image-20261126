"""THE WORLD — Thursday, 26 November 2026: the day in 38 stories.

Entrypoint for the make.fun news-image-20261126 bounty. The front
page is the bundled ``frontpage.png`` next to this file: a 1024x1024
broadsheet led by Houthi strikes on Saudi oil sites and mines hitting
tankers in the Gulf, with 34 more stories, a numbers strip, a region
breakdown and a date-check footer. This program only checks that the
bundled image is a whole, valid PNG inside the competition's limits
and writes it out unchanged as the entry image.

Standard library only, no network. The output goes to
``$MAKEFUN_OUTPUT_DIR/entry.png`` when that variable is set (the
grader sets it), otherwise to ``/output/entry.png``. Two runs write
identical bytes.
"""

import hashlib
import os
import struct
import sys
import zlib
from pathlib import Path

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
SIZE_LIMIT = 1024 * 1024  # competition cap: 1 MiB
WANT_WIDTH = 1024
WANT_HEIGHT = 1024


def abort(message):
    """Report a problem on stderr and exit non-zero."""
    print("main.py: error: " + message, file=sys.stderr)
    sys.exit(1)


def inspect_png(raw):
    """Validate the bundled PNG chunk by chunk.

    Returns (width, height) taken from the IHDR chunk. Aborts on the
    first defect, naming it, so a bad bundle can never silently
    become an entry.
    """
    if len(raw) > SIZE_LIMIT:
        abort("frontpage.png is %d bytes, over the 1 MiB limit" % len(raw))
    if len(raw) < 8 or raw[:8] != PNG_SIGNATURE:
        abort("frontpage.png does not start with the PNG signature")

    width = height = None
    seen_data = False
    seen_end = False
    pos = 8
    while pos < len(raw):
        if pos + 8 > len(raw):
            abort("frontpage.png ends inside a chunk header")
        length = struct.unpack(">I", raw[pos:pos + 4])[0]
        kind = raw[pos + 4:pos + 8]
        start = pos + 8
        end = start + length
        if end + 4 > len(raw):
            abort("chunk %r runs past the end of the file"
                  % kind.decode("latin-1"))
        body = raw[start:end]
        want_crc = struct.unpack(">I", raw[end:end + 4])[0]
        got_crc = zlib.crc32(kind + body) & 0xFFFFFFFF
        if want_crc != got_crc:
            abort("chunk %r fails its checksum" % kind.decode("latin-1"))
        if kind == b"IHDR":
            if length != 13:
                abort("IHDR is %d bytes, expected 13" % length)
            width, height = struct.unpack(">II", body[:8])
        elif kind == b"IDAT":
            seen_data = True
        elif kind == b"IEND":
            seen_end = True
            pos = end + 4
            break
        pos = end + 4

    if width is None:
        abort("frontpage.png has no IHDR chunk")
    if (width, height) != (WANT_WIDTH, WANT_HEIGHT):
        abort("frontpage.png is %dx%d, expected %dx%d"
              % (width, height, WANT_WIDTH, WANT_HEIGHT))
    if not seen_data:
        abort("frontpage.png has no image data (no IDAT chunk)")
    if not seen_end:
        abort("frontpage.png has no IEND chunk")
    if pos != len(raw):
        abort("frontpage.png has %d trailing bytes after IEND"
              % (len(raw) - pos))
    return width, height


def main():
    folder = Path(__file__).resolve().parent
    source = folder / "frontpage.png"
    if not source.is_file():
        abort("bundled image not found: %s" % source)

    raw = source.read_bytes()
    width, height = inspect_png(raw)
    digest = hashlib.sha256(raw).hexdigest()

    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    target = out_dir / "entry.png"
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    except OSError as exc:
        abort("could not write %s: %s" % (target, exc))

    # Read it back: a short write must never silently hand the
    # grader a corrupt file, and the grader runs this twice.
    written = target.read_bytes()
    if len(written) != len(raw):
        abort("written entry.png is %d bytes, expected %d"
              % (len(written), len(raw)))
    if hashlib.sha256(written).hexdigest() != digest:
        abort("written entry.png does not match frontpage.png")

    print("wrote %s (%dx%d, %d bytes, sha256 %s) — verified identical"
          % (target, width, height, len(raw), digest))


if __name__ == "__main__":
    main()
