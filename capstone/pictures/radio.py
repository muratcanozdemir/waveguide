"""What both picture formats need: filters, FM, and finding the sync pulses of the lines."""

from __future__ import annotations

import numpy as np


def lowpass(cutoff: float, rate: float, taps: int):
    t = np.arange(taps) - (taps - 1) / 2
    h = np.sinc(2 * cutoff / rate * t) * np.hamming(taps)
    return h / h.sum()


def filtered(x, h, step: int = 1, block: int = 1 << 17):
    """x through the filter h, every step-th sample of it."""
    pad = np.zeros(len(h) // 2, x.dtype)
    windows = np.lib.stride_tricks.sliding_window_view(np.concatenate([pad, x, pad]), len(h))[::step]
    taps = h.astype(np.float32)
    return np.concatenate([windows[i : i + block] @ taps for i in range(0, len(windows), block)])


# ANCHOR: tune
def carriers(samples, rate: float, size: int):
    """Where the carrier sits in each stretch of size samples, in Hz.

    A radio tuned by hand is off by kilohertz, and Doppler moves a satellite's carrier by more as
    it passes. The middle of the signal's power is where the channel filter belongs: taken over
    the strongest frequencies only, so that the noise across the whole band does not pull it
    towards zero.
    """
    count = 4096
    found = []
    for i in range(0, len(samples), size):
        piece = np.asarray(samples[i : i + size], np.complex64)
        if len(piece) < count:
            break
        rows = piece[: len(piece) // count * count].reshape(-1, count)
        power = (np.abs(np.fft.fft(rows * np.hanning(count))) ** 2).mean(axis=0)
        power = np.fft.fftshift(power)
        strong = np.where(power > max(10 * np.median(power), 0.02 * power.max()), power, 0)
        frequency = np.fft.fftshift(np.fft.fftfreq(count, 1 / rate))
        found.append(float(strong @ frequency / strong.sum()) if strong.any() else 0.0)
    return np.array(found)


# ANCHOR_END: tune


# ANCHOR: fm
def fm_demodulate(samples, rate: float, cutoff: float, step: int, seconds: float = 1.0):
    """The frequency of samples about their carrier, in Hz, at rate / step.

    A piece at a time: each is brought to zero frequency before the channel filter, and a whole
    pass of a satellite would not fit in memory at once.
    """
    h = lowpass(cutoff, rate, 12 * step + 1)
    size = int(seconds * rate) // step * step
    where = carriers(samples, rate, size)
    out, last, phase = [], 0j, 0.0
    for n, i in enumerate(range(0, len(samples), size)):
        piece = np.asarray(samples[i : i + size], np.complex64)
        offset = where[min(n, len(where) - 1)] if len(where) else 0.0
        turn = phase - 2 * np.pi * offset / rate * np.arange(len(piece))
        near = filtered(piece * np.exp(1j * turn).astype(np.complex64), h, step)
        phase = float(turn[-1] - 2 * np.pi * offset / rate) % (2 * np.pi)
        before = np.concatenate([[last], near[:-1]])
        out.append((np.angle(near * before.conj()) * rate / step / (2 * np.pi)).astype(np.float32))
        last = near[-1]
    return np.concatenate(out)


# ANCHOR_END: fm


def fm_modulate(audio, rate: float, deviation: float):
    """audio within -1 to 1 as samples of an FM carrier."""
    return np.exp(2j * np.pi * deviation / rate * np.cumsum(audio)).astype(np.complex64)


# ANCHOR: lines
def rhythm(score, period: float):
    """A first guess of where the lines begin and how far apart, from the clearest pulses.

    The strongest place in each stretch of one period is taken; where neighbours are both clear,
    their distance is a measurement of the period. The middle one is not upset by the rest.
    """
    size = int(round(period))
    count = len(score) // size
    rows = score[: count * size].reshape(count, size)
    at = np.argmax(rows, axis=1) + size * np.arange(count)
    clear = at[score[at] > score[at].max() / 2]
    if not len(clear):  # silence, or nothing like a pulse anywhere
        return 0.0, period
    steps = np.diff(clear)
    lines = np.round(steps / period)
    good = (lines >= 1) & (np.abs(steps / np.maximum(lines, 1) - period) < 0.002 * period)
    pace = float(np.median(steps[good] / lines[good])) if good.any() else period
    number = np.round((clear - clear[0]) / pace)
    first = float(np.median(clear - pace * number))
    return first - pace * np.floor(first / pace), pace


def fit_lines(score, period: float, count: int, first: int = 0, bend: int = 0):
    """Where each of count lines begins, given how much each sample looks like a sync pulse.

    One weak line cannot be trusted alone, but the lines come at a steady pace: find the best
    pulse near each expected place, then draw the straight line that most of them lie on. Pulses
    far from it are noise, and the line passes them by. The pace is fitted too, so a sender's
    and a receiver's clocks that disagree do not slant the picture.
    """
    reach = int(period * 0.01) + 2
    index = np.arange(min(count, max(int((len(score) - first + reach) / period), 0)))
    start, pace = float(first), float(period)
    found, weight = np.zeros(len(index)), np.zeros(len(index))
    # Search near the line as now drawn, draw it again, and be stricter each time. Lines the
    # first guess missed by drifting away are picked up once the pace is nearer the truth.
    for tolerance in (reach, reach, reach, reach / 4, 4.0, 2.0):
        for k in index:
            at = int(round(start + pace * k))
            low, high = min(max(at - reach, 0), len(score) - 1), max(min(at + reach, len(score)), 1)
            found[k] = low + int(np.argmax(score[low : max(high, low + 1)]))
            weight[k] = max(float(score[int(found[k])]), 0.0)
        weight[weight < weight.max() / 2] = 0  # vague peaks have no say
        for _ in range(3):
            near = weight * (np.abs(found - (start + pace * index)) <= tolerance)
            if np.count_nonzero(near) < 2:
                break
            pace, start = np.polyfit(index, found, 1, w=np.sqrt(near))
    line = start + pace * index
    if bend:
        # What is left over changes slowly, as a satellite's distance does: take the middle
        # value of the good pulses among each line's neighbours.
        left = found - line
        good = (np.abs(left) <= reach) & (weight > np.median(weight) / 2)
        for k in range(len(line)):
            near = slice(max(k - bend, 0), k + bend + 1)
            if good[near].any():
                line[k] += np.median(left[near][good[near]])
    return line


# ANCHOR_END: lines
