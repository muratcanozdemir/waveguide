"""What the OFDM page's Run button does: send a picture through the modem.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

import base64

import numpy as np
from channel import awgn, carrier_offset, exponential_profile, rayleigh_taps

from ofdm.experiments import n0_for
from ofdm.modem import Config, N, receive, transmit

SIDE = 64
ROWS_PER_PACKET = 4
SAMPLE_RATE = 20e6  # at which the frame has 802.11a's timing
ECHOES = {"none": (1.0,), "short": exponential_profile(4, 1.0), "long": exponential_profile(12, 6.0)}


def picture():
    """A SIDE x SIDE grey picture: a mast on a hill, sending rings."""
    y, x = np.mgrid[0:SIDE, 0:SIDE]
    radius = np.hypot(x - 32, y - 20)
    image = 60 + 2 * y
    image[(np.abs(radius % 9 - 4) < 1.2) & (radius > 7) & (radius < 30)] = 250
    image[(np.abs(x - 32) <= (y - 18) // 7) & (y >= 18)] = 20
    image[radius < 3.5] = 255
    image[y > 52 + ((x - 32) / 9) ** 2] = 35
    return image.astype(np.uint8)


def _grey(title, image):
    return {
        "title": title,
        "width": image.shape[1],
        "height": image.shape[0],
        "pixels": base64.b64encode(image.tobytes()).decode("ascii"),
    }


def run(
    ebn0_db: float = 18.0,
    bits_per_symbol: int = 4,
    coded: bool = True,
    echoes: str = "short",
    prefix: int = 16,
    offset: float = 0.3,
    seed: int = 1,
):
    """Send the picture a few rows to a packet, all packets through one fading channel."""
    rng = np.random.default_rng(int(seed))
    config = Config(int(bits_per_symbol), bool(coded), cp=int(prefix), advance=min(3, int(prefix)))
    powers = np.asarray(ECHOES[echoes])
    taps = rayleigh_taps(powers, rng) if len(powers) > 1 else np.ones(1, complex)
    n0 = n0_for(ebn0_db, config)

    image = picture()
    got_bits, symbols, samples = [], [], 0
    for packet in image.reshape(SIDE // ROWS_PER_PACKET, -1):
        bits = np.unpackbits(packet)
        sent = transmit(bits, config)
        samples += len(sent)
        through = np.concatenate([np.zeros(40), np.convolve(sent, taps), np.zeros(N)])
        received = receive(awgn(carrier_offset(through, offset / N), n0, rng), len(bits), config)
        got_bits.append(received.bits)
        symbols.append(received.symbols.ravel())

    got = np.concatenate(got_bits).astype(np.uint8)
    wrong = int(np.sum(got != np.unpackbits(image.ravel())))
    arrived = np.packbits(got).reshape(image.shape)
    cloud = np.concatenate(symbols)
    cloud = cloud[:: max(len(cloud) // 800, 1)]
    return {
        "images": [_grey("Sent", image), _grey("Received", arrived)],
        "points": {
            "title": "Symbols after equalising",
            "data": np.round(np.c_[cloud.real, cloud.imag], 3).tolist(),
            "ideal": np.round(np.c_[config.points.real, config.points.imag], 3).tolist(),
        },
        "facts": [
            ["Wrong bits", f"{wrong} of {got.size}"],
            ["Bit error rate", f"{wrong / got.size:.1e}" if wrong else "none"],
            ["Time on air at 20 MHz", f"{1000 * samples / SAMPLE_RATE:.2f} ms"],
        ],
    }
