#!/usr/bin/env python3
"""Brewed to Perfection: A Sleepy Owl Barista's First Latte Art.

One square picture, 1024 by 1024: a tiny owl on the morning shift
it was never built for. One eye half-shut, the other barely open,
head feathers sticking up every which way, beak open in a small
yawn, it pours steamed milk from a metal pitcher into a ceramic
mug nearly as big as itself. The latte art it produces is a heart
that has clearly had the same night the owl has: one lobe huge and
puffy, the other tiny, squished and drooping, the whole thing
tilted sideways with a stray milk blob beside it. The owl looks
down at it with sleepy pride. First try. Nailed it, sort of.

The picture ships beside this program as ``picture.jpg``. This
program copies it, byte for byte, to ``/output/entry.png`` -- the
gate accepts a whole PNG or JPEG of at most 1 MiB at exactly
1024 by 1024 pixels, and a quality-90 JPEG keeps every ruffled
feather and the crooked heart crisp at about a third of that
budget, where a lossless PNG of the same painting would burst it.

Pure standard library, no network, no clock, no randomness: every
run writes exactly the same bytes, so a re-grade sees the picture
that was entered. The grader runs as user 65534, so the output is
written directly to its final path (never through a tempfile,
whose 0600 mode the grader could not read) and chmodded 0644.
"""

import hashlib
import os
import struct
import sys

# What the picture shows, kept with the code that enters it: the
# half-shut eye and the yawn say the owl should be asleep; the
# apron and the pitcher say it is on shift anyway; the huge mug
# and its lopsided, sideways heart are the payoff, big enough to
# read at thumbnail size. No text, no logos, no known characters
# -- the gag needs no caption.
PICTURE_NOTES = (
    "tiny sleepy owl barista, one eye half-shut, mid-yawn",
    "ruffled head feathers sticking up, cream cafe apron",
    "one wing pouring steamed milk from a metal pitcher,",
    "the other braced on the rim of a giant ceramic mug",
    "latte heart lopsided: one lobe huge, one tiny and drooping,",
    "tilted sideways with a stray milk blob beside it",
    "cozy morning cafe, croissant on a plate, warm window light,",
    "hanging lamps, blurred menu board with no readable text",
)
# The comedy is in the mismatch: the owl is concentrating with
# everything it has, and everything it has is about half awake.
# A perfect heart would be a worse picture; the crooked one is
# the whole story of a first shift told in foam.

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE_PATH = os.path.join(HERE, "picture.jpg")
OUTPUT_PATH = "/output/entry.png"
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1024 * 1024  # the gate's 1 MiB cap

# JPEG markers that carry frame dimensions (start-of-frame family,
# excluding the DHT/JPG/DAC markers that share the 0xC0 block).
SOF_MARKERS = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
               0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
# Markers with no length field and no payload.
STANDALONE_MARKERS = {0x01} | set(range(0xD0, 0xD9))


def jpeg_dimensions(data):
    """Return (width, height) parsed from a JPEG byte string.

    Walks the marker segments after the SOI marker until a
    start-of-frame segment, whose payload is precision (1 byte),
    height (2 bytes, big-endian) and width (2 bytes). Raises
    ValueError on anything that is not a well-formed JPEG header,
    so a truncated or swapped picture fails loudly here instead
    of silently at the gate.
    """
    if len(data) < 4 or data[0] != 0xFF or data[1] != 0xD8:
        raise ValueError("picture is not a JPEG (missing SOI marker)")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError("corrupt JPEG: expected marker at %d" % pos)
        marker = data[pos + 1]
        if marker in STANDALONE_MARKERS:
            pos += 2
            continue
        (segment_length,) = struct.unpack(">H", data[pos + 2:pos + 4])
        if segment_length < 2:
            raise ValueError("corrupt JPEG: bad segment length")
        if marker in SOF_MARKERS:
            if pos + 9 > len(data):
                raise ValueError("truncated JPEG frame header")
            (height, width) = struct.unpack(
                ">HH", data[pos + 5:pos + 9])
            return width, height
        if marker == 0xDA:  # start of scan: no frame header found
            break
        pos += 2 + segment_length
    raise ValueError("no JPEG frame header found")


def validate(data):
    """Hold the picture to the gate before anything is written.

    A whole JPEG (SOI at the front, EOI at the back), exactly
    1024 by 1024 pixels, and no more than 1 MiB. Checking here
    means a damaged copy or a careless future edit fails the run
    in the open rather than entering a picture the gate rejects.
    """
    if not data:
        raise ValueError("picture is empty")
    if len(data) > MAX_BYTES:
        raise ValueError(
            "picture is %d bytes, over the 1 MiB cap" % len(data))
    if data[-2:] != b"\xff\xd9":
        raise ValueError("picture is not whole (missing EOI marker)")
    width, height = jpeg_dimensions(data)
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise ValueError(
            "picture is %dx%d, gate wants %dx%d"
            % (width, height, EXPECTED_WIDTH, EXPECTED_HEIGHT))
    return width, height


def write_entry(source_path, output_path):
    """Copy the validated picture to the output, world-readable.

    Written directly to the final path and chmodded 0644: the
    grader runs as user 65534 and must be able to read what this
    program leaves behind. The copy is then read back and compared
    byte for byte, so a short write cannot pass unnoticed.
    """
    with open(source_path, "rb") as handle:
        data = handle.read()
    width, height = validate(data)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "wb") as handle:
        handle.write(data)
    os.chmod(output_path, 0o644)
    with open(output_path, "rb") as handle:
        written = handle.read()
    if written != data:
        raise ValueError("output copy differs from the source picture")
    return data, width, height


def main():
    # One picture, one copy, no choices left to chance: the same
    # bytes go out on every run, so the crooked heart the judge
    # sees is the crooked heart that was entered.
    data, width, height = write_entry(SOURCE_PATH, OUTPUT_PATH)
    digest = hashlib.sha256(data).hexdigest()
    print("wrote %d bytes (%dx%d JPEG) to %s"
          % (len(data), width, height, OUTPUT_PATH))
    print("sha256: %s" % digest)
    print("notes: %s" % "; ".join(PICTURE_NOTES))
    return 0


if __name__ == "__main__":
    sys.exit(main())
