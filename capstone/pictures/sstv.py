"""Slow-scan television in the PD modes, as the International Space Station sends it.

A picture travels as sound: 1500 Hz is black, 2300 Hz white and 1200 Hz a sync pulse. Before it,
a header names the mode. A PD line carries two rows of the picture: the brightness of the first,
the colour differences that both share, and the brightness of the second.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from pictures import radio

BLACK, WHITE, SYNC, LEADER = 1500.0, 2300.0, 1200.0, 1900.0
SYNC_TIME, PORCH = 0.020, 0.00208
DEVIATION = 3000  # Hz of the radio carrier


@dataclass(frozen=True)
class Mode:
    name: str
    code: int  # the seven bits of the header
    width: int
    rows: int  # of the picture, two to a line
    scan: float  # seconds for one of a line's four parts

    @property
    def line(self) -> float:
        return SYNC_TIME + PORCH + 4 * self.scan


PD50 = Mode("PD50", 93, 320, 256, 0.09152)
PD90 = Mode("PD90", 99, 320, 256, 0.17024)
PD120 = Mode("PD120", 95, 640, 496, 0.1216)
PD180 = Mode("PD180", 96, 640, 496, 0.18304)
MODES = {m.code: m for m in (PD50, PD90, PD120, PD180)}
# A toy of the same shape, small enough to send in a few seconds in the demo.
TINY = Mode("tiny", 1, 160, 120, 0.0304)
MODES[TINY.code] = TINY


def _yuv(rgb):
    r, g, b = (rgb[..., i].astype(float) for i in range(3))
    y = 0.299 * r + 0.587 * g + 0.114 * b
    return y, 128 + 0.713 * (r - y), 128 + 0.564 * (b - y)


# ANCHOR: colour
def _rgb(y, red, blue):
    r = y + (red - 128) / 0.713
    b = y + (blue - 128) / 0.564
    g = (y - 0.299 * r - 0.114 * b) / 0.587
    return np.clip(np.stack([r, g, b], axis=-1), 0, 255).astype(np.uint8)


# ANCHOR_END: colour


def _header(code: int):
    """(Hz, seconds) of the header: two long tones, then eight bits, the last one parity."""
    bits = [(code >> i) & 1 for i in range(7)]
    bits.append(sum(bits) & 1)
    tones = [(LEADER, 0.3), (SYNC, 0.01), (LEADER, 0.3), (SYNC, 0.03)]
    return tones + [(1100.0 if bit else 1300.0, 0.03) for bit in bits] + [(SYNC, 0.03)]


def modulate(picture, mode: Mode, rate: int = 24_000):
    """An RGB picture of the mode's size as sound, -1 to 1."""
    y, red, blue = _yuv(np.asarray(picture))
    frequency = [np.full(int(round(t * rate)), hz) for hz, t in _header(mode.code)]
    elapsed = sum(len(f) for f in frequency)
    origin = elapsed
    for k in range(mode.rows // 2):
        top, bottom = 2 * k, 2 * k + 1
        parts = (y[top], (red[top] + red[bottom]) / 2, (blue[top] + blue[bottom]) / 2, y[bottom])
        end = origin + int(round((k + 1) * mode.line * rate))
        t = (np.arange(elapsed, end) - origin) / rate - k * mode.line
        hz = np.where(t < SYNC_TIME, SYNC, BLACK)
        for n, part in enumerate(parts):
            into = t - SYNC_TIME - PORCH - n * mode.scan
            inside = (into >= 0) & (into < mode.scan)
            column = (into[inside] / mode.scan * mode.width).astype(int)
            hz[inside] = BLACK + (WHITE - BLACK) * part[column] / 255
        frequency.append(hz)
        elapsed = end
    return np.sin(2 * np.pi / rate * np.cumsum(np.concatenate(frequency))).astype(np.float32)


# ANCHOR: pitch
def pitch(audio, rate: float):
    """The frequency of the sound at each sample, in Hz.

    The tones lie within 800 Hz of 1900: bring 1900 to zero, keep what is near, and see how fast
    the phase turns.
    """
    turning = np.exp(-2j * np.pi * LEADER / rate * np.arange(len(audio))).astype(np.complex64)
    near = radio.filtered(audio * turning, radio.lowpass(1000, rate, int(rate / 500) | 1))
    steps = np.angle(near[1:] * near[:-1].conj())
    return (LEADER + np.concatenate([[0], steps]) * rate / (2 * np.pi)).astype(np.float32)


# ANCHOR_END: pitch


def _mean(x, size: int):
    total = np.concatenate([[0], np.cumsum(x, dtype=float)])
    return (total[size:] - total[:-size]) / size


# ANCHOR: header
def headers(hz, rate: float) -> list[tuple[int, Mode]]:
    """(sample where the picture begins, mode) for each header heard."""
    step = int(rate * 0.005)
    coarse = _mean(np.clip(hz, 1000, 2400), step)[::step]  # every 5 ms
    # Two long tones, the gap between them and the start bit after them.
    wanted = np.array([LEADER] * 60 + [SYNC] * 2 + [LEADER] * 60 + [SYNC] * 6)
    if len(coarse) < len(wanted):
        return []
    off = np.abs(np.lib.stride_tricks.sliding_window_view(coarse, len(wanted)) - wanted)
    # Both kinds of tone must be there: silence sounds like the long ones alone.
    miss = off[:, wanted == LEADER].mean(axis=1) + off[:, wanted == SYNC].mean(axis=1) / 3
    found, taken = [], -1
    for i in np.flatnonzero(miss < 80):
        if i < taken:
            continue
        best = i + int(np.argmin(miss[i : i + 40]))
        taken = best + len(wanted)
        start = best * step + int(0.61 * rate)  # the header's start bit
        bits = []
        for k in range(8):
            at = start + int((0.03 * (k + 1) + 0.008) * rate)
            tone = np.median(hz[at : at + int(0.014 * rate)]) if at + int(0.03 * rate) < len(hz) else SYNC
            bits.append(int(tone < SYNC))
        code = sum(bit << k for k, bit in enumerate(bits[:7]))
        if sum(bits) % 2 == 0 and code in MODES:
            found.append((start + int(0.3 * rate), MODES[code]))
    return found


# ANCHOR_END: header


# ANCHOR: picture
def picture(hz, rate: float, start: int, mode: Mode):
    """The picture that begins at sample start, and the fraction of its sync pulses heard."""
    size = int(SYNC_TIME * rate)
    low = _mean((hz < (SYNC + BLACK) / 2).astype(np.float32), size)
    line = mode.line * rate
    count = min(mode.rows // 2, int((len(low) - start) / line))
    if count < 2:
        return None
    # A sync pulse is a whole 20 ms below black; the average is highest where it begins.
    starts = radio.fit_lines(low - 0.5, line, count, start)
    heard = float(np.mean(low[np.clip(np.round(starts).astype(int), 0, len(low) - 1)] > 0.6))
    scan = mode.scan * rate
    into = SYNC_TIME * rate + PORCH * rate + scan * np.arange(4)[:, None]
    into = into + (np.arange(mode.width) + 0.5) * scan / mode.width
    places = starts[:, None, None] + into[None]
    smooth = _mean(hz, max(int(scan / mode.width), 1))
    values = np.interp(places - scan / mode.width / 2, np.arange(len(smooth)), smooth)
    values = np.clip((values - BLACK) / (WHITE - BLACK) * 255, 0, 255)
    rows = np.zeros((mode.rows, mode.width, 3), np.uint8)
    for k, (first, red, blue, second) in enumerate(values):
        rows[2 * k] = _rgb(first, red, blue)
        rows[2 * k + 1] = _rgb(second, red, blue)
    return rows, heard


# ANCHOR_END: picture


def decode(audio, rate: float):
    """Every picture in the sound that announced itself: (seconds, mode, picture, syncs heard)."""
    if len(audio) < rate:  # a header alone takes longer
        return []
    hz = pitch(audio, rate)
    found = []
    for start, mode in headers(hz, rate):
        result = picture(hz, rate, start, mode)
        if result is not None:
            found.append((start / rate, mode, *result))
    return found
