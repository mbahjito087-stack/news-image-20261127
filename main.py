#!/usr/bin/env python3
"""Write the 27 November 2026 news image to /output/entry.png.

The entry image is a JPEG held in this repository as asset.jpg. This
program only validates it and copies it byte-for-byte to the output
path the bounty reads, so both runs of the program produce exactly the
same bytes. It uses only the Python standard library and no network.
"""

import hashlib
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "asset.jpg")
DESTINATION = "/output/entry.png"
MAX_BYTES = 1024 * 1024
MAX_SIDE = 1024


def fail(message):
    print("error: " + message, file=sys.stderr)
    raise SystemExit(1)


def jpeg_dimensions(blob):
    """Return (width, height) from the first frame header of a JPEG."""
    if len(blob) < 4 or blob[0] != 0xFF or blob[1] != 0xD8:
        fail("asset.jpg is not a JPEG (missing SOI marker)")
    pos = 2
    while pos + 1 < len(blob):
        if blob[pos] != 0xFF:
            fail("asset.jpg has a corrupt JPEG segment at offset %d" % pos)
        marker = blob[pos + 1]
        if marker == 0xD9:
            break
        if marker == 0xDA:
            break
        if pos + 4 > len(blob):
            fail("asset.jpg ends inside a JPEG segment header")
        length = struct.unpack(">H", blob[pos + 2:pos + 4])[0]
        if length < 2 or pos + 2 + length > len(blob):
            fail("asset.jpg has a bad JPEG segment length")
        if marker in (0xC0, 0xC1, 0xC2):
            if length < 7:
                fail("asset.jpg has a truncated frame header")
            height = struct.unpack(">H", blob[pos + 5:pos + 7])[0]
            width = struct.unpack(">H", blob[pos + 7:pos + 9])[0]
            components = blob[pos + 9]
            if components not in (1, 3):
                fail("asset.jpg has %d colour components, expected 1 or 3"
                     % components)
            return width, height
        pos += 2 + length
    fail("asset.jpg has no JPEG frame header")


def main():
    with open(SOURCE, "rb") as handle:
        blob = handle.read()
    if len(blob) > MAX_BYTES:
        fail("asset.jpg is %d bytes, over the 1 MiB limit" % len(blob))
    if blob[-2:] != b"\xff\xd9":
        fail("asset.jpg is not a whole JPEG (missing EOI marker)")
    width, height = jpeg_dimensions(blob)
    if width < 1 or height < 1:
        fail("asset.jpg has an empty frame (%dx%d)" % (width, height))
    if width > MAX_SIDE or height > MAX_SIDE:
        fail("asset.jpg is %dx%d, over the 1024x1024 limit" % (width, height))
    digest = hashlib.sha256(blob).hexdigest()
    os.makedirs(os.path.dirname(DESTINATION), exist_ok=True)
    with open(DESTINATION, "wb") as handle:
        handle.write(blob)
    with open(DESTINATION, "rb") as handle:
        written = handle.read()
    if written != blob:
        fail("the copy at %s does not match asset.jpg" % DESTINATION)
    if hashlib.sha256(written).hexdigest() != digest:
        fail("the copy at %s failed its SHA-256 check" % DESTINATION)
    print("wrote %s (%dx%d, %d bytes, sha256 %s)"
          % (DESTINATION, width, height, len(blob), digest))


if __name__ == "__main__":
    main()
