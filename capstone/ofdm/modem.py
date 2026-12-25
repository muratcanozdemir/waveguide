"""The transmitter and receiver.

A frame is a preamble for synchronisation, a training symbol for the channel estimate and
then data symbols, each behind its cyclic prefix. The FFT is unitary and every loaded
subcarrier carries unit energy, so noise of power n0 per sample gives Es/N0 = 1/n0 on each.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from stage11_digital_modulation.signals import constellation
from stage14_error_control.signals import conv_encode, viterbi_decode

N = 64  # FFT size
USED = np.array([k for k in range(-26, 27) if k != 0]) % N
PILOTS = np.array([-21, -7, 7, 21]) % N
DATA = np.array([k for k in USED if k not in PILOTS])
PILOT_VALUES = np.array([1, 1, 1, -1], dtype=complex)

_KNOWN = np.random.default_rng(802)
TRAINING = np.zeros(N, complex)
TRAINING[USED] = _KNOWN.choice([-1, 1], len(USED))
# Only even subcarriers: the preamble's two halves are then identical.
_EVEN = USED[USED % 2 == 0]
PREAMBLE = np.zeros(N, complex)
PREAMBLE[_EVEN] = np.sqrt(len(USED) / len(_EVEN)) * _KNOWN.choice([-1, 1], len(_EVEN))


@dataclass(frozen=True)
class Config:
    bits_per_symbol: int = 2  # 1 is BPSK; 2, 4 and 6 are QAM
    coded: bool = True  # rate 1/2 convolutional code with interleaving
    cp: int = 16  # cyclic prefix, samples
    advance: int = 3  # how far inside the prefix the receiver starts its FFT

    def __post_init__(self):
        if self.bits_per_symbol not in (1, 2, 4, 6):
            raise ValueError("bits_per_symbol must be 1, 2, 4 or 6")
        if not 0 <= self.advance <= self.cp <= N:
            raise ValueError("need 0 <= advance <= cp <= 64")

    @property
    def points(self):
        if self.bits_per_symbol == 1:
            return constellation("psk", 2)
        return constellation("qam", 2**self.bits_per_symbol)

    def symbols(self, n_bits: int) -> int:
        """Data OFDM symbols needed for n_bits of payload."""
        on_air = 2 * (n_bits + 2) if self.coded else n_bits
        return -(-on_air // (len(DATA) * self.bits_per_symbol))

    def frame_length(self, n_bits: int) -> int:
        return (self.symbols(n_bits) + 2) * (N + self.cp)


@dataclass
class Reception:
    bits: np.ndarray
    start: int  # sample where the receiver took the frame to begin
    cfo: float  # carrier offset it removed, in subcarrier spacings
    channel: np.ndarray  # gain of each of the 64 subcarriers
    symbols: np.ndarray  # equalised data symbols, one row per OFDM symbol
    soft: np.ndarray  # for each coded bit, how strongly a 1 was heard rather than a 0


def with_prefix(spectra, cp: int):
    """Frequency-domain rows to time-domain samples, each row behind its cyclic prefix."""
    time = np.fft.ifft(spectra, axis=-1, norm="ortho")
    return np.concatenate([time[..., N - cp :], time], axis=-1).ravel()


# The interleaver writes rows and reads columns, so neighbouring coded bits land on distant
# subcarriers and one faded region does not hit a run of them.
def interleave(x):
    return x.reshape(16, -1).T.ravel()


def deinterleave(x):
    return x.reshape(-1, 16).T.ravel()


SHIFT = 30  # places on the air that each version of a frame moves its bits along


# ANCHOR: transmit
def transmit(bits, config: Config = Config(), version: int = 0):
    """The samples of one frame carrying the given bits.

    Versions carry the same bits on different subcarriers, so that one sent again does not
    meet the same fades.
    """
    bits = np.asarray(bits, dtype=int)
    n_symbols = config.symbols(len(bits))
    width = config.bits_per_symbol
    on_air = np.zeros(n_symbols * len(DATA) * width, dtype=int)
    coded = conv_encode(bits) if config.coded else bits
    on_air[: len(coded)] = coded
    if config.coded:
        on_air = interleave(on_air)
    on_air = np.roll(on_air, version * SHIFT)
    labels = on_air.reshape(-1, width) @ (1 << np.arange(width)[::-1])

    spectra = np.zeros((n_symbols, N), complex)
    spectra[:, DATA] = config.points[labels].reshape(n_symbols, len(DATA))
    spectra[:, PILOTS] = PILOT_VALUES
    return with_prefix(np.vstack([PREAMBLE, TRAINING, spectra]), config.cp)


# ANCHOR_END: transmit


def preamble_metric(samples, config: Config = Config(), floor: float = 0.3):
    """How alike each half symbol is to the next (0 to about 1), and their correlation.

    Stretches with less than floor of the loudest energy score nothing, since there the ratio
    of two small numbers can be anything.
    """
    r = np.asarray(samples, dtype=complex)
    half = N // 2
    pair = np.convolve(np.conj(r[:-half]) * r[half:], np.ones(half), "valid")
    energy = np.convolve(np.abs(r) ** 2, np.ones(N), "valid") / 2
    metric = np.where(energy > floor * energy.max(), np.abs(pair) / np.maximum(energy, 1e-30), 0.0)
    # The preamble holds its level for the length of the prefix, which noise rarely does.
    plateau = max(config.cp, 1)
    return np.convolve(metric, np.ones(plateau) / plateau, "same"), pair


# ANCHOR: synchronise
OFFSETS = np.arange(-1, 1.01, 0.25)  # carrier offsets tried, in subcarrier spacings


def header_match(samples, config: Config = Config()):
    """How well the known start of a frame fits at every sample, for each offset in OFFSETS.

    The preamble and training symbol are correlated with the samples, twisted by each offset
    in turn. Returns the correlations and the same divided by the energy under them, which
    runs from 0 to 1 whatever the level.
    """
    r = np.asarray(samples, dtype=complex)
    known = with_prefix(np.vstack([PREAMBLE, TRAINING]), config.cp)
    if len(r) < len(known):
        r = np.pad(r, (0, len(known) - len(r)))
    size = 1 << int(np.ceil(np.log2(len(r) + 1)))
    twisted = known * np.exp(2j * np.pi / N * np.outer(OFFSETS, np.arange(len(known))))
    product = np.fft.fft(r, size) * np.conj(np.fft.fft(twisted, size, axis=1))
    match = np.abs(np.fft.ifft(product, axis=1))[:, : len(r) - len(known) + 1]
    energy = np.convolve(np.abs(r) ** 2, np.ones(len(known)), "valid")
    scale = np.linalg.norm(known) * np.sqrt(np.maximum(energy, 1e-12 * energy.max() + 1e-30))
    return match, match / scale


def synchronise(samples, config: Config = Config()):
    """Where the frame begins, and the carrier offset in subcarrier spacings (within +-1).

    A search for the whole known start of a frame finds it. The preamble's two halves differ
    only by the phase the offset turns in half a symbol (Schmidl and Cox), which then gives
    the offset exactly.
    """
    r = np.asarray(samples, dtype=complex)
    match, score = header_match(r, config)
    at, peak = np.unravel_index(int(np.argmax(score)), score.shape)
    # An earlier, weaker path is still the one to start at, so that no echo comes before it.
    earliest = max(int(peak) - config.cp // 2, 0)
    start = earliest + int(np.argmax(match[at, earliest : peak + 1] >= 0.6 * match[at, peak]))

    half = N // 2
    part = r[start + config.cp // 2 : start + config.cp + N]
    cfo = float(np.angle(np.vdot(part[:-half], part[half:])) / np.pi) if len(part) > half else 0.0
    return start, cfo


# ANCHOR_END: synchronise


@lru_cache
def _channel_fit(taps: int):
    """The 64 x 52 matrix from the gains seen on loaded subcarriers to the fitted gains."""
    basis = np.exp(-2j * np.pi * np.outer(np.arange(N), np.arange(taps)) / N)
    return basis @ np.linalg.pinv(basis[USED])


def estimate_channel(received_training, taps: int):
    """Least-squares fit of a channel no longer than the prefix to the training symbol.

    Fitting a few delay taps to 52 subcarriers averages out much of the noise, and fills in
    the subcarriers that carry nothing.
    """
    return _channel_fit(taps) @ (received_training[USED] / TRAINING[USED])


def soft_bits(symbols, gains, points):
    """For each bit, how much nearer the nearest point with a 1 is, weighted by |H|^2.

    Divided by the noise power this is the max-log likelihood ratio, positive for a 1.
    """
    width = int(np.log2(len(points)))
    distance = np.abs(symbols[:, None] - points[None, :]) ** 2
    labels = np.arange(len(points))
    soft = np.empty((len(symbols), width))
    for b in range(width):
        one = (labels >> (width - 1 - b)) & 1 == 1
        soft[:, b] = distance[:, ~one].min(axis=1) - distance[:, one].min(axis=1)
    return (soft * np.abs(gains[:, None]) ** 2).ravel()


DETECT = 0.4  # the least score that is taken for a frame


def detect(samples, config: Config = Config()) -> int | None:
    """Where a frame begins, or None if there is none to be heard."""
    if not np.any(samples) or header_match(samples, config)[1].max() < DETECT:
        return None
    return synchronise(samples, config)[0]


# ANCHOR: receive
def receive(
    samples, n_bits: int, config: Config = Config(), start: int | None = None, channel=None, version=0
):
    """Recover n_bits from a frame.

    Passing start skips synchronisation, and passing the true channel (64 gains) skips
    estimation and pilot tracking. Both are for comparing the modem with theory.
    """
    r = np.asarray(samples, dtype=complex)
    cfo = 0.0
    if start is None:
        start, cfo = synchronise(r, config)
        start = max(start - config.advance, 0)
        r = r * np.exp(-2j * np.pi * cfo / N * np.arange(len(r)))

    step = N + config.cp
    count = config.symbols(n_bits) + 2
    needed = start + count * step
    if needed > len(r):
        r = np.pad(r, (0, needed - len(r)))
    blocks = r[start:needed].reshape(count, step)[:, config.cp :]
    spectra = np.fft.fft(blocks, axis=1, norm="ortho")

    data = spectra[2:]
    if channel is None:
        gains = estimate_channel(spectra[1], max(config.cp, 1))
        # Pilots measure the phase that has turned since the training symbol.
        expected = gains[PILOTS] * PILOT_VALUES
        turn = np.angle(data[:, PILOTS] @ np.conj(expected))
        data = data * np.exp(-1j * turn)[:, None]
    else:
        gains = np.asarray(channel, dtype=complex)

    # One complex division per subcarrier undoes the whole multipath channel.
    used_gains = gains[DATA]
    equalised = data[:, DATA] / np.where(used_gains == 0, 1e-12, used_gains)
    soft = soft_bits(equalised.ravel(), np.tile(used_gains, len(data)), config.points)
    soft = np.roll(soft, -version * SHIFT)
    if config.coded:
        soft = deinterleave(soft)[: 2 * (n_bits + 2)]
        bits = viterbi_decode(soft)
    else:
        soft = soft[:n_bits]
        bits = (soft > 0).astype(int)
    return Reception(bits, start, cfo, gains, equalised, soft)


# ANCHOR_END: receive
