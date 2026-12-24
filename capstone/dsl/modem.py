"""Discrete multitone, the modulation of ADSL: a QAM symbol on each of hundreds of tones.

One FFT makes the line's samples and another takes them apart. A cyclic prefix soaks up the
line's echo, so that each tone meets only one complex gain.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from dsl import line

SPACING = 4312.5  # Hz between tones
SIZE = 1024  # samples in a symbol, without its prefix
RATE = SPACING * SIZE  # 4.416 million samples a second
PREFIX = 64
WINDOW = 32  # prefix samples the receiver's window tapers over
SYMBOLS_PER_SECOND = 4000  # that carry data
FIRST = 33  # the tones below belong to the telephone and the other direction
TONES = {"ADSL": np.arange(FIRST, 256), "ADSL2+": np.arange(FIRST, 512)}
SENT_DBM_HZ = -40.0  # nominal
EXTRA_DB = 2.5  # that loading may add to one tone
TOTAL_DBM = 20.4
TEQ_TAPS = 16
SPLITTER_HZ = 100e3


@dataclass(frozen=True)
class Line:
    km: float = 2.0
    tap_km: float = 0.0  # length of a bridged tap, half way along
    disturbers: int = 10  # other DSL lines in the cable
    radios: tuple = ()  # (hertz, dBm/Hz, width) of stations the wire picks up


# ANCHOR: qam
@lru_cache
def qam(bits: int):
    """Gray-labelled points of unit mean energy; with an odd number of bits, a rectangle."""

    def axis(n):
        levels = np.empty(1 << n)
        for position in range(1 << n):
            levels[position ^ (position >> 1)] = 2 * position - ((1 << n) - 1)
        return levels

    across, up = axis((bits + 1) // 2), axis(bits // 2)
    points = (across[:, None] + 1j * up[None, :]).ravel()
    return points / np.sqrt(np.mean(np.abs(points) ** 2))


# ANCHOR_END: qam


def decide(values, bits: int):
    """The label of the nearest point: the points make a grid, so each axis is read alone."""
    wide, high = 1 << (bits + 1) // 2, 1 << bits // 2
    scale = np.sqrt((wide**2 - 1 + high**2 - 1) / 3)  # the RMS of the unscaled levels

    def label(x, side):
        position = np.clip(np.round((x * scale + side - 1) / 2), 0, side - 1).astype(int)
        return position ^ (position >> 1)

    return label(values.real, wide) * high + label(values.imag, high)


def impulse_response(channel: Line, length: int = 4 * SIZE):
    """The line's samples, from its response at frequencies up to half the sample rate."""
    f = np.fft.rfftfreq(length, 1 / RATE)
    response = line.transfer(f, channel.km, channel.tap_km)
    # The splitter keeps the telephone's band away from the modem: a fourth order high-pass.
    s = 1j * f / SPLITTER_HZ
    for pole in np.exp(1j * np.pi * np.array([5, 7, 9, 11]) / 8):
        response = response * s / (s - pole)
    # A real signal's spectrum is real at half the sample rate. Delaying by part of a sample makes
    # the line's so: a jump there would ring through the whole impulse response.
    late = (np.angle(response[-1]) / np.pi) % 1
    return np.fft.irfft(response * np.exp(-1j * np.pi * late * f / f[-1]), length)


def noise(samples: int, channel: Line, rng):
    """Noise at the receiver, shaped so that each tone has its power."""
    n = 1 << int(np.ceil(np.log2(samples)))
    f = np.fft.rfftfreq(n, 1 / RATE)
    sent = line.watts_per_hz(SENT_DBM_HZ) * (f >= FIRST * SPACING)
    psd = line.noise_psd(f, channel.km, sent, channel.disturbers, channel.radios)
    white = np.fft.rfft(rng.standard_normal(n))
    return np.fft.irfft(white * np.sqrt(psd * SPACING), n)[:samples]


# ANCHOR: transmit
def transmit(spectra, prefix: int = PREFIX):
    """Symbols x tones of complex values to samples. Tone k of a symbol is bin k of its FFT."""
    blocks = np.fft.irfft(spectra, SIZE, norm="ortho")
    return np.concatenate([blocks[:, SIZE - prefix :], blocks], axis=1).ravel()


# ANCHOR_END: transmit


# ANCHOR: window
def demodulate(samples, symbols: int, start: int, prefix: int = PREFIX, window: int = 0):
    """Cut the samples back into symbols and take each one's FFT.

    A window of w samples takes w more from the end of each prefix, fades them in and the
    symbol's last w out, and adds the two. The prefix repeats the symbol's end, so the signal
    comes out whole; interference that does not repeat so is cut off less sharply, and its
    FFT spreads over fewer tones. Those w samples must be free of echo.
    """
    step = SIZE + prefix
    where = start + prefix - window + step * np.arange(symbols)[:, None] + np.arange(SIZE + window)
    taken = samples[where]
    blocks = taken[:, window:].copy()
    if window:
        rise = np.sin(0.5 * np.pi * (np.arange(window) + 0.5) / window) ** 2
        blocks[:, -window:] = (1 - rise) * blocks[:, -window:] + rise * taken[:, :window]
    return np.fft.rfft(blocks, norm="ortho")


# ANCHOR_END: window


# ANCHOR: teq
def shortening_filter(response, noise_samples, prefix: int = PREFIX, taps: int = TEQ_TAPS):
    """A short filter that gathers the line's echo into the prefix's length (a TEQ).

    It minimises the difference between the filtered line and a target of prefix + 1 samples,
    signal and noise together. Returns the filter and where the target starts.
    """
    h = response[: 2 * SIZE]
    signal = line.watts_per_hz(SENT_DBM_HZ) * SPACING
    lags = np.arange(taps)
    # The autocorrelation of what arrives: the line's echo of a flat signal, plus the noise.
    auto = np.fft.irfft(np.abs(np.fft.rfft(h, 4 * SIZE)) ** 2)[:taps] * signal
    auto = auto + np.array(
        [np.mean(noise_samples[k:] * noise_samples[: len(noise_samples) - k]) for k in lags]
    )
    ryy = auto[np.abs(lags[:, None] - lags[None, :])]
    best = None
    peak = int(np.argmax(np.abs(h)))
    for delay in range(max(peak - prefix // 2, 0), peak + taps, 2):
        # Cross-correlation of what arrives with what was sent delay + j samples earlier.
        back = delay + np.arange(prefix + 1)[None, :] - lags[:, None]
        rxy = np.where(back >= 0, h[np.maximum(back, 0)], 0.0) * signal
        error = signal * np.eye(prefix + 1) - rxy.T @ np.linalg.solve(ryy, rxy)
        # One tap of the target is held at 1, or the best answer would be nothing at all.
        inverse = np.linalg.inv(error)
        tap = int(np.argmax(np.diag(inverse)))
        if best is None or 1 / inverse[tap, tap] < best[0]:
            target = inverse[:, tap] / inverse[tap, tap]
            best = 1 / inverse[tap, tap], np.linalg.solve(ryy, rxy @ target), delay
    return best[1], best[2]


# ANCHOR_END: teq


def best_start(response, prefix: int = PREFIX) -> int:
    """The delay whose prefix-long window holds most of the echo's energy."""
    energy = np.concatenate([[0], np.cumsum(response[: 2 * SIZE] ** 2)])
    return int(np.argmax(energy[prefix + 1 :] - energy[: -prefix - 1]))
