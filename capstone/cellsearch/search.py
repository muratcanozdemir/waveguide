"""Finding cells: the primary signal, the secondary one, the pilots and the message."""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np

from cellsearch import message
from cellsearch.block import (
    PERIOD,
    PREFIX,
    RATE,
    SIGNAL,
    SIZE,
    SPACING,
    SUBCARRIERS,
    SYMBOL,
    Cell,
    grid,
    pilot_values,
    places,
    samples_to_grid,
    symbols_to_samples,
)
from cellsearch.sequences import all_sss, pss

OFFSETS = np.arange(-2, 2.5, 0.5) * SPACING  # carrier errors tried, Hz
THRESHOLD = 20.0  # of the primary signal's peak over the energy under it; noise alone reaches 18
DELAYS = np.arange(-6, 13)  # samples around a block's start that a cancelled channel may use


@lru_cache
def primary_waveform(n_id2: int):
    values = np.zeros((1, SUBCARRIERS), complex)
    values[0, SIGNAL] = pss(n_id2)
    out = symbols_to_samples(values)
    return out / np.linalg.norm(out)


@dataclass
class Peak:
    n_id2: int
    start: int  # of the block, samples
    offset: float  # carrier, Hz, to the nearest half subcarrier
    height: float  # over the noise's average


# ANCHOR: primary
def primary_search(samples, most: int = 4, offsets=OFFSETS):
    """Slide the three primary signals along the samples, at each carrier error.

    Each sum is compared with the energy under it, so that the height does not depend on the
    signal's level. Returns the peaks, highest first, and the best height at every position.
    """
    n = len(samples)
    t = np.arange(n) / RATE
    energy = np.concatenate([[0], np.cumsum(np.abs(samples) ** 2)])
    energy = (energy[SYMBOL:] - energy[:-SYMBOL]) / SYMBOL + 1e-30
    size = 1 << int(np.ceil(np.log2(n + SYMBOL)))
    references = [np.conj(np.fft.fft(primary_waveform(k), size)) for k in range(3)]
    best = np.zeros(n - SYMBOL + 1)
    which = np.zeros((2, len(best)), int)
    for j, offset in enumerate(offsets):
        spectrum = np.fft.fft(samples * np.exp(-2j * np.pi * offset * t), size)
        for k, reference in enumerate(references):
            height = np.abs(np.fft.ifft(spectrum * reference)[: len(best)]) ** 2 / energy
            higher = height > best
            best[higher] = height[higher]
            which[0, higher], which[1, higher] = k, j
    peaks, left = [], best.copy()
    while len(peaks) < most:
        at = int(np.argmax(left))
        if left[at] < THRESHOLD:
            break
        peaks.append(Peak(int(which[0, at]), at, float(offsets[which[1, at]]), float(best[at])))
        left[max(at - SYMBOL, 0) : at + SYMBOL] = 0
    return peaks, best


# ANCHOR_END: primary


# ANCHOR: fraction
def fine_offset(samples, start: int, coarse: float) -> float:
    """Each prefix repeats the symbol's end, SIZE samples later: the phase between the two is
    the carrier's error, provided the coarse value is within half a subcarrier of it.
    """
    total = 0j
    for symbol in range(4):
        head = start + symbol * SYMBOL
        a, b = samples[head : head + PREFIX], samples[head + SIZE : head + SIZE + PREFIX]
        total += np.vdot(a, b)
    total *= np.exp(-2j * np.pi * coarse / SPACING)
    return coarse + float(np.angle(total)) / (2 * np.pi) * SPACING


# ANCHOR_END: fraction


# ANCHOR: secondary
def secondary_search(values, n_id2: int):
    """Which of 336 secondary signals, using the primary one to know the channel.

    values is the block's grid. Returns N_ID1 and how far it stands above the next.
    """
    seen = values[0, SIGNAL] * pss(n_id2)
    # The channel changes little over a few subcarriers.
    channel = np.convolve(seen, np.ones(9) / 9, mode="same")
    scores = all_sss(n_id2) @ np.real(values[2, SIGNAL] * np.conj(channel))
    order = np.argsort(scores)
    return int(order[-1]), float(scores[order[-1]] / (np.abs(scores[order[-2]]) + 1e-30))


# ANCHOR_END: secondary


def interpolate(values, identity: int, index: int):
    """The channel at every subcarrier of every symbol, from the pilots, and the noise."""
    _, pilots = places(identity)
    seen = values[pilots] * np.conj(pilot_values(identity, index))
    channel = np.zeros((4, SUBCARRIERS), complex)
    scatter, count = 0.0, 0
    k = np.arange(SUBCARRIERS)
    for symbol in (1, 2, 3):
        here = pilots[0] == symbol
        x, y = pilots[1][here], seen[here]
        # Smooth over five pilots, without reaching across symbol 2's gap in the middle.
        smooth = np.array([y[np.abs(x - at) <= 8].mean() for at in x])
        scatter += float(np.sum(np.abs(y - smooth) ** 2))
        count += len(y)
        channel[symbol] = np.interp(k, x, smooth.real) + 1j * np.interp(k, x, smooth.imag)
    return channel, scatter / count


