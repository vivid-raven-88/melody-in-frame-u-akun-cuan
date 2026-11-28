#!/usr/bin/env python3
"""Deliver the finished melody card to the grader's output folder.

The picture itself is finished beforehand and travels with this repository
as entry.png. All this program does is confirm that the picture is a real
PNG of the size the competition expects, then leave a checked copy at
/output/entry.png. It depends only on the Python standard library, so it
runs in a bare grading image with no extra packages, fonts, or network.
"""

import hashlib
import os
import shutil
import struct
import sys
import zlib

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
WANTED_WIDTH = 1024
WANTED_HEIGHT = 1024
BYTE_LIMIT = 1024 * 1024
BLOCK = 65536


class EntryProblem(Exception):
    """Something is wrong with the entry picture or the destination."""


def png_dimensions(path):
    """Read the width and height out of a PNG file's IHDR chunk."""
    with open(path, "rb") as handle:
        prefix = handle.read(33)
    if len(prefix) < 33:
        raise EntryProblem("entry.png is too short to hold a PNG header")
    if prefix[:8] != PNG_MAGIC:
        raise EntryProblem("entry.png does not begin with the PNG signature")
    if prefix[12:16] != b"IHDR":
        raise EntryProblem("the first chunk of entry.png is not IHDR")
    stored_crc = struct.unpack(">I", prefix[29:33])[0]
    if zlib.crc32(prefix[12:29]) & 0xFFFFFFFF != stored_crc:
        raise EntryProblem("the IHDR chunk of entry.png fails its CRC check")
    width, height = struct.unpack(">II", prefix[16:24])
    return width, height


def digest(path):
    """Return the hex SHA-256 of a file, read in blocks."""
    hasher = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(BLOCK), b""):
            hasher.update(block)
    return hasher.hexdigest()


def deliver():
    """Check entry.png and place a verified copy at /output/entry.png."""
    folder = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(folder, "entry.png")
    target_folder = "/output"
    target = os.path.join(target_folder, "entry.png")

    if not os.path.isfile(source):
        raise EntryProblem("entry.png is missing beside main.py")

    size = os.path.getsize(source)
    if size > BYTE_LIMIT:
        raise EntryProblem(
            "entry.png is %d bytes, above the %d byte limit" % (size, BYTE_LIMIT)
        )

    width, height = png_dimensions(source)
    if width != WANTED_WIDTH or height != WANTED_HEIGHT:
        raise EntryProblem(
            "entry.png is %d by %d, but the gate wants %d by %d"
            % (width, height, WANTED_WIDTH, WANTED_HEIGHT)
        )

    source_hash = digest(source)

    os.makedirs(target_folder, exist_ok=True)
    shutil.copyfile(source, target)

    if os.path.getsize(target) != size or digest(target) != source_hash:
        raise EntryProblem("the copy at /output/entry.png differs from the source")

    print(
        "entry.png -> /output/entry.png | %d bytes | sha256 %s | %dx%d"
        % (size, source_hash, width, height)
    )
    return 0


def main():
    try:
        return deliver()
    except EntryProblem as trouble:
        print("error: %s" % trouble, file=sys.stderr)
        return 1
    except OSError as trouble:
        print("error: %s" % trouble, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
