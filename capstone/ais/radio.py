"""GMSK at 9600 bit/s: from frames to samples, and from samples back to frames."""

from __future__ import annotations

import itertools
import re

import numpy as np

from ais import message

BAUD = 9600
PER_BIT = 5
RATE = BAUD * PER_BIT  # samples a second that the receiver works at
DEVIATION = BAUD / 4  # Hz either side of the carrier
SPAN = 5  # bits that are matched at once
LONG = RATE * 14 // 100  # samples: a burst longer than any one message
PIECE, STEP = RATE // 20, RATE // 50
_BETWEEN_FLAGS = re.compile(f"(?={message.FLAG}(.{{56,1200}}?){message.FLAG})")


def _gaussian(per_bit: int, bt: float = 0.4):
    t = np.arange(-2 * per_bit, 2 * per_bit + 1) / per_bit
    pulse = np.exp(-2 * (np.pi * bt * t) ** 2 / np.log(2))
    return pulse / pulse.sum()


def modulate(bits: str, per_bit: int = PER_BIT) -> np.ndarray:
    """NRZI: the level changes for a 0 and stays for a 1; then Gaussian-smoothed FSK."""
    levels = 1 - 2 * (np.cumsum([b == "0" for b in bits]) % 2)
    wave = np.convolve(np.repeat(levels, per_bit), _gaussian(per_bit), mode="same")
    return np.exp(2j * np.pi * DEVIATION / (BAUD * per_bit) * np.cumsum(wave))


def lowpass(cutoff: float, rate: float, taps: int):
    t = np.arange(taps) - (taps - 1) / 2
    h = np.sinc(2 * cutoff / rate * t) * np.hamming(taps)
    return h / h.sum()


def narrow(samples, step: int = 1, cutoff: float = 7000, rate: float = RATE, block: int = 1 << 18):
    """Keep the channel, and every step-th sample of it."""
    h = lowpass(cutoff, rate, 24 * step + 1).astype(np.complex64)
    padded = np.concatenate([np.zeros(len(h) // 2), samples, np.zeros(len(h) // 2)]).astype(np.complex64)
    windows = np.lib.stride_tricks.sliding_window_view(padded, len(h))[::step]
    return np.concatenate([windows[i : i + block] @ h for i in range(0, len(windows), block)])


# ANCHOR: bursts
def bursts(samples, factor: float = 4.0):
    """Stretches that are stronger than the noise between them: (start, end)."""
    window = 8 * PER_BIT
    if len(samples) < window:
        return []
    total = np.concatenate([[0], np.cumsum(np.abs(samples) ** 2)])
    power = (total[window:] - total[:-window]) / window
    floor = np.percentile(power, 20)  # the channel is quiet most of the time
    strong = np.flatnonzero(np.diff(np.concatenate([[False], power > factor * floor, [False]])))
    spans = []
    for start, end in strong.reshape(-1, 2):
        start, end = max(start - window, 0), end + 2 * window
        if spans and start <= spans[-1][1]:
            spans[-1][1] = end
        else:
            spans.append([start, end])
    return [(a, b) for a, b in spans if b - a > 100 * PER_BIT]


# ANCHOR_END: bursts


# ANCHOR: templates
def _templates(span: int):
    """What span bits look like on the air, for every way the levels around them can go.

    Returns the middle level of each, and its samples. The Gaussian smoothing spreads each bit
    into its neighbours, so one more on each side shapes the ends.
    """
    levels = np.array(list(itertools.product((-1, 1), repeat=span + 2)))
    waves = []
    for pattern in levels:
        wave = np.convolve(np.repeat(pattern, PER_BIT), _gaussian(PER_BIT), mode="same")
        turning = np.exp(2j * np.pi * DEVIATION / RATE * np.cumsum(wave))
        waves.append(turning[PER_BIT : PER_BIT * (span + 1)])
    return levels[:, 1 + span // 2], np.array(waves)


_MIDDLE, _WAVES = _templates(SPAN)
# ANCHOR_END: templates


# ANCHOR: demodulate
def _read(high, found: list):
    """Add the frames in a run of levels, one sample each. Every place in a bit is tried."""
    for phase in range(PER_BIT):
        seen = high[phase::PER_BIT]
        bits = "".join("1" if same else "0" for same in seen[1:] == seen[:-1])
        for between in _BETWEEN_FLAGS.finditer(bits):
            payload = message.unframe(between.group(1))
            # Of the many tries, one in 65,000 that is wrong passes the check by chance. Types
            # run from 1 to 27, which catches most of those.
            if payload is not None and 1 <= payload[0] >> 2 <= 27 and payload not in found:
                found.append(payload)


def frames(burst) -> list[bytes]:
    """The payloads in one burst that pass their check, found two ways.

    A carrier that is off turns the samples at a steady rate, which shows in the average
    frequency since ones and zeros balance. The simple way takes the frequency at each sample as
    high or low against that. The better way takes the rate out and compares each stretch of
    five bits with all the ways five bits can sound, whatever its phase: the better of the best
    match with the middle level high and the best with it low says what the middle bit was.
    The second hears weaker ships, and the first still reads some that the second does not.
    Where in a bit to look is not known, so every place is tried: the check says which was right.
    """
    if len(burst) < PER_BIT * SPAN:
        return []
    frequency = np.angle(burst[1:] * burst[:-1].conj())
    centre = np.median(frequency)
    middle = (frequency.max() + frequency.min()) / 2
    found: list[bytes] = []
    smooth = np.convolve(frequency, np.ones(3) / 3, mode="same")
    for offset in (centre, middle):
        _read(smooth > offset, found)
    for offset in (centre, middle, centre + 0.02, centre - 0.02):
        level = burst * np.exp(-1j * offset * np.arange(len(burst)))
        windows = np.lib.stride_tricks.sliding_window_view(level, PER_BIT * SPAN)
        match = np.abs(windows @ _WAVES.conj().T)
        _read(match[:, _MIDDLE > 0].max(axis=1) > match[:, _MIDDLE < 0].max(axis=1), found)
    return found


# ANCHOR_END: demodulate


# ANCHOR: receive
def receive(samples) -> list[tuple[float, bytes]]:
    """(seconds, payload) of each frame in samples at 48,000 a second, already filtered.

    Messages that overlap or follow closely make one long burst, whose average frequency is
    nobody's. Such a burst is also read in short overlapping pieces, one of which holds each
    message with little else.
    """
    found = []
    for start, end in bursts(samples):
        spans = [(start, end)]
        if end - start > LONG:
            spans += [(at, min(at + PIECE, end)) for at in range(start, end - STEP, STEP)]
        heard = set()
        for a, b in spans:
            for payload in frames(samples[a:b]):
                if payload not in heard:
                    heard.add(payload)
                    found.append((a / RATE, payload))
    return found


# ANCHOR_END: receive
