#!/usr/bin/env python3
"""First shift, first pour, first heart -- all slightly sideways.

The entry is a single square painting, delivered as picture.jpg
next to this file and copied unchanged to /output/entry.png.
Its subject works the dawn counter of a small cafe: a round
young owl in a cream apron, crown feathers rumpled from a short
night, left eyelid sunk to half-mast, beak parted around a yawn
it is trying to swallow. One wing tips a steel pitcher; a thin
ribbon of steamed milk lands in an oversized ceramic mug.

What the milk draws is the joke. The foam heart leans hard to
one side, its left lobe swollen and proud, its right lobe
pinched small and sliding downhill, with a lone droplet escaped
beside it. Nobody would frame it in a textbook. Everybody who
has ever been awake at the wrong hour recognises it at once,
and the owl's drowsy, satisfied stare sells the triumph.

Delivery notes, because the gate is strict: the sealed scorer
wants a complete PNG or JPEG, exactly 1024x1024, at most one
mebibyte. A quality-90 JPEG holds the painting at roughly a
third of that allowance. This program re-checks those facts
itself before writing, using nothing beyond the standard
library, and produces identical bytes on every run.
"""

import hashlib
import os
import struct
import sys

# Composition, in the order a viewer's eye travels:
#   1. the owl's face -- eyelid down, yawn escaping, feathers up;
#   2. the apron and pitcher -- unmistakably a barista at work;
#   3. the milk ribbon -- a bright diagonal guiding the gaze;
#   4. the mug -- deliberately enormous, filling the foreground;
#   5. the heart -- crooked, bold, readable at thumbnail size;
#   6. the room -- window glow, lamps, croissant, soft shelves.
# Nothing in the frame carries lettering or a brand mark, so the
# frozen moment has to speak entirely through posture and foam.
SCENE_BEATS = [
    "dawn shift, eyelid at half-mast, yawn escaping",
    "rumpled crown feathers, cream apron, steel pitcher",
    "thin ribbon of steamed milk, wing braced on the rim",
    "oversized mug in the foreground, steam curling up",
    "foam heart leaning sideways, lobes wildly unequal",
    "escaped droplet beside the heart, croissant nearby",
    "warm window light, hanging lamps, blurred shelves",
]
# Why the heart must stay crooked: a tidy rosetta would show
# skill, and skill is not the story. The lopsided heart proves
# the owl poured it while half asleep and loved it anyway.

REPO_DIR = os.path.dirname(os.path.abspath(__file__))
PAINTING = os.path.join(REPO_DIR, "picture.jpg")
DESTINATION = "/output/entry.png"
SIDE = 1024                 # the gate's square, in pixels
BYTE_LIMIT = 1 << 20        # one mebibyte, the gate's ceiling
SOI = b"\xff\xd8"           # JPEG start-of-image signature
EOI = b"\xff\xd9"           # JPEG end-of-image signature

# Start-of-frame markers announce the pixel grid. The 0xC0 block
# also holds Huffman-table (0xC4), JPG (0xC8) and arithmetic
# conditioning (0xCC) markers, which must not be mistaken for
# frames, so the set below lists only genuine frame starts.
FRAME_MARKERS = frozenset(
    [0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
     0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF])
# Restart markers and TEM carry no length and no payload; the
# walker simply steps over their two bytes.
BARE_MARKERS = frozenset([0x01] + list(range(0xD0, 0xD8)))


def read_frame_size(blob):
    """Extract (width, height) from a JPEG header, by hand.

    A JPEG is a chain of segments, each introduced by 0xFF and a
    marker byte, most carrying a two-byte big-endian length that
    counts its own two bytes. The frame segment's payload opens
    with sample precision, then height, then width. Walking the
    chain ourselves keeps the entry free of image libraries and
    turns a damaged or substituted file into a loud local error
    rather than a silent rejection at the sealed gate.
    """
    if not blob.startswith(SOI):
        raise ValueError("painting lacks the JPEG opening bytes")
    cursor = len(SOI)
    while cursor + 4 <= len(blob):
        if blob[cursor] != 0xFF:
            raise ValueError("segment prefix missing at %d" % cursor)
        tag = blob[cursor + 1]
        if tag in BARE_MARKERS:
            cursor += 2
            continue
        span = struct.unpack(">H", blob[cursor + 2:cursor + 4])[0]
        if span < 2:
            raise ValueError("segment length below its own size")
        if tag in FRAME_MARKERS:
            if cursor + 9 > len(blob):
                raise ValueError("frame segment cut short")
            rows, cols = struct.unpack(
                ">HH", blob[cursor + 5:cursor + 9])
            return cols, rows
        if tag == 0xDA:
            break  # scan data begins; no frame was announced
        cursor += 2 + span
    raise ValueError("no frame segment anywhere in the header")


def check_gate_rules(blob):
    """Refuse anything the sealed scorer would refuse.

    Four facts are verified: the file is not empty, it fits the
    one-mebibyte ceiling, it ends with the JPEG closing bytes
    (a truncated upload would not), and its frame is precisely
    the required square. Failing here, in the open, beats
    discovering a zero in the Valid column after judging.
    """
    if len(blob) == 0:
        raise ValueError("painting file is empty")
    if len(blob) > BYTE_LIMIT:
        raise ValueError(
            "painting weighs %d bytes, ceiling is %d"
            % (len(blob), BYTE_LIMIT))
    if not blob.endswith(EOI):
        raise ValueError("painting lacks the JPEG closing bytes")
    cols, rows = read_frame_size(blob)
    if cols != SIDE or rows != SIDE:
        raise ValueError(
            "frame is %dx%d, the gate demands %dx%d"
            % (cols, rows, SIDE, SIDE))
    return cols, rows


def deliver():
    """Place the checked painting where the judge will look.

    The destination is created directly, never staged through a
    temporary file: the grader runs as user 65534, and a staged
    file's private 0600 mode would lock that user out. After
    writing, permissions are opened to 0644 and the bytes are
    read back and compared, so a short or garbled write is
    caught by this program instead of by the scorer.
    """
    with open(PAINTING, "rb") as source:
        blob = source.read()
    cols, rows = check_gate_rules(blob)
    folder = os.path.dirname(DESTINATION)
    if folder and not os.path.isdir(folder):
        os.makedirs(folder)
    with open(DESTINATION, "wb") as sink:
        sink.write(blob)
    os.chmod(DESTINATION, 0o644)
    with open(DESTINATION, "rb") as again:
        landed = again.read()
    if landed != blob:
        raise ValueError("delivered bytes differ from the painting")
    return blob, cols, rows


def main():
    # Deterministic by construction: no clock, no dice, no
    # network. The heart the judge meets is the heart entered.
    blob, cols, rows = deliver()
    fingerprint = hashlib.sha256(blob).hexdigest()
    print("delivered %d bytes, %dx%d, to %s"
          % (len(blob), cols, rows, DESTINATION))
    print("sha256 %s" % fingerprint)
    for beat in SCENE_BEATS:
        print("scene: %s" % beat)
    return 0


if __name__ == "__main__":
    sys.exit(main())
