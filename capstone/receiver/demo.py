"""What the receiver page's Run button does: one typed message through the whole chain.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

import numpy as np

from receiver.link import RUN_IN, Impairments, impair, points_of, receive, transmit

MAX_BYTES = 200


def _scatter(title, symbols, points):
    return {
        "title": title,
        "data": [[round(float(z.real), 3), round(float(z.imag), 3)] for z in symbols],
        "ideal": [[float(z.real), float(z.imag)] for z in points],
    }


def run(
    message: str = "Hello from a software-defined radio!",
    bits_per_symbol: int = 2,
    esn0_db: float = 20.0,
    cfo_percent: float = 2.0,
    clock_ppm: float = 50.0,
    delay: float = 0.4,
    echo: float = 0.0,
    timing: bool = True,
    carrier: bool = True,
    equaliser: bool = True,
    seed: int = 1,
    code: str = "1/2",
):
    code = None if code == "none" else code
    sent = message.encode()[:MAX_BYTES]
    bits_per_symbol = int(bits_per_symbol)
    how = Impairments(esn0_db, cfo_percent / 100, delay=delay, clock_ppm=clock_ppm, echo=echo)
    samples = impair(transmit(sent, bits_per_symbol, code), how, np.random.default_rng(int(seed)))
    got = receive(samples, len(sent), bits_per_symbol, timing, carrier, equaliser, code)

    points = points_of(bits_per_symbol)
    wrong = sum(a != b for a, b in zip(sent, got.data, strict=True))
    return {
        "points": [
            _scatter("From the matched filter", got.raw, points),
            _scatter("After the whole receiver", got.symbols, points),
        ],
        "lines": [
            {
                "title": "Sampling offset the timing loop chose, samples",
                "series": [{"name": "offset", "data": [round(float(v), 3) for v in got.offsets[RUN_IN:]]}],
            },
            {
                "title": "Carrier phase left for the loop to remove, radians",
                "series": [{"name": "phase", "data": [round(float(v), 3) for v in got.phases]}],
            },
        ],
        "facts": [
            ["Received", got.data.decode(errors="replace")],
            ["Checksum", "correct" if got.ok else f"failed, with {wrong} of {len(sent)} bytes wrong"],
            ["Carrier offset found", f"{100 * got.cfo:.2f} % of the symbol rate"],
            ["Preamble match", f"{got.match:.2f}"],
            ["Error vector magnitude", f"{100 * got.evm:.0f} %"],
        ],
    }
