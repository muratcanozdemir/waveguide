"""From a frame of samples to a list of what is there."""

from __future__ import annotations

from dataclasses import dataclass
from math import lgamma

import numpy as np

from radar.scene import ANTENNAS, LIGHT, PERIOD, SAMPLE_RATE, SAMPLES, SLOPE, WAVELENGTH

SHARPNESS = 8.0  # of the Kaiser window: higher gives lower sidelobes and wider peaks
GUARD = 4  # cells each side of the one under test that hold its own peak
TRAIN = 6  # cells each side beyond those that measure the noise
FALSE_ALARM = 1e-6  # chance that a cell of noise alone passes
BESIDE_DB = 8  # a second direction must be this close to the strongest
SPLIT = 18  # how many times the noise on one antenna a second direction must explain


# ANCHOR: map
def range_doppler(frame):
    """Two Fourier transforms: along each chirp for range, across chirps for speed.

    Returns antennas x speeds x ranges, with zero speed in the middle row.
    """
    _, chirps, samples = frame.shape
    window = np.kaiser(chirps, SHARPNESS)[:, None] * np.kaiser(samples, SHARPNESS)
    spectrum = np.fft.fft2(frame * window) / np.sqrt(np.sum(window**2))
    return np.fft.fftshift(spectrum, axes=1)


# ANCHOR_END: map


def multiplier(looks: int, cells: int, false_alarm: float) -> float:
    """By what the mean of the training cells is multiplied to make the threshold.

    A cell of noise, summed over looks antennas, is a gamma variable, and so is the sum of
    the training cells. The chance that one exceeds a multiple of the other is a finite sum.
    """
    total = looks * cells

    def chance(alpha):
        ratio = alpha / cells
        return sum(
            np.exp(
                lgamma(total + i)
                - lgamma(total)
                - lgamma(i + 1)
                + i * np.log(ratio)
                - (total + i) * np.log1p(ratio)
            )
            for i in range(looks)
        )

    low, high = 1e-9, 1e4
    for _ in range(100):
        middle = np.sqrt(low * high)
        low, high = (middle, high) if chance(middle) > false_alarm else (low, middle)
    return high


# ANCHOR: cfar
def threshold(power, looks: int, false_alarm: float = FALSE_ALARM):
    """Cell-averaging CFAR: a threshold for every cell from the cells around it.

    A ring about each cell measures the noise there, leaving out a guard square that may hold
    the target's own energy. The map wraps round, as the transforms do.
    """
    outer, inner = GUARD + TRAIN, GUARD
    ring = np.zeros(power.shape)
    rows, columns = np.ix_(np.arange(-outer, outer + 1), np.arange(-outer, outer + 1))
    ring[rows, columns] = 1
    ring[np.ix_(np.arange(-inner, inner + 1), np.arange(-inner, inner + 1))] = 0
    cells = int(ring.sum())
    mean = np.fft.irfft2(np.fft.rfft2(power) * np.fft.rfft2(ring), power.shape) / cells
    return multiplier(looks, cells, false_alarm) * mean


def peaks(power, level):
    """The cells over their threshold that are no lower than any of their eight neighbours."""
    top = power > level
    for row in (-1, 0, 1):
        for column in (-1, 0, 1):
            top &= power >= np.roll(power, (row, column), axis=(0, 1))
    return [(int(r), int(c)) for r, c in zip(*np.nonzero(top), strict=True)]


# ANCHOR_END: cfar


def refine(before: float, at: float, after: float) -> float:
    """Where between the cells the peak is: the top of a parabola through three, in decibels."""
    a, b, c = np.log([before, at, after])
    return float(0.5 * (a - c) / (a - 2 * b + c)) if a - 2 * b + c < 0 else 0.0


# ANCHOR: angle
def _waves(angles):
    """What a unit echo from each angle looks like across the antennas, antennas x angles."""
    step = np.pi * np.sin(np.radians(angles))
    return np.exp(1j * np.outer(np.arange(ANTENNAS), step))


_GRID = np.arange(-80, 80.1, 0.5)  # degrees
_ONE = _waves(_GRID)
_FIRST, _SECOND = np.triu_indices(len(_GRID), 5)  # every pair at least 2.5 degrees apart
_OVERLAP = (_ONE.conj().T @ _ONE)[_FIRST, _SECOND]


def directions(across, noise: float):
    """The angle or two that a row of antennas is hearing in one cell, strongest first.

    First the single plane wave that explains most of the eight values is found, then the best
    pair. The pair is believed if it explains more than noise of power noise on each antenna
    could, and its weaker echo is not far below the other.
    """
    total = float(np.vdot(across, across).real)
    heard = _ONE.conj().T @ across
    alone = np.abs(heard) ** 2 / ANTENNAS
    best = int(np.argmax(alone))
    # The energy that two waves fitted by least squares account for, for every pair at once.
    a, b = heard[_FIRST], heard[_SECOND]
    both = (ANTENNAS * (np.abs(a) ** 2 + np.abs(b) ** 2) - 2 * np.real(np.conj(a) * _OVERLAP * b)) / (
        ANTENNAS**2 - np.abs(_OVERLAP) ** 2
    )
    pair = int(np.argmax(both))
    if (total - alone[best]) - (total - both[pair]) > SPLIT * noise:
        angles = _GRID[[_FIRST[pair], _SECOND[pair]]]
        strength = np.abs(np.linalg.lstsq(_waves(angles), across, rcond=None)[0]) ** 2
        if strength.min() > strength.max() * 10 ** (-BESIDE_DB / 10):
            return [float(angle) for angle in angles[np.argsort(-strength)]]
    fine = _GRID[best] + np.linspace(-0.5, 0.5, 101)
    return [float(fine[np.argmax(np.abs(_waves(fine).conj().T @ across))])]


# ANCHOR_END: angle


@dataclass(frozen=True)
class Detection:
    distance: float  # metres
    speed: float  # m/s, positive going away
    angle: float  # degrees
    snr_db: float  # peak over the noise around it
    row: int  # in the range-Doppler map
    column: int


def detect(frame, false_alarm: float = FALSE_ALARM):
    """Every target in a frame, nearest first."""
    antennas, chirps, _ = frame.shape
    spectrum = range_doppler(frame)
    power = np.sum(np.abs(spectrum) ** 2, axis=0)
    level = threshold(power, antennas, false_alarm)
    ratio = multiplier(antennas, (2 * (GUARD + TRAIN) + 1) ** 2 - (2 * GUARD + 1) ** 2, false_alarm)
    found = []
    for row, column in peaks(power, level):
        up = power[(row - 1) % chirps, column], power[(row + 1) % chirps, column]
        side = power[row, (column - 1) % SAMPLES], power[row, (column + 1) % SAMPLES]
        doppler = (row + refine(up[0], power[row, column], up[1]) - chirps // 2) / (chirps * PERIOD)
        beat = (column + refine(side[0], power[row, column], side[1])) * SAMPLE_RATE / SAMPLES
        # The beat holds the Doppler shift as well as the delay: take it out.
        distance = ((beat - doppler) % SAMPLE_RATE) * LIGHT / (2 * SLOPE)
        noise = level[row, column] / ratio
        snr = float(10 * np.log10(power[row, column] / noise))
        for angle in directions(spectrum[:, row, column], noise / antennas):
            found.append(Detection(distance, doppler * WAVELENGTH / 2, angle, snr, row, column))
    return sorted(found, key=lambda d: d.distance)
