"""The satellites' codes, a simulated antenna signal and the search for satellites in it.

Samples are complex baseband at two per chip, scaled so that the noise has unit power.
A signal of carrier to noise density C/N0 then has power (C/N0) / SAMPLE_RATE.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from stage11_digital_modulation.signals import complex_noise

CHIPS = 1023
CHIP_RATE = 1.023e6  # chips per second, so a code lasts 1 ms
PER_CHIP = 2
BLOCK = CHIPS * PER_CHIP  # samples in a millisecond
SAMPLE_RATE = CHIP_RATE * PER_CHIP
SPREAD = 5000  # Hz, the largest Doppler shift searched
CROSS_DB = 13  # a peak this far under the strongest may be only its likeness to another code
# The two stages of the second register that each satellite adds together (IS-GPS-200).
_TAPS = (
    "2,6 3,7 4,8 5,9 1,9 2,10 1,8 2,9 3,10 2,3 3,4 5,6 6,7 7,8 8,9 9,10 "
    "1,4 2,5 3,6 4,7 5,8 6,9 1,3 4,6 5,7 6,8 7,9 8,10 1,6 2,7 3,8 4,9"
)
TAPS = {prn: tuple(map(int, pair.split(","))) for prn, pair in enumerate(_TAPS.split(), 1)}
SATELLITES = tuple(TAPS)


# ANCHOR: code
@lru_cache
def ca_code(prn: int):
    """The 1023 chips (0 or 1) of a satellite's coarse/acquisition code, a Gold code.

    Two ten-stage shift registers run side by side. The satellite's number says which two
    stages of the second are added to the first's output.
    """
    g1, g2 = [1] * 10, [1] * 10
    a, b = TAPS[prn]
    chips = np.empty(CHIPS, dtype=int)
    for i in range(CHIPS):
        chips[i] = g1[9] ^ g2[a - 1] ^ g2[b - 1]
        g1 = [g1[2] ^ g1[9], *g1[:9]]
        g2 = [g2[1] ^ g2[2] ^ g2[5] ^ g2[7] ^ g2[8] ^ g2[9], *g2[:9]]
    return chips


# ANCHOR_END: code


def sampled_code(prn: int):
    """One millisecond of the code as samples of +-1."""
    return np.repeat(1.0 - 2 * ca_code(prn), PER_CHIP)


@dataclass(frozen=True)
class Satellite:
    prn: int
    cn0: float  # carrier to noise density, dB-Hz
    doppler: float  # Hz
    delay: int  # where in a millisecond its code starts, samples


def sky(count: int, cn0: float, rng):
    """Some satellites in view, with strengths a few decibels about cn0."""
    return [
        Satellite(
            int(prn),
            float(cn0 + rng.uniform(-3, 3)),
            float(rng.uniform(-SPREAD, SPREAD)),
            int(rng.integers(BLOCK)),
        )
        for prn in sorted(rng.choice(SATELLITES, count, replace=False))
    ]


# ANCHOR: antenna
def antenna(satellites, milliseconds: int, rng):
    """What the receiver samples: every satellite at once, under noise much stronger than any."""
    n = np.arange(milliseconds * BLOCK)
    total = complex_noise(len(n), 1.0, rng)
    for s in satellites:
        amplitude = np.sqrt(10 ** (s.cn0 / 10) / SAMPLE_RATE)
        code = sampled_code(s.prn)[(n - s.delay) % BLOCK]
        # The navigation message: 50 bits a second, each 20 codes long.
        edge = int(rng.integers(20))
        bits = rng.choice([-1, 1], milliseconds // 20 + 2)
        data = bits[(n // BLOCK + edge) // 20]
        turn = 2 * np.pi * (s.doppler / SAMPLE_RATE * n + rng.uniform())
        total += amplitude * code * data * np.exp(1j * turn)
    return total


# ANCHOR_END: antenna


def threshold(looks: int, cells: int, false_alarm: float = 0.01) -> float:
    """What noise alone exceeds, in units of its mean in one look, with this probability.

    A cell of noise, summed over looks, is a gamma variable. false_alarm is for the whole
    grid of cells searched for one satellite.
    """
    low, high = 0.0, 100.0 + 4 * looks
    for _ in range(60):
        x = (low + high) / 2
        term, total = 1.0, 1.0
        for i in range(1, looks):
            term *= x / i
            total += term
        if np.exp(-x) * total * cells > false_alarm:
            low = x
        else:
            high = x
    return high


@dataclass
class Search:
    prn: int
    found: bool
    doppler: float  # Hz
    delay: int  # samples
    score: float  # the peak over the threshold
    power: float  # the peak's power above the grid's mean
    grid: np.ndarray  # summed power for each Doppler and delay


# ANCHOR: acquire
def acquire(
    samples,
    coherent: int = 1,
    looks: int = 10,
    satellites=SATELLITES,
    spread=SPREAD,
    false_alarm: float = 0.01,
):
    """Search each satellite over every Doppler shift and code delay.

    coherent milliseconds are added with their phase, and looks of those are added as powers.
    The first coherent * looks milliseconds of samples are used.
    """
    used = coherent * looks * BLOCK
    r = np.asarray(samples[:used], dtype=complex)
    if len(r) < used:
        raise ValueError(f"need {coherent * looks} ms of samples")
    # A longer sum needs the carrier closer: the bins are half its resolution apart.
    step = 500 / coherent
    dopplers = np.arange(-spread, spread + step, step)
    t = np.arange(used) / SAMPLE_RATE
    spectra = np.empty((len(dopplers), looks, BLOCK), complex)
    for i, doppler in enumerate(dopplers):
        wiped = r * np.exp(-2j * np.pi * doppler * t)
        # The code repeats each millisecond, so milliseconds can be added before correlating.
        spectra[i] = np.fft.fft(wiped.reshape(looks, coherent, BLOCK).sum(axis=1))

    found = []
    for prn in satellites:
        # One FFT and its inverse correlate with all the delays at once.
        correlation = np.fft.ifft(spectra * np.fft.fft(sampled_code(prn)).conj())
        grid = np.sum(np.abs(correlation) ** 2, axis=1)
        row, delay = np.unravel_index(np.argmax(grid), grid.shape)
        noise = np.mean(grid) / looks
        score = float(grid[row, delay] / noise / threshold(looks, grid.size, false_alarm))
        power = float(grid[row, delay] - np.mean(grid))
        found.append(Search(prn, score > 1, float(dopplers[row]), int(delay), score, power, grid))
    # The codes are not quite orthogonal: a strong satellite also answers to other codes, up
    # to 14 dB down once Doppler shifts differ. Believe nothing that weak beside the strongest.
    floor = max((s.power for s in found if s.found), default=0.0) * 10 ** (-CROSS_DB / 10)
    for s in found:
        s.found = s.found and s.power > floor
    return found


# ANCHOR_END: acquire


# ANCHOR: real
def excise(samples, over: float = 4.0, width: int = 2001):
    """Cut out of the spectrum the lines that stand far above their neighbourhood.

    A satellite is spread flat over 2 MHz, far below the noise, so a narrow peak is always
    someone else: a clock or a transmitter near the antenna.
    """
    spectrum = np.fft.fft(samples)
    magnitude = np.abs(spectrum)
    middles = np.arange(0, len(magnitude), width) + width / 2
    medians = [np.median(magnitude[i : i + width]) for i in range(0, len(magnitude), width)]
    level = np.interp(np.arange(len(magnitude)), middles, medians)
    spectrum[magnitude > over * level] = 0
    return np.fft.ifft(spectrum)


def contrast(search: Search) -> float:
    """The peak over the highest cell more than two chips from its delay.

    Unlike the threshold, this assumes nothing about what the noise is like.
    """
    row, delay = np.unravel_index(np.argmax(search.grid), search.grid.shape)
    others = search.grid.copy()
    others[:, (delay + np.arange(-2 * PER_CHIP, 2 * PER_CHIP + 1)) % BLOCK] = 0
    return float(search.grid[row, delay] / others.max())


# ANCHOR_END: real


# ANCHOR: cancel
def remove(samples, prn: int, doppler: float, delay: int, step: float):
    """Take a found satellite out of the samples.

    Its code and place are known. Its frequency is found more closely, within step of
    doppler, and then its strength and phase are measured afresh in every millisecond, which
    also takes care of the message's bits.
    """
    blocks = len(samples) // BLOCK
    r = np.asarray(samples[: blocks * BLOCK], dtype=complex).reshape(blocks, BLOCK)
    code = sampled_code(prn)[(np.arange(BLOCK) - delay) % BLOCK]
    t = np.arange(blocks * BLOCK).reshape(blocks, BLOCK) / SAMPLE_RATE

    def fit(frequency):
        wave = code * np.exp(2j * np.pi * frequency * t)
        return wave, np.sum(r * wave.conj(), axis=1) / BLOCK

    for width in (step, step / 8, step / 64):
        tries = doppler + width * np.arange(-4, 5) / 4
        doppler = tries[np.argmax([np.sum(np.abs(fit(f)[1]) ** 2) for f in tries])]
    wave, strength = fit(doppler)
    return (r - strength[:, None] * wave).ravel()


def acquire_in_turn(samples, coherent: int = 1, looks: int = 10, satellites=SATELLITES, spread=SPREAD):
    """Search, take out what was found, and search what is left, until nothing new turns up.

    A weak satellite that a strong one's likenesses hid, or that the rule against them threw
    away, is then searched for in samples that no longer hold the strong one.
    """
    r = np.asarray(samples[: coherent * looks * BLOCK], dtype=complex)
    results = {s.prn: s for s in acquire(r, coherent, looks, satellites, spread)}
    new = [s for s in results.values() if s.found]
    # After a removal no likeness rule hides what noise alone puts up: ask more of each
    # search, so that one run in a hundred adds a satellite that is not there.
    each = 0.01 / len(satellites)
    while new:
        for s in sorted(new, key=lambda s: -s.power):
            r = remove(r, s.prn, s.doppler, s.delay, 500 / coherent)
        rest = [prn for prn in satellites if not results[prn].found]
        if not rest:
            break
        again = acquire(r, coherent, looks, rest, spread, each)
        new = [s for s in again if s.found]
        results.update({s.prn: s for s in new})
    return [results[prn] for prn in satellites]


# ANCHOR_END: cancel
