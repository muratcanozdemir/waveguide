"""A session: train on the line, load the tones, send data, and repair it when noise appears."""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from dsl import line, loading, modem

TRAINING = 200  # symbols
MARGIN_DB = 6.0  # kept in hand against noise that grows
CODING_GAIN_DB = 3.0  # what ADSL's codes would recover
GAP_DB = 9.8  # uncoded QAM at a symbol error rate of 1e-7


@dataclass
class Path:
    """The line, and what the receiver does before its FFT."""

    channel: modem.Line
    tones: np.ndarray
    response: np.ndarray
    shortener: np.ndarray | None
    start: int
    prefix: int
    window: int


def connect(
    channel: modem.Line,
    band: str = "ADSL2+",
    teq: bool = True,
    prefix: int = modem.PREFIX,
    seed: int = 1,
    window: int = modem.WINDOW,
):
    """The window gets at most half the prefix: the echo must fit what is left."""
    window = min(window, prefix // 2)
    echo_free = prefix - window
    response = modem.impulse_response(channel)
    shortener = None
    if teq:
        quiet = modem.noise(1 << 16, channel, np.random.default_rng(seed + 1000))
        shortener, _ = modem.shortening_filter(response, quiet, echo_free)
        start = modem.best_start(np.convolve(response, shortener), echo_free)
    else:
        start = modem.best_start(response, echo_free)
    # The echo starts where the window does; the FFT's own samples follow it.
    return Path(channel, modem.TONES[band], response, shortener, start, prefix, window)


def carry(path: Path, values, rng):
    """symbols x tones of complex values through the line; returns what the FFT sees."""
    symbols = len(values)
    spectra = np.zeros((symbols, modem.SIZE // 2 + 1), complex)
    spectra[:, path.tones] = values
    sent = modem.transmit(spectra, path.prefix)
    length = len(sent) + len(path.response)
    n = 1 << int(np.ceil(np.log2(length)))
    got = np.fft.irfft(np.fft.rfft(sent, n) * np.fft.rfft(path.response, n), n)[:length]
    got = got + modem.noise(length, path.channel, rng)
    if path.shortener is not None:
        got = np.convolve(got, path.shortener)[:length]
    return modem.demodulate(got, symbols, path.start, path.prefix, path.window)[:, path.tones]


# ANCHOR: train
def train(path: Path, rng, symbols: int = TRAINING):
    """Send known values on every tone; measure each tone's gain, and its SNR per watt.

    Whatever is not the gain times what was sent counts as noise, so that echo longer than
    the prefix is measured too.
    """
    watts = line.watts_per_hz(modem.SENT_DBM_HZ) * modem.SPACING
    known = np.exp(0.5j * np.pi * rng.integers(0, 4, (symbols, len(path.tones))))
    got = carry(path, np.sqrt(watts) * known, rng)
    # The first symbol has no symbol before it to leak into it: leave it out.
    sent, got = np.sqrt(watts) * known[1:], got[1:]
    gains = np.sum(got * np.conj(sent), axis=0) / np.sum(np.abs(sent) ** 2, axis=0)
    error = np.mean(np.abs(got - gains * sent) ** 2, axis=0)
    return gains, np.abs(gains) ** 2 / error


# ANCHOR_END: train


def limits():
    """ADSL2+'s: watts over all tones, and on any one."""
    most = line.watts_per_hz(modem.SENT_DBM_HZ + modem.EXTRA_DB) * modem.SPACING
    return line.watts_per_hz(modem.TOTAL_DBM), most


def loaded(gain, gap_db: float):
    """Bits and watts for each tone within those limits."""
    return loading.load(gain, gap_db, *limits())


def rate(bits) -> float:
    """Bits per second."""
    return float(np.sum(bits)) * modem.SYMBOLS_PER_SECOND


@dataclass
class Sent:
    errors: np.ndarray  # bits wrong, tone by tone
    ber: float
    symbols: dict  # tone's bits -> equalised values, a few for drawing


# ANCHOR: data
def send(path: Path, bits, power, gains, rng, symbols: int = 100) -> Sent:
    """Random bits on the loaded tones; one complex division per tone undoes the line."""
    values = np.zeros((symbols, len(path.tones)), complex)
    labels = np.zeros((symbols, len(path.tones)), int)
    for b in np.unique(bits[bits > 0]):
        on = np.flatnonzero(bits == b)
        labels[:, on] = rng.integers(0, 1 << b, (symbols, len(on)))
        values[:, on] = modem.qam(int(b))[labels[:, on]] * np.sqrt(power[on])
    got = carry(path, values, rng)
    errors = np.zeros(len(path.tones), int)
    kept = {}
    for b in np.unique(bits[bits > 0]):
        on = np.flatnonzero(bits == b)
        equalised = got[1:, on] / (gains[on] * np.sqrt(power[on]))
        decided = modem.decide(equalised, int(b))
        differ = decided ^ labels[1:, on]
        errors[on] = sum((differ >> k) & 1 for k in range(int(b))).sum(axis=0)
        kept[int(b)] = equalised[:, 0]
    total = int(bits.sum()) * (symbols - 1)
    return Sent(errors, errors.sum() / max(total, 1), kept)


# ANCHOR_END: data


@dataclass
class Repair:
    before: Sent  # training's table on the line as it now is
    after: Sent  # after swapping bits
    bits: np.ndarray
    bad: np.ndarray


def repair(path: Path, bits, power, gains, radios, gap_db: float, rng) -> Repair:
    """A station comes on the air after training. Find the tones it spoils and move their bits."""
    noisy = replace(path, channel=replace(path.channel, radios=tuple(radios)))
    before = send(noisy, bits, power, gains, rng)
    new_gains, gain = train(noisy, rng)
    # A tone is spoilt when it has lost more than half of its margin.
    need = loading.gap(gap_db - MARGIN_DB / 2) * (2.0**bits - 1)
    bad = np.flatnonzero((bits > 0) & (gain * power < need))
    new_bits, new_power = loading.swap(bits, power, gain, gap_db, *limits(), bad)
    return Repair(before, send(noisy, new_bits, new_power, new_gains, rng), new_bits, bad)
