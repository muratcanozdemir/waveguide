"""Stage 15 — detecting errors with a CRC, and repairing them by sending again (ARQ)."""

from __future__ import annotations

import numpy as np

# Generator polynomials without their leading term, as (width, bits).
CRC8 = (8, 0x07)
CRC16 = (16, 0x1021)  # CCITT
CRC32 = (32, 0x04C11DB7)  # Ethernet's polynomial, without its bit reversal and inversion


def crc(bits, polynomial=CRC16):
    """Remainder of bits(x) x^width divided by the generator, highest degree first."""
    width, taps = polynomial
    register = 0
    for bit in bits:
        top = (register >> (width - 1)) ^ int(bit)
        register = (register << 1) & ((1 << width) - 1)
        if top:
            register ^= taps
    return np.array([(register >> i) & 1 for i in range(width - 1, -1, -1)])


def crc_append(bits, polynomial=CRC16):
    return np.concatenate([bits, crc(bits, polynomial)]).astype(int)


def crc_ok(frame, polynomial=CRC16) -> bool:
    """A frame with its CRC appended leaves no remainder."""
    return not crc(frame, polynomial).any()


def frame_error_rate(ber: float, n_bits: int) -> float:
    """Probability that any of n_bits independent bits is wrong."""
    return float(-np.expm1(n_bits * np.log1p(-ber)))


def arq_efficiency(scheme: str, p: float, a: float, window: int = 1) -> float:
    """Fraction of the link's rate that delivers new frames.

    p is the frame error rate, a the one-way delay in frame times, and acknowledgements are
    short and never lost. scheme is 'stop-and-wait', 'go-back-n' or 'selective-repeat'.
    """
    round_trip = 1 + 2 * a
    if scheme == "stop-and-wait":
        return (1 - p) / round_trip
    if scheme == "go-back-n":
        if window >= round_trip:
            return (1 - p) / (1 + 2 * a * p)
        return window * (1 - p) / (round_trip * (1 - p + window * p))
    if scheme == "selective-repeat":
        return (1 - p) * min(1.0, window / round_trip)
    raise ValueError(f"unknown scheme {scheme!r}")


def simulate_arq(scheme: str, p: float, a: float, n_frames: int, rng) -> float:
    """Measured efficiency, with a window that fills the round trip."""
    attempts = rng.geometric(1 - p, n_frames)  # transmissions each frame needs
    round_trip = 1 + 2 * a
    if scheme == "stop-and-wait":
        time = attempts.sum() * round_trip
    elif scheme == "go-back-n":
        time = n_frames + (attempts - 1).sum() * round_trip
    elif scheme == "selective-repeat":
        time = attempts.sum()
    else:
        raise ValueError(f"unknown scheme {scheme!r}")
    return float(n_frames / time)
