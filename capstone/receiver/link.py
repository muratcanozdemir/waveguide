"""The transmitter, the things that go wrong on the way, and the receiver.

Samples are complex baseband, SPS to a symbol. Symbols have unit average energy and the pulse
has unit energy, so noise of power n0 per sample gives Es/N0 = 1/n0 after the matched filter.
Frequencies are in cycles per symbol.
"""

from __future__ import annotations

import zlib
from dataclasses import dataclass

import numpy as np
from channel import awgn
from ofdm.modem import soft_bits
from stage11_digital_modulation.signals import constellation, detect

from receiver import fec

SPS = 4  # samples per symbol
BETA = 0.35  # roll-off of the pulse
SPAN = 8  # symbols the pulse reaches on each side
RUN_IN = 200  # symbols sent ahead of the preamble, for the timing loop to settle on
TAIL = 16
TAPS = 15  # equaliser length, in symbols
# Small steps: decisions are often wrong in noise, and a loop that believes each one slips.
STEP = 0.003  # of the equaliser towards each decision
CARRIER = (0.03, 0.0002)  # the carrier loop's gains, on the phase and on its rate

_KNOWN = np.random.default_rng(1090)
PREAMBLE = ((2 * _KNOWN.integers(0, 2, 64) - 1) + 1j * (2 * _KNOWN.integers(0, 2, 64) - 1)) / np.sqrt(2)
_FILL = constellation("qam", 4)[_KNOWN.integers(0, 4, RUN_IN + TAIL)]
# XORed onto the bits, so that a text with long runs still changes symbol often.
_SCRAMBLE = _KNOWN.integers(0, 2, 1 << 14)


def rrc(sps: int = SPS, beta: float = BETA, span: int = SPAN):
    """Root-raised-cosine pulse of unit energy: two in a row make a pulse with no ISI."""
    t = np.arange(-span * sps, span * sps + 1) / sps
    with np.errstate(divide="ignore", invalid="ignore"):
        h = (np.sin(np.pi * t * (1 - beta)) + 4 * beta * t * np.cos(np.pi * t * (1 + beta))) / (
            np.pi * t * (1 - (4 * beta * t) ** 2)
        )
    h[t == 0] = 1 - beta + 4 * beta / np.pi
    edge = np.isclose(np.abs(t), 1 / (4 * beta))
    h[edge] = (beta / np.sqrt(2)) * (
        (1 + 2 / np.pi) * np.sin(np.pi / (4 * beta)) + (1 - 2 / np.pi) * np.cos(np.pi / (4 * beta))
    )
    return h / np.linalg.norm(h)


def points_of(bits_per_symbol: int):
    if bits_per_symbol not in (2, 4):
        raise ValueError("bits_per_symbol must be 2 (QPSK) or 4 (16-QAM)")
    return constellation("qam", 2**bits_per_symbol)


