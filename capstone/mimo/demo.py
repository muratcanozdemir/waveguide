"""What the MIMO page's Run button does: one picture over one antenna, and again over several.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

import numpy as np
from channel import rayleigh_taps
from ofdm.demo import ROWS_PER_PACKET, SIDE, grey, picture

from mimo.experiments import MULTIPATH, n0_for, through
from mimo.modem import Config, receive, transmit

ARRANGEMENTS = {  # title, mode, transmit antennas, receive antennas
    "receive": ("1 sends, 2 receive", "zf", 1, 2),
    "alamouti": ("Alamouti's code, 2 send, 1 receives", "alamouti", 2, 1),
    "alamouti2": ("Alamouti's code, 2 send, 2 receive", "alamouti", 2, 2),
    "mmse": ("2 streams at once, MMSE", "mmse", 2, 2),
    "zf": ("2 streams at once, zero forcing", "zf", 2, 2),
}


def _send(image, config: Config, ebn0_db: float, seed: int):
    """The picture as it arrives a few rows to a packet, each packet on a fresh channel."""
    rng = np.random.default_rng(seed)
    n0 = n0_for(ebn0_db, config)
    got, samples = [], 0
    for packet in image.reshape(SIDE // ROWS_PER_PACKET, -1):
        bits = np.unpackbits(packet)
        sent = transmit(bits, config)
        samples += sent.shape[1]
        taps = np.array([[rayleigh_taps(MULTIPATH, rng) for _ in range(config.tx)] for _ in range(config.rx)])
        got.append(receive(through(sent, taps, n0, rng), len(bits), config).bits)
    got = np.concatenate(got).astype(np.uint8)
    wrong = int(np.sum(got != np.unpackbits(image.ravel())))
    return np.packbits(got).reshape(image.shape), wrong, samples


def run(
    arrangement: str = "alamouti",
    ebn0_db: float = 8.0,
    bits_per_symbol: int = 2,
    coded: bool = True,
    seed: int = 1,
):
    title, mode, tx, rx = ARRANGEMENTS[arrangement]
    image = picture()
    images, facts, airtime = [grey("Sent", image)], [], []
    for label, config in (
        ("1 antenna each end", Config("zf", 1, 1, int(bits_per_symbol), bool(coded))),
        (title, Config(mode, tx, rx, int(bits_per_symbol), bool(coded))),
    ):
        arrived, wrong, samples = _send(image, config, ebn0_db, int(seed))
        images.append(grey(label, arrived))
        facts.append([f"Wrong bits, {label}", f"{wrong} of {8 * image.size}"])
        airtime.append(samples)
    facts.append(["Time on air, compared with 1 antenna", f"{airtime[1] / airtime[0]:.2f}"])
    return {"images": images, "facts": facts}
