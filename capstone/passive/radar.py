"""Passive radar: find moving things by the echoes of a transmitter that is there anyway.

One receiver listens towards the transmitter (the reference) and one towards where the targets
are (the surveillance channel). An echo is the reference again, later and shifted in frequency.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

LIGHT = 299_792_458.0  # m/s


@dataclass(frozen=True)
class Detection:
    delay: float  # samples after the direct signal
    doppler: float  # Hz, positive when the path through the target is getting shorter
    strength: float  # dB above what is usual at that delay


# ANCHOR: align
def lag(reference, surveillance) -> int:
    """How many samples the surveillance stream is behind the reference stream.

    Two receivers start at different moments even on one clock. The direct signal reaches both,
    so it shows the difference: where the two streams match best.
    """
    size = min(len(reference), len(surveillance), 1 << 20)
    spectrum = np.fft.fft(surveillance[:size], 2 * size) * np.fft.fft(reference[:size], 2 * size).conj()
    best = int(np.argmax(np.abs(np.fft.ifft(spectrum))))
    return best if best < size else best - 2 * size


# ANCHOR_END: align


# ANCHOR: cancel
def cancel(surveillance, reference, taps: int = 40, early: int = 4):
    """Take from the surveillance channel everything that is the reference held still.

    The direct signal and the echoes of buildings and hills are copies of the reference at a few
    delays, unchanging. The weights of those copies that best explain the surveillance channel
    solve a set of linear equations; what they do not explain remains, moving targets with it.
    """
    size = 1 << int(np.ceil(np.log2(len(reference) + taps)))
    r, s = np.fft.fft(reference, size), np.fft.fft(surveillance, size)
    auto = np.fft.ifft(r * r.conj())[:taps]
    delays = (np.arange(taps) - early) % size
    cross = np.fft.ifft(s * r.conj())[delays]
    difference = np.subtract.outer(np.arange(taps), np.arange(taps))
    matrix = np.where(difference >= 0, auto[np.abs(difference)], auto[np.abs(difference)].conj())
    weights = np.linalg.solve(matrix + 1e-6 * auto[0].real * np.eye(taps), cross)
    response = np.zeros(size, complex)
    response[delays] = weights
    held = np.fft.ifft(np.fft.fft(response) * r)[: len(surveillance)]
    return (surveillance - held).astype(np.complex64)


# ANCHOR_END: cancel


# ANCHOR: map
def delay_doppler(surveillance, reference, rate: float, lags: int, most: float, segment: int = 1024):
    """Power at each Doppler shift (rows) and delay in samples (columns).

    Correlate short segments with the reference at every delay; a target's phase then turns
    steadily from segment to segment, and a transform across the segments finds how fast. All
    the segments of several seconds add up, which lifts a faint echo far above the noise.
    """
    count = len(surveillance) // segment
    size = 1 << int(np.ceil(np.log2(segment + lags)))
    padded = np.concatenate([np.zeros(lags, np.complex64), reference[: count * segment]])
    within = np.arange(segment + lags)
    pieces = surveillance[: count * segment].reshape(count, segment)
    columns = (np.arange(lags) - lags) % size
    matched = np.empty((count, lags), np.complex64)
    for i in range(0, count, 512):  # a few hundred at a time, to spare memory
        # Each segment of the reference, with the lags samples before it.
        windows = padded[segment * np.arange(i, min(i + 512, count))[:, None] + within]
        spectrum = np.fft.fft(pieces[i : i + 512], size) * np.fft.fft(windows, size).conj()
        matched[i : i + 512] = np.fft.ifft(spectrum)[:, columns]
    frequency = np.fft.fftfreq(count, segment / rate)
    keep = np.flatnonzero(np.abs(frequency) <= most)
    keep = keep[np.argsort(frequency[keep])]
    turning = np.fft.fft(matched * np.hanning(count)[:, None], axis=0)[keep]
    return frequency[keep], np.abs(turning) ** 2


# ANCHOR_END: map


def relative(power):
    """Each delay's power against what is usual there: clutter and noise differ with delay."""
    return power / (np.median(power, axis=0) + 1e-30)


def _refine(a, b, c) -> float:
    """Where between samples the peak of a parabola through three of them lies."""
    bend = a - 2 * b + c
    return float(np.clip(0.5 * (a - c) / bend, -0.5, 0.5)) if bend < 0 else 0.0


# ANCHOR: detect
def detect(doppler, power, still: float = 3.0, threshold: float = 20.0, most: int = 5):
    """The strongest echoes that move, each placed between the samples of the map."""
    level = relative(power)
    level[np.abs(doppler) < still] = 0  # what the canceller leaves of the things that stand still
    level[[0, -1]] = 0
    level[:, [0, -1]] = 0
    found = []
    size = np.sqrt(power)
    for _ in range(most):
        i, j = divmod(int(np.argmax(level)), level.shape[1])
        if level[i, j] <= 0 or 10 * np.log10(level[i, j]) < threshold:
            break
        row = _refine(size[i - 1, j], size[i, j], size[i + 1, j])
        column = _refine(size[i, j - 1], size[i, j], size[i, j + 1])
        step = doppler[1] - doppler[0]
        found.append(Detection(j + column, float(doppler[i] + row * step), float(10 * np.log10(level[i, j]))))
        level[max(i - 12, 0) : i + 13, max(j - 5, 0) : j + 6] = 0  # its own side lobes
    return found


# ANCHOR_END: detect


# ANCHOR: track
def tracks(frames, least: int = 4, doppler_step: float = 1.0, delay_step: float = 2.5):
    """Detections that carry on from frame to frame, as lists of (frame number, detection).

    Noise makes peaks too, but not ones that are still near the same place a moment later.
    """
    open_, done = [], []
    for number, found in enumerate(frames):
        free = list(found)
        for track in open_:
            last_number, last = track[-1]
            near = [
                d
                for d in free
                if abs(d.doppler - last.doppler) <= doppler_step and abs(d.delay - last.delay) <= delay_step
            ]
            if near:
                best = max(near, key=lambda d: d.strength)
                free.remove(best)
                track.append((number, best))
        done += [t for t in open_ if number - t[-1][0] > 1]
        open_ = [t for t in open_ if number - t[-1][0] <= 1] + [[(number, d)] for d in free]
    return sorted((t for t in done + open_ if len(t) >= least), key=len, reverse=True)


# ANCHOR_END: track


def watch(surveillance, reference, rate: float, lags: int, most: float, seconds: float, **options):
    """Cancel, map and detect one stretch after another: a list of detections for each."""
    size = int(seconds * rate)
    frames = []
    for at in range(0, len(reference) - size + 1, size):
        r = reference[at : at + size] - np.mean(reference[at : at + size])
        s = surveillance[at : at + size] - np.mean(surveillance[at : at + size])
        doppler, power = delay_doppler(cancel(s, r), r, rate, lags, most)
        frames.append(detect(doppler, power, **options))
    return frames


def motion(track, seconds: float, rate: float, carrier: float):
    """Two measures of how fast the path through the target shortens, in m/s.

    One from the Doppler shift and one from how the delay changes: they agree for a real echo.
    """
    when = np.array([number for number, _ in track]) * seconds
    from_doppler = float(np.median([d.doppler for _, d in track])) * LIGHT / carrier
    from_delay = -float(np.polyfit(when, [d.delay for _, d in track], 1)[0]) * LIGHT / rate
    return from_doppler, from_delay