def frame_symbols(n_bytes: int, bits_per_symbol: int, code: str | None = None) -> int:
    """Payload symbols for n_bytes of data and their 32-bit checksum, coded or not."""
    bits = 8 * (n_bytes + 4)
    if code:
        bits = fec.sent_bits(code, bits)
    return -(-bits // bits_per_symbol)


# ANCHOR: transmit
def transmit(data: bytes, bits_per_symbol: int = 2, code: str | None = None):
    """The samples of one frame: run-in, preamble, the data with its checksum, tail.

    code is None, or the rate of an error-correcting code, '1/2' or '3/4'.
    """
    points = points_of(bits_per_symbol)
    checked = data + zlib.crc32(data).to_bytes(4, "big")
    bits = np.unpackbits(np.frombuffer(checked, np.uint8)).astype(int)
    bits = bits ^ _SCRAMBLE[: len(bits)]
    if code:
        bits = fec.encode(bits, code)
    bits = np.pad(bits, (0, -len(bits) % bits_per_symbol))
    labels = bits.reshape(-1, bits_per_symbol) @ (1 << np.arange(bits_per_symbol)[::-1])

    symbols = np.concatenate([_FILL[:RUN_IN], PREAMBLE, points[labels], _FILL[RUN_IN:]])
    spikes = np.zeros(len(symbols) * SPS, complex)
    spikes[::SPS] = symbols
    return np.convolve(spikes, rrc())


# ANCHOR_END: transmit


def interpolate(x, t):
    """x at the fractional sample times t, by the cubic through the four nearest samples."""
    t = np.asarray(t, dtype=float)
    i = np.clip(np.floor(t).astype(int), 1, len(x) - 3)
    mu = t - i
    return (
        x[i - 1] * (-mu * (mu - 1) * (mu - 2) / 6)
        + x[i] * ((mu + 1) * (mu - 1) * (mu - 2) / 2)
        + x[i + 1] * (-(mu + 1) * mu * (mu - 2) / 2)
        + x[i + 2] * ((mu + 1) * mu * (mu - 1) / 6)
    )


@dataclass(frozen=True)
class Impairments:
    esn0_db: float = 20.0
    cfo: float = 0.02  # carrier offset, cycles per symbol
    phase: float = 1.0  # carrier phase, radians
    delay: float = 0.4  # how late the first sample is, symbols
    clock_ppm: float = 50.0  # how much faster the receiver's sample clock runs
    echo: float = 0.0  # amplitude of a second path, one and a half symbols behind


# ANCHOR: impair
def impair(x, how: Impairments, rng):
    """What the channel and two unsynchronised radios do to the samples."""
    x = np.asarray(x, dtype=complex)
    late = SPS + SPS // 2
    y = np.pad(x, (0, late))
    y[late:] += how.echo * np.exp(2j) * x
    # The receiver samples at its own instants, which drift against the sender's.
    n = np.arange(len(y))
    y = interpolate(y, n * (1 - how.clock_ppm * 1e-6) - how.delay * SPS)
    y = y * np.exp(1j * (2 * np.pi * how.cfo / SPS * n + how.phase))
    return awgn(y, 10 ** (-how.esn0_db / 10), rng)


# ANCHOR_END: impair


# ANCHOR: coarse
def coarse_cfo(samples) -> float:
    """The carrier offset, from the line in the spectrum of the fourth power.

    Raising QPSK or square QAM to the fourth power strips most of the data off and leaves a
    tone at four times the offset. Offsets up to half a symbol rate can be told apart.
    """
    size = 1 << 16
    spectrum = np.abs(np.fft.fft(np.asarray(samples) ** 4, size))
    peak = int(np.argmax(spectrum))
    return float(np.fft.fftfreq(size)[peak] * SPS / 4)


# ANCHOR_END: coarse


# ANCHOR: timing
def first_instant(x) -> float:
    """A first guess at where the pulses peak, from the ripple of the power at the symbol rate.

    This is Oerder and Meyr's estimate. Without it the loop may start halfway between two
    symbols, where its error averages to zero and it can linger for hundreds of symbols.
    """
    power = np.abs(x[: RUN_IN * SPS]) ** 2
    line = power @ np.exp(-2j * np.pi * np.arange(len(power)) / SPS)
    return float(-np.angle(line) / (2 * np.pi) * SPS % SPS)


def recover_timing(samples, gain: float = 0.02):
    """One sample per symbol, taken where the loop believes the pulses peak (Gardner).

    Returns the symbols and, for each, the offset in samples at which it was taken. When the
    instants are right the sample halfway between two symbols that differ is zero on average;
    when they are early or late its sign says which.
    """
    x = np.asarray(samples, dtype=complex)
    x = x / np.sqrt(np.mean(np.abs(x) ** 2) * SPS)  # unit energy per symbol
    out, offsets = [], []
    t, drift, previous = SPS + first_instant(x), 0.0, 0j
    while t < len(x) - 3:
        middle, now = interpolate(x, [max(t - SPS / 2, 1.0), t])
        error = float(np.clip(((now - previous) * np.conj(middle)).real, -1, 1))
        out.append(now)
        offsets.append(t - (len(offsets) + 1) * SPS)
        previous = now
        # Proportional and integral: the integral learns the difference between the clocks.
        drift -= gain * gain / 4 * error
        t += SPS + drift - gain * SPS * error
    return np.array(out), np.array(offsets)


# ANCHOR_END: timing


# ANCHOR: frame
def find_preamble(symbols) -> tuple[int, float]:
    """Where the preamble starts, and how well it matches (0 to 1)."""
    size = len(PREAMBLE)
    match = np.abs(np.correlate(symbols, PREAMBLE, "valid"))
    energy = np.convolve(np.abs(symbols) ** 2, np.ones(size), "valid")
    score = match / np.sqrt(np.maximum(energy, 1e-30) * size)
    start = int(np.argmax(score))
    return start, float(score[start])


# ANCHOR_END: frame


# ANCHOR: equalise
def equalise(symbols, start: int, count: int, points, taps: int = TAPS, track: bool = True):
    """Undo the channel and follow the carrier's phase through the payload.

    The equaliser is a filter on the symbols, first solved by least squares on the preamble
    and then nudged towards each decision (LMS). A loop steers out what phase is left, also
    from the decisions (a Costas loop). With one tap this is only a gain and a phase, and with
    track off nothing moves after the preamble.
    """
    half = taps // 2
    padded = np.pad(symbols, (half, half + len(PREAMBLE) + count))
    rows = np.lib.stride_tricks.sliding_window_view(padded, taps)[start:]
    training = rows[: len(PREAMBLE)]
    # A little ridge keeps the filter from amplifying frequencies the signal hardly uses.
    gram = training.conj().T @ training + 0.01 * len(PREAMBLE) / 64 * np.eye(taps)
    w = np.linalg.solve(gram, training.conj().T @ PREAMBLE)

    out, phases = np.empty(count, complex), np.empty(count)
    phase, speed = 0.0, 0.0
    for k in range(count):
        x = rows[len(PREAMBLE) + k]
        turn = np.exp(1j * phase)
        y = (x @ w) / turn
        out[k], phases[k] = y, phase
        if not track:
            continue
        decided = points[np.argmin(np.abs(points - y))]
        error = float(np.angle(y * np.conj(decided)))
        w += STEP * (decided * turn - x @ w) * x.conj() / max(np.vdot(x, x).real, 1e-30)
        speed += CARRIER[1] * error
        phase += speed + CARRIER[0] * error
    return out, phases


# ANCHOR_END: equalise


@dataclass
class Reception:
    data: bytes
    ok: bool  # the checksum matched
    cfo: float  # carrier offset removed before the loops
    match: float  # how well the preamble matched, 0 to 1
    symbols: np.ndarray  # equalised payload symbols
    raw: np.ndarray  # the same symbols as the matched filter alone gives them
    offsets: np.ndarray  # sampling offset of each symbol, samples
    phases: np.ndarray  # carrier phase the loop removed, per payload symbol
    evm: float  # rms distance to the nearest point, as a fraction


# ANCHOR: receive
def receive(
    samples,
    n_bytes: int,
    bits_per_symbol: int = 2,
    timing: bool = True,
    carrier: bool = True,
    equaliser: bool = True,
    code: str | None = None,
):
    """Recover a frame of n_bytes. Each switch turns one part of the receiver off.

    code must be what the sender used.
    """
    points = points_of(bits_per_symbol)
    x = np.asarray(samples, dtype=complex)
    pulse = rrc()
    cfo = coarse_cfo(np.convolve(x, pulse, "same")) if carrier else 0.0
    x = x * np.exp(-2j * np.pi * cfo / SPS * np.arange(len(x)))
    filtered = np.convolve(x, pulse)

    if timing:
        symbols, offsets = recover_timing(filtered)
    else:
        filtered = filtered / np.sqrt(np.mean(np.abs(filtered) ** 2) * SPS)
        symbols = filtered[::SPS]
        offsets = np.zeros(len(symbols))

    start, match = find_preamble(symbols)
    count = frame_symbols(n_bytes, bits_per_symbol, code)
    out, phases = equalise(symbols, start, count, points, TAPS if equaliser else 1, carrier)

    labels = detect(out, points)
    bits = (labels[:, None] >> np.arange(bits_per_symbol)[::-1]) & 1
    bits = bits.ravel()[: 8 * (n_bytes + 4)]
    if code:
        # Soft bits: how much nearer each symbol is to the points that would make each bit a 1.
        sent = fec.sent_bits(code, 8 * (n_bytes + 4))
        soft = soft_bits(out, np.ones(len(out)), points)[:sent]
        bits = fec.decode(soft, 8 * (n_bytes + 4), code)
    checked = np.packbits(bits ^ _SCRAMBLE[: len(bits)]).tobytes()
    data, check = checked[:-4], checked[-4:]
    evm = float(np.sqrt(np.mean(np.abs(out - points[labels]) ** 2)))

    first = start + len(PREAMBLE)
    raw = np.pad(symbols, (0, first + count))[first : first + count]
    ok = zlib.crc32(data).to_bytes(4, "big") == check
    return Reception(data, ok, cfo, match, out, raw, offsets, phases, evm)


# ANCHOR_END: receive
