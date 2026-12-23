"""The whole chain: search, track, read the time, and solve for the position."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from gps.acquisition import BLOCK, CHIP_RATE, CHIPS, acquire
from gps.acquisition import SAMPLE_RATE as SEARCH_RATE

from gpsfix.message import find_time
from gpsfix.orbits import LIGHT
from gpsfix.radio import PER_MS, SAMPLE_RATE
from gpsfix.solve import solve
from gpsfix.tracking import Track, fine_doppler, track

SEARCH_MS = 10
SETTLE = 300  # periods the loops are given before their measurements are used
EVERY = 0.05  # seconds between fixes


def search(samples, satellites):
    """Acquisition, on the samples brought to the two a chip that the search expects."""
    n = np.arange(SEARCH_MS * PER_MS)
    wanted = np.arange(SEARCH_MS * BLOCK) * (SAMPLE_RATE / SEARCH_RATE)
    short = np.interp(wanted, n, samples[: len(n)].real) + 1j * np.interp(wanted, n, samples[: len(n)].imag)
    found = []
    for s in acquire(short, coherent=1, looks=SEARCH_MS, satellites=satellites):
        if s.found:
            found.append((s.prn, s.delay * SAMPLE_RATE / SEARCH_RATE, s.doppler))
    return found


def bit_edge(prompt) -> int:
    """Which of 20 periods begins each bit: the one where the sign changes most."""
    changes = np.flatnonzero(np.diff(np.sign(prompt.real[SETTLE // 3 :])) != 0) + SETTLE // 3 + 1
    return int(np.argmax(np.bincount(changes % 20, minlength=20)))


# ANCHOR: time
def timing(track: Track):
    """The period at which the subframe began, and the satellite's time then."""
    edge = bit_edge(track.prompt)
    whole = (len(track.prompt) - edge) // 20
    bits = track.prompt[edge : edge + 20 * whole].real.reshape(whole, 20).sum(axis=1) > 0
    found = find_time(bits)
    if found is None:
        return None
    return edge + 20 * found[0], found[1]


def sent_at(track: Track, period: int, time: float, sample):
    """The satellite's time of what arrives at a sample: whole periods, then part of one."""
    periods = np.interp(sample, track.start, np.arange(len(track.start)))
    return time + (periods - period) * CHIPS / CHIP_RATE


# ANCHOR_END: time


@dataclass
class Fix:
    time: float  # seconds into the recording
    position: np.ndarray
    dilution: float


@dataclass
class Result:
    found: list  # satellites the search found
    used: list  # those whose time was read
    fixes: list = field(default_factory=list)


def receive(samples, satellites) -> Result:
    """Everything, for a recording and the satellites whose orbits are known."""
    tracks, times = {}, {}
    result = Result([], [])
    for prn, delay, doppler in search(samples, satellites):
        result.found.append(prn)
        doppler = fine_doppler(samples, prn, delay, doppler)
        followed = track(samples, prn, delay, doppler)
        when = timing(followed)
        if when is not None:
            tracks[prn], times[prn] = followed, when
    result.used = sorted(tracks)
    if len(tracks) < 4:
        return result

    # The receiver's clock is unknown. Guess that the first signal took 75 ms: the solution
    # says by how much that was wrong.
    first = result.used[0]
    origin = sent_at(tracks[first], *times[first], 0.0) + 0.075
    begin = max(t.start[SETTLE] for t in tracks.values())
    end = min(t.start[-1] for t in tracks.values())
    for sample in np.arange(begin, end, EVERY * SAMPLE_RATE):
        sent = [sent_at(tracks[p], *times[p], sample) for p in result.used]
        ranges = [LIGHT * (origin + sample / SAMPLE_RATE - t) for t in sent]
        position, _, dilution = solve(result.used, sent, ranges)
        result.fixes.append(Fix(float(sample / SAMPLE_RATE), position, dilution))
    return result
