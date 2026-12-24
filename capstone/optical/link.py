"""The transmitter, the imperfections of the two lasers, and the coherent receiver.

The receiver's chain is that of a real one: take away the dispersion, find the difference of
the two lasers' frequencies, pull the two polarisations apart with four adaptive filters and
follow the lasers' phase. The first symbols are known, to start the filters, and after them
one in every 32, so that a loop that slips finds its way back.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from stage11_digital_modulation.signals import constellation

from optical import fec
from optical.fibre import Fibre, backpropagate, disperse, propagate

SYMBOL_RATE = 32e9
PER_SYMBOL = 4  # samples per symbol in the fibre; the receiver's filters use 2
ROLL_OFF = 0.1
FORMATS = {"QPSK": 4, "16QAM": 16, "64QAM": 64}
TRAINING = 2000  # known symbols at the start, not counted
TAPS = 15
STANDARD = Fibre()
PILOT = 32  # after the training, every this many symbols is known too


def points_of(modulation: str):
    return constellation("qam", FORMATS[modulation])


def shaping(n: int, rate: float):
    """Root raised cosine, on the frequencies of an n-sample block."""
    f = np.abs(np.fft.fftfreq(n, 1 / rate)) / SYMBOL_RATE
    edge = np.clip((f - (1 - ROLL_OFF) / 2) / ROLL_OFF, 0, 1)
    return np.cos(np.pi / 2 * edge)


def transmit(symbols, power_dbm: float):
    """Two rows of symbols to two polarisations carrying power_dbm together."""
    n = symbols.shape[1] * PER_SYMBOL
    spikes = np.zeros((2, n), complex)
    spikes[:, ::PER_SYMBOL] = symbols
    field = np.fft.ifft(np.fft.fft(spikes) * shaping(n, SYMBOL_RATE * PER_SYMBOL))
    watts = 1e-3 * 10 ** (power_dbm / 10)
    return field * np.sqrt(watts / np.sum(np.mean(np.abs(field) ** 2, axis=1)))


# ANCHOR: lasers
def lasers_and_rotation(field, rate: float, offset_hz: float, linewidth_hz: float, rng):
    """The receiver's laser differs in frequency and wanders in phase, and the fibre has
    turned the polarisations by angles that nobody chose.
    """
    n = field.shape[1]
    walk = np.cumsum(rng.standard_normal(n)) * np.sqrt(2 * np.pi * linewidth_hz / rate)
    turn = 2 * np.pi * offset_hz / rate * np.arange(n) + walk
    angle, a, b = rng.uniform(0, 2 * np.pi, 3)
    jones = np.array(
        [
            [np.cos(angle) * np.exp(1j * a), np.sin(angle) * np.exp(1j * b)],
            [-np.sin(angle) * np.exp(-1j * b), np.cos(angle) * np.exp(-1j * a)],
        ]
    )
    return jones @ field * np.exp(1j * turn)


# ANCHOR_END: lasers


# ANCHOR: offset
def frequency_offset(samples, rate: float) -> float:
    """The fourth power of a square constellation has a line at four times the offset.

    Each received row is still a mixture of the two polarisations, which can all but cancel
    the line. So several mixtures of the rows are tried, and the sharpest line wins.
    """
    n = 2 * samples.shape[1]
    f = np.fft.fftfreq(n, 1 / rate)
    allowed = np.abs(f) < SYMBOL_RATE / 2
    best, found = 0.0, 0.0
    for tilt in np.arange(4) * np.pi / 8:
        for turn in np.arange(4) * np.pi / 2:
            a, b = np.cos(tilt), np.sin(tilt) * np.exp(1j * turn)
            # The two states at right angles to each other that this pair describes.
            mixed = a * samples[0] + b * samples[1], -np.conj(b) * samples[0] + a * samples[1]
            spectrum = sum(np.abs(np.fft.fft(row**4, n)[allowed]) ** 2 for row in mixed)
            if spectrum.max() > best:
                best, found = spectrum.max(), f[allowed][np.argmax(spectrum)]
    return float(found / 4)


# ANCHOR_END: offset


# ANCHOR: equalise
def equalise(samples, sent, known, points, step: float = 2e-3):
    """Four filters from the two received rows to the two sent, adapted by least mean squares.

    samples are at two per symbol, sent the two rows of symbols and known true where the
    receiver is told them: the training at the start, and pilots after it. Elsewhere its own
    decisions are taken as true. A phase loop runs inside, so that the filters need not
    follow the laser.
    """
    n = samples.shape[1] // 2
    taps = np.zeros((2, 2, TAPS), complex)
    taps[0, 0, TAPS // 2] = taps[1, 1, TAPS // 2] = 1
    padded = np.pad(samples, ((0, 0), (TAPS // 2, TAPS)))
    out = np.zeros((2, n), complex)
    phase = np.zeros(2)
    turning = np.zeros(2)
    # Once over the training to start the filters, then over everything.
    start = int(np.argmin(known))
    for k in [*range(start), *range(n)]:
        window = padded[:, 2 * k : 2 * k + TAPS]
        rotate = np.exp(-1j * phase)
        y = np.einsum("oit,it->o", taps, window) * rotate
        if known[k]:
            want = sent[:, k]
        else:
            want = points[np.argmin(np.abs(y[:, None] - points), axis=1)]
        error = want - y
        taps += step * (error / rotate)[:, None, None] * np.conj(window)[None]
        slip = np.imag(y * np.conj(want)) / (np.abs(want) ** 2 + 1e-9)
        turning += 2e-3 * slip
        phase += 6e-2 * slip + turning
        out[:, k] = y
    return out


# ANCHOR_END: equalise


@dataclass
class Reception:
    ber: float
    snr_db: float  # of the symbols after the receiver, noise and distortion together
    offset_hz: float  # as estimated
    symbols: np.ndarray  # 2 rows, without the training and pilots
    after_fec: float | None = None  # fraction of information bits still wrong, if coded


def known_symbols(count: int):
    """Which of count symbols the receiver is told: the training, then the pilots."""
    known = np.arange(count) % PILOT == 0
    known[:TRAINING] = True
    return known


def bits_wrong(decided, sent, modulation: str) -> int:
    return int(sum(bin(a ^ b).count("1") for a, b in zip(decided, sent, strict=True)))


def receive(
    field,
    sent,
    spans: int,
    modulation: str,
    power_dbm: float,
    compensate: str = "dispersion",
    fibre: Fibre = STANDARD,
):
    """compensate is "none", "dispersion" or "backpropagation"."""
    rate = SYMBOL_RATE * PER_SYMBOL
    watts = 1e-3 * 10 ** (power_dbm / 10)
    n = field.shape[1]
    # Keep the signal's band, then bring the power back to what was launched.
    field = np.fft.ifft(np.fft.fft(field) * (np.abs(np.fft.fftfreq(n, 1 / rate)) < SYMBOL_RATE))
    field = field * np.sqrt(watts / np.sum(np.mean(np.abs(field) ** 2, axis=1)))
    clean = np.fft.ifft(np.fft.fft(disperse(field, -spans * fibre.span_km, rate, fibre)) * shaping(n, rate))
    offset = frequency_offset(clean[:, ::2], rate / 2)
    field = field * np.exp(-2j * np.pi * offset / rate * np.arange(n))
    if compensate == "dispersion":
        field = disperse(field, -spans * fibre.span_km, rate, fibre)
    elif compensate == "backpropagation":
        field = backpropagate(field, rate, spans, fibre)
    elif compensate != "none":
        raise ValueError(f"unknown compensation {compensate!r}")
    field = np.fft.ifft(np.fft.fft(field) * shaping(n, rate))[:, :: PER_SYMBOL // 2]
    field /= np.sqrt(np.mean(np.abs(field) ** 2))

    points = points_of(modulation)
    ideal = points[sent]
    known = known_symbols(sent.shape[1])
    # What the pilots and training were told does not count.
    out = equalise(field, ideal, known, points)[:, ~known]
    wanted, labels = ideal[:, ~known], sent[:, ~known]
    decided = np.argmin(np.abs(out[:, :, None] - points), axis=2)
    wrong = bits_wrong(decided.ravel(), labels.ravel(), modulation)
    bits = labels.size * int(np.log2(len(points)))
    gain = np.vdot(wanted, out) / np.vdot(wanted, wanted)
    noise = np.mean(np.abs(out - gain * wanted) ** 2)
    snr = 10 * np.log10(abs(gain) ** 2 / noise)
    return wrong / bits, float(snr), offset, out


def send(
    modulation: str = "16QAM",
    spans: int = 10,
    power_dbm: float = 1.0,
    offset_hz: float = 500e6,
    linewidth_hz: float = 100e3,
    symbols: int = 8192,
    seed: int = 1,
    fibre: Fibre = STANDARD,
    labels=None,
):
    """Random symbols over spans of fibre. symbols includes the training.

    labels, 2 x symbols, replaces the random ones. Returns what the coherent receiver samples,
    and the labels of the symbols sent.
    """
    if symbols <= TRAINING:
        raise ValueError(f"need more than the {TRAINING} training symbols")
    rng = np.random.default_rng(seed)
    points = points_of(modulation)
    sent = rng.integers(0, len(points), (2, symbols))
    if labels is not None:
        sent = labels
    rate = SYMBOL_RATE * PER_SYMBOL
    field = propagate(transmit(points[sent], power_dbm), rate, spans, rng, fibre)
    return lasers_and_rotation(field, rate, offset_hz, linewidth_hz, rng), sent


def run_link(
    modulation: str = "16QAM",
    spans: int = 10,
    power_dbm: float = 1.0,
    compensate: str = "dispersion",
    fibre: Fibre = STANDARD,
    code: str | None = None,
    **settings,
) -> Reception:
    """Send over the fibre and read what arrives; settings are those of send().

    code is None, or the rate of an error-correcting code, "5/6" or "3/4".
    """
    coded = None
    if code:
        count = settings.get("symbols", 8192)
        payload = np.tile(~known_symbols(count), (2, 1))
        width = int(np.log2(FORMATS[modulation]))
        rng = np.random.default_rng([settings.get("seed", 1), 1])
        coded = fec.encode(payload, width, code, rng)
        settings["labels"] = coded.labels
    field, sent = send(modulation, spans, power_dbm, fibre=fibre, **settings)
    ber, snr, offset, out = receive(field, sent, spans, modulation, power_dbm, compensate, fibre)
    after = None
    if coded:
        data = fec.decode(out, points_of(modulation), code, len(coded.data))
        after = float(np.mean(data != coded.data))
    return Reception(ber, snr, offset, out, after)
