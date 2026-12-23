"""The pulses on the air, and the search for messages in the samples.

A message is a preamble of four pulses and then one bit every microsecond, sent as a pulse in
the first half of the microsecond for a 1 and in the second for a 0. The radio takes four
samples a microsecond.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np
from channel import awgn

from adsb.message import BITS, remainder

PER_US = 4
SAMPLE_RATE = PER_US * 1_000_000
CHIP = PER_US // 2  # samples in half a microsecond
PULSES = (0, 2, 7, 9)  # where the preamble's pulses are, in half microseconds
PREAMBLE = 16  # its length, in half microseconds
LENGTH = (PREAMBLE + 2 * BITS) * CHIP  # samples of a whole message
_FINE = 8  # steps within a sample, for messages that start between samples


# ANCHOR: pulses
def pulses(bits):
    """The envelope of one message, one value per half microsecond."""
    chips = np.zeros(PREAMBLE + 2 * len(bits))
    chips[list(PULSES)] = 1
    chips[PREAMBLE::2] = bits
    chips[PREAMBLE + 1 :: 2] = 1 - np.asarray(bits)
    return chips


def on_air(messages, samples: int, snr_db: float, rng):
    """What the radio samples: each (bits, start) with its own phase and offset, and noise.

    start is in samples and need not be whole. snr_db is a pulse's power over the noise's.
    """
    total = np.zeros(samples, complex)
    for bits, start in messages:
        fine = np.repeat(pulses(bits), CHIP * _FINE)
        fine = np.pad(fine, (int(round(start * _FINE)) % _FINE, _FINE))
        envelope = fine[: len(fine) // _FINE * _FINE].reshape(-1, _FINE).mean(axis=1)
        first = int(round(start * _FINE)) // _FINE
        n = np.arange(len(envelope))
        # Every transponder has its own frequency, within a few hundred kilohertz.
        turn = 2 * np.pi * (rng.uniform(-200e3, 200e3) / SAMPLE_RATE * n + rng.uniform())
        stop = min(first + len(envelope), samples)
        total[first:stop] += (envelope * np.exp(1j * turn))[: stop - first]
    return awgn(total, 10 ** (-snr_db / 10), rng)


# ANCHOR_END: pulses


@lru_cache
def _syndromes():
    """For each bit, what a message with only that bit wrong leaves as remainder."""
    return {remainder([int(i == k) for i in range(BITS)]): k for k in range(BITS)}


@lru_cache
def _checks():
    """The same as a matrix, to check many messages at once."""
    table = sorted(_syndromes().items(), key=lambda item: item[1])
    return np.array([[s >> i & 1 for i in range(24)] for s, _ in table])


# ANCHOR: receive
def candidates(magnitude):
    """Samples where a preamble may start: every pulse well above the gaps between."""
    chips = np.convolve(magnitude, np.ones(CHIP), "valid")
    count = len(magnitude) - LENGTH + 1
    window = np.stack([chips[k * CHIP : k * CHIP + count] for k in range(PREAMBLE)])
    high = window[list(PULSES)]
    low = window[[k for k in range(PREAMBLE) if k not in PULSES]].mean(axis=0)
    return np.flatnonzero((high.mean(axis=0) > 2 * low) & (high.min(axis=0) > low))


def receive(samples, correct: bool = True):
    """Every message found, as (start, bits, repaired).

    Only the magnitude is used, so neither phase nor frequency matters. A message is kept if
    its check bits agree, or, with correct, if one wrong bit would explain why they do not.
    """
    magnitude = np.abs(samples)
    if len(magnitude) < LENGTH:
        return []
    starts = candidates(magnitude)
    if len(starts) == 0:
        return []
    chips = np.convolve(magnitude, np.ones(CHIP), "valid")
    first = starts[:, None] + (PREAMBLE + 2 * np.arange(BITS)) * CHIP
    one, zero = chips[first], chips[first + CHIP]
    bits = (one > zero).astype(int)
    # How clearly the halves differ, to choose among starts that all decode.
    clarity = np.abs(one - zero).sum(axis=1)
    left = (bits @ _checks()) % 2 @ (1 << np.arange(24))

    found = []
    for i in np.argsort(-clarity):
        message, repaired = bits[i], False
        if left[i]:
            wrong = _syndromes().get(int(left[i])) if correct else None
            if wrong is None:
                continue
            message, repaired = message.copy(), True
            message[wrong] ^= 1
        # Extended squitters only, and each place in time once.
        if message[:5].tolist() != [1, 0, 0, 0, 1]:
            continue
        if any(abs(starts[i] - start) < LENGTH // 2 for start, _, _ in found):
            continue
        found.append((int(starts[i]), message, repaired))
    return sorted(found, key=lambda item: item[0])


# ANCHOR_END: receive