# ANCHOR: broadcast
def read_broadcast(values, identity: int, size: int = 8):
    """Find the block's index from the pilots, then decode. Returns (index, Mib or None,
    the equalised symbols).
    """
    data, pilots = places(identity)

    def fit(index):
        seen = values[pilots] * np.conj(pilot_values(identity, index))
        # Neighbouring pilots agree when the index is right, and are random when not.
        return float(np.real(np.sum(seen[1:] * np.conj(seen[:-1]))))

    index = max(range(8), key=fit)
    channel, noise = interpolate(values, identity, index)
    gains, got = channel[data], values[data]
    matched = got * np.conj(gains) * np.sqrt(2) * 2 / noise
    likelihood = np.empty(message.CODED)
    # Positive means 1, and a 1 is sent as the negative value.
    likelihood[0::2], likelihood[1::2] = -matched.real, -matched.imag
    return index, message.decode(likelihood, identity, size), got / gains


# ANCHOR_END: broadcast


@dataclass
class Found:
    cell: Cell
    start: int
    offset: float  # Hz
    height: float
    symbols: np.ndarray = field(repr=False)


def read(samples, peak: Peak) -> Found | None:
    """The cell behind a peak of the primary signal, if its message can be read."""
    block = 4 * SYMBOL
    if peak.start + block > len(samples) or peak.start < PREFIX:
        return None
    offset = fine_offset(samples, peak.start, peak.offset)
    turned = samples[: peak.start + block] * np.exp(
        -2j * np.pi * offset / RATE * np.arange(peak.start + block)
    )
    values = samples_to_grid(turned, peak.start)
    n_id1, _ = secondary_search(values, peak.n_id2)
    identity = 3 * n_id1 + peak.n_id2
    index, mib, symbols = read_broadcast(values, identity)
    # A message that passes its CRC is what tells a cell from a chance peak.
    if mib is None:
        return None
    return Found(Cell(identity, index, mib), peak.start, offset, peak.height, symbols)


# ANCHOR: cancel
def cancel(samples, found: Found):
    """The samples with a cell's block taken out.

    Its message gives back everything it sent. What the air did to that is fitted by least
    squares: a gain for each of a few delays, and then a finer value of the carrier's error,
    from how the phase still turns from one symbol to the next.
    """
    burst = symbols_to_samples(grid(found.cell))
    first = max(found.start + DELAYS[0], 0)
    n = np.arange(first, min(found.start + len(burst) + DELAYS[-1], len(samples)))
    copies = np.zeros((len(n), len(DELAYS)), complex)
    for column, delay in enumerate(DELAYS):
        at = n - found.start - delay
        inside = (at >= 0) & (at < len(burst))
        copies[inside, column] = burst[at[inside]]
    offset = found.offset
    for _ in range(3):
        turn = np.exp(2j * np.pi * offset / RATE * n)
        heard = samples[n] * np.conj(turn)
        model = copies @ np.linalg.lstsq(copies, heard, rcond=None)[0]
        symbol = np.clip((n - found.start) // SYMBOL, 0, 3)
        left = np.array([np.vdot(model[symbol == s], heard[symbol == s]) for s in range(4)])
        step = float(np.angle(np.sum(left[1:] * np.conj(left[:-1]))))  # a symbol's turn
        offset += step / (2 * np.pi * SYMBOL) * RATE
    out = samples.copy()
    out[n] -= model * turn
    return out


# ANCHOR_END: cancel


# ANCHOR: search
def search(samples, most: int = 4, cancelling: bool = True):
    """Every cell whose message can be read, and the primary correlation of what was heard.

    Each cell read is taken out of the samples before looking again, so that a weaker one
    underneath it can be found. Without cancelling, one look has to find them all.
    """
    peaks, heights = primary_search(samples, most + 2)
    found, left = [], samples
    while len(found) < most:
        for peak in peaks:
            cell = read(left, peak)
            if cell and all(f.cell.identity != cell.cell.identity for f in found):
                found.append(cell)
                if cancelling:
                    break
                if len(found) == most:
                    return found, heights
        else:
            break
        if len(found) == most:
            break
        left = cancel(left, found[-1])
        peaks, _ = primary_search(left, most + 2)
    return found, heights


# ANCHOR_END: search


def air(cells, snr_db: float, rng, offset: float = 0.0, taps=(1.0,), length: int = PERIOD // 8):
    """What a phone receives. cells is (cell, start in samples, gain in dB) for each.

    snr_db is that of a cell at 0 dB, per subcarrier. taps is the channel, a sample apart.
    """
    samples = np.zeros(length, complex)
    for cell, start, gain_db in cells:
        burst = symbols_to_samples(grid(cell))
        echoed = np.convolve(burst, taps)
        samples[start : start + len(echoed)] += echoed * 10 ** (gain_db / 20)
    noise = rng.standard_normal(length) + 1j * rng.standard_normal(length)
    samples += noise * np.sqrt(10 ** (-snr_db / 10) / 2)
    return samples * np.exp(2j * np.pi * offset / RATE * np.arange(length))
