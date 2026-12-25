"""Test pictures drawn for the purpose, and a PNG writer to keep what is received."""

from __future__ import annotations

import struct
import zlib

import numpy as np


def card(width: int = 160, height: int = 120):
    """Sky, sun, hills, sea and a row of colour bars, as RGB."""
    y, x = np.mgrid[:height, :width]
    u, v = x / width, y / height
    picture = np.stack([60 + 150 * v, 110 + 130 * v, 230 - 20 * v], axis=-1)
    picture[np.hypot(x - 0.75 * width, y - 0.22 * height) < 0.11 * height] = (255, 214, 60)
    picture[v > 0.62 - 0.16 * np.sin(3.1 * u + 0.4) ** 2] = (46, 122, 62)
    picture[v > 0.68] = (28, 90, 150)
    picture[(v > 0.68) & ((y // 3 + x // 11) % 5 == 0)] = (90, 160, 205)
    bars = np.array(
        [
            [255] * 3,
            [255, 255, 0],
            [0, 255, 255],
            [0, 255, 0],
            [255, 0, 255],
            [255, 0, 0],
            [0, 0, 255],
            [0] * 3,
        ]
    )
    bottom = v >= 0.86
    picture[bottom] = bars[(8 * u[bottom]).astype(int)]
    return picture.astype(np.uint8)


def png(pixels) -> bytes:
    """A grey (two dimensions) or RGB (three) picture as a PNG file."""
    pixels = np.asarray(pixels, np.uint8)
    height, width = pixels.shape[:2]
    colour = 2 if pixels.ndim == 3 else 0
    rows = b"".join(b"\0" + row.tobytes() for row in pixels)

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    header = struct.pack(">IIBBBBB", width, height, 8, colour, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(rows, 9))
        + chunk(b"IEND", b"")
    )
