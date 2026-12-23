"""From the base station: every user on an orthogonal code, through echoes, to one phone.

A chip is one step of the spreading code; a symbol lasts SF chips. Delays are whole chips.
The base station adds a pilot, known to all, on code 0, and scrambles the sum with a long
random sequence.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from stage09_propagation.signals import fading_process
from stage11_digital_modulation.signals import complex_noise
from stage17_mimo_cellular.signals import walsh_codes

SF = 64  # chips in a symbol
CHIP_RATE = 3.84e6  # chips a second, as in 3G
PILOT_SHARE = 0.2  # of the transmitted power
WINDOW = 33  # symbols over which a channel estimate is averaged
SEARCH = 32  # chips of delay the receiver looks through
PATHS = {"one": {0: 1.0}, "two": {0: 0.6, 5: 0.4}, "four": {0: 0.4, 3: 0.3, 9: 0.2, 17: 0.1}}


def qpsk(bits):
    pairs = 1 - 2 * np.asarray(bits).reshape(-1, 2)
    return (pairs[:, 0] + 1j * pairs[:, 1]) / np.sqrt(2)


def bits_of(symbols):
    return (np.stack([symbols.real, symbols.imag], axis=1) < 0).astype(int).ravel()


def scrambling(length: int, seed: int):
    """A sequence of +-1 +-j that both ends know."""
    signs = np.random.default_rng(seed).choice([-1.0, 1.0], (2, length))
    return (signs[0] + 1j * signs[1]) / np.sqrt(2)


# ANCHOR: spread
def transmit(data, code):
    """data is users x symbols. The pilot takes code 0 and user u code u + 1."""
    users, symbols = data.shape
    walsh = walsh_codes(SF)
    chips = np.sqrt(PILOT_SHARE) * np.tile(walsh[0], symbols).astype(complex)
    for u in range(users):
        chips += np.sqrt((1 - PILOT_SHARE) / users) * (data[u][:, None] * walsh[u + 1]).ravel()
    return chips * code


# ANCHOR_END: spread


def channel(x, paths: dict, doppler_hz: float, rng):
    """Each path delayed by its chips and faded on its own."""
    t = np.arange(len(x) + max(paths))
    out = np.zeros(len(t), complex)
    for delay, power in paths.items():
        gain = fading_process(t[delay : delay + len(x)], doppler_hz / CHIP_RATE, rng)
        out[delay : delay + len(x)] += np.sqrt(power) * gain * x
    return out


def despread(received, code, delay: int, walsh_row, symbols: int):
    """Line up with one path, take off the scrambling and add up each symbol against a code."""
    aligned = received[delay : delay + symbols * SF] * np.conj(code[: symbols * SF])
    return aligned.reshape(symbols, SF) @ walsh_row / SF


# ANCHOR: search
def search(received, code, fingers: int, symbols: int):
    """The delays at which the pilot comes through most strongly, strongest first.

    Powers are added over symbols, so the phase of each path does not matter. Delays under a
    third of the strongest are taken for noise.
    """
    pilot = walsh_codes(SF)[0]
    profile = np.array(
        [np.mean(np.abs(despread(received, code, d, pilot, symbols)) ** 2) for d in range(SEARCH)]
    )
    floor = np.median(profile)
    order = np.argsort(profile)[::-1][:fingers]
    threshold = floor + (profile.max() - floor) / 8
    return [int(d) for d in order if profile[d] >= threshold], profile


# ANCHOR_END: search


# ANCHOR: rake
def rake(received, code, delays, user: int, symbols: int):
    """One finger for each path: despread, weigh by the path's conjugate gain, and add.

    Each finger learns its gain from the pilot, averaged over neighbouring symbols. The
    weighting turns every path to the same phase and trusts the strong ones most: maximal
    ratio combining.
    """
    walsh = walsh_codes(SF)
    smooth = np.ones(WINDOW) / WINDOW
    scale = np.convolve(np.ones(symbols), smooth, "same")  # fewer symbols at the two ends
    total = np.zeros(symbols, complex)
    power = np.zeros(symbols)
    for delay in delays:
        pilot = despread(received, code, delay, walsh[0], symbols)
        gain = np.convolve(pilot, smooth, "same") / scale / np.sqrt(PILOT_SHARE)
        total += np.conj(gain) * despread(received, code, delay, walsh[user + 1], symbols)
        power += np.abs(gain) ** 2
    return total / np.maximum(power, 1e-12)


# ANCHOR_END: rake


@dataclass
class Downlink:
    errors: float  # fraction of bits wrong
    symbols: np.ndarray  # what the combiner put out
    delays: list  # where the fingers sat
    profile: np.ndarray  # pilot power against delay


def downlink(
    users: int = 8,
    fingers: int = 4,
    paths: str = "four",
    ebn0_db: float = 10.0,
    doppler_hz: float = 10.0,
    symbols: int = 1200,
    seed: int = 1,
) -> Downlink:
    """ebn0_db is at the phone, averaged over the fading, for one user's share of the power."""
    if not 1 <= users < SF:
        raise ValueError(f"there are codes for 1 to {SF - 1} users")
    rng = np.random.default_rng(seed)
    bits = rng.integers(0, 2, (users, 2 * symbols))
    data = np.stack([qpsk(b) for b in bits])
    code = scrambling(symbols * SF, seed + 1)
    faded = channel(transmit(data, code), PATHS[paths], doppler_hz, rng)
    faded = np.concatenate([faded, np.zeros(SEARCH)])
    # A symbol's energy over the chips of one user, divided among two bits.
    n0 = SF * (1 - PILOT_SHARE) / users / 2 / 10 ** (ebn0_db / 10)
    received = faded + complex_noise(len(faded), n0, rng)
    delays, profile = search(received, code, fingers, symbols)
    out = rake(received, code, delays, 0, symbols)
    scale = np.sqrt((1 - PILOT_SHARE) / users)
    return Downlink(float(np.mean(bits_of(out) != bits[0])), out / scale, delays, profile)
