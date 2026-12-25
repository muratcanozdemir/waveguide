"""The physical layer of 802.11a/g: from the bytes of a frame to samples at 20 MHz.

The numbers here are the standard's, so that frames made by real equipment can be read.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

SAMPLE_RATE = 20e6
N, CP = 64, 16
SYMBOL = N + CP
PILOTS = np.array([-21, -7, 7, 21])
PILOT_VALUES = np.array([1, 1, 1, -1])
DATA = np.array([k for k in range(-26, 27) if k != 0 and k not in PILOTS])
USED = np.array([k for k in range(-26, 27) if k != 0])

# The long training symbol on subcarriers -26 to 26.
_LONG = (
    "++--++-+-++++++--++-+-++++"  # -26 to -1
    "0"
    "+--++-+-+-----++--+-+-++++"  # 1 to 26
)
LONG = np.zeros(N, complex)
LONG[np.arange(-26, 27)] = [{"+": 1, "-": -1, "0": 0}[c] for c in _LONG]
# The short one uses every fourth subcarrier, so it repeats every 16 samples.
SHORT = np.zeros(N, complex)
SHORT[np.arange(-24, 25, 4)] = [1, -1, 1, -1, -1, 1, 0, -1, -1, 1, 1, 1, 1]
SHORT *= (1 + 1j) * np.sqrt(13 / 6)


@dataclass(frozen=True)
class Rate:
    mbps: int
    signal: str  # the four bits of the SIGNAL field that name it
    width: int  # bits a subcarrier
    code: str

    @property
    def coded(self) -> int:
        """Coded bits in a symbol."""
        return len(DATA) * self.width

    @property
    def data(self) -> int:
        """Data bits in a symbol."""
        top, bottom = (int(v) for v in self.code.split("/"))
        return self.coded * top // bottom


RATES = {
    r.mbps: r
    for r in (
        Rate(6, "1101", 1, "1/2"),
        Rate(9, "1111", 1, "3/4"),
        Rate(12, "0101", 2, "1/2"),
        Rate(18, "0111", 2, "3/4"),
        Rate(24, "1001", 4, "1/2"),
        Rate(36, "1011", 4, "3/4"),
        Rate(48, "0001", 6, "2/3"),
        Rate(54, "0011", 6, "3/4"),
    )
}


def points(width: int) -> np.ndarray:
    """The constellation, indexed by its bits read as a number: Gray coded on each axis."""
    if width == 1:
        return np.array([-1, 1], complex)
    half = width // 2
    levels = np.empty(1 << half)
    for i in range(1 << half):
        levels[i ^ (i >> 1)] = 2 * i - (1 << half) + 1
    grid = (levels[:, None] + 1j * levels[None, :]).ravel()
    return grid / np.sqrt(np.mean(np.abs(grid) ** 2))


# ANCHOR: scrambler
def scrambler(state: int, length: int) -> np.ndarray:
    """The bits of the register x^7 + x^4 + 1, started from state."""
    period = np.empty(127, int)
    for i in range(127):
        bit = ((state >> 6) ^ (state >> 3)) & 1
        state = ((state << 1) | bit) & 127
        period[i] = bit
    return np.resize(period, length)


# The pilots change sign from symbol to symbol in the scrambler's own pattern.
POLARITY = 1 - 2 * scrambler(127, 127)
# ANCHOR_END: scrambler


# ANCHOR: code
# The convolutional code of constraint length 7, generators 133 and 171 (octal).
_GENERATORS = (0o133, 0o171)
# Which of each pair of coded bits are sent, over one period of the puncturing pattern.
_KEPT = {"1/2": (1, 1), "2/3": (1, 1, 1, 0), "3/4": (1, 1, 1, 0, 0, 1)}


def _parity(value: int) -> int:
    return bin(value).count("1") & 1


def _kept(code: str, length: int) -> np.ndarray:
    return np.resize(np.array(_KEPT[code], bool), length)


def encode(bits, code: str) -> np.ndarray:
    state, out = 0, []
    for bit in bits:
        register = (int(bit) << 6) | state
        out += [_parity(register & g) for g in _GENERATORS]
        state = register >> 1
    out = np.array(out)
    return out[_kept(code, len(out))]


# A state holds the last six bits, the newest on top. Each state is reached from two others.
_STATES = np.arange(64)
_BEFORE = np.stack([(_STATES << 1) & 63, ((_STATES << 1) & 63) | 1])
_REGISTER = ((_STATES >> 5) << 6) | _BEFORE
_SIGNS = np.stack(
    [2 * np.vectorize(_parity)(_REGISTER & g) - 1 for g in _GENERATORS], axis=-1
)  # (which of the two, state, which generator)


def decode(soft, code: str, ended: bool = True) -> np.ndarray:
    """Viterbi decoding of soft values, positive for a 1. A punctured bit says nothing.

    ended: the last six bits were zeros, so the path finishes in state 0.
    """
    period = np.array(_KEPT[code], bool)
    steps = len(soft) * len(period) // period.sum() // 2
    full = np.zeros(2 * steps)
    full[_kept(code, 2 * steps)] = soft[: _kept(code, 2 * steps).sum()]

    metric = np.full(64, -np.inf)
    metric[0] = 0
    chosen = np.empty((steps, 64), np.uint8)
    for i, pair in enumerate(full.reshape(-1, 2)):
        candidates = metric[_BEFORE] + _SIGNS @ pair
        chosen[i] = candidates[1] > candidates[0]
        metric = candidates.max(axis=0)
    state = 0 if ended else int(np.argmax(metric))
    bits = np.empty(steps, int)
    for i in range(steps - 1, -1, -1):
        bits[i] = state >> 5
        state = _BEFORE[chosen[i, state], state]
    return bits


# ANCHOR_END: code


# ANCHOR: interleave
def interleaver(width: int) -> np.ndarray:
    """Where each coded bit of a symbol goes: apart in frequency, and in turn strong and weak."""
    coded = len(DATA) * width
    s = max(width // 2, 1)
    k = np.arange(coded)
    i = (coded // 16) * (k % 16) + k // 16
    return s * (i // s) + (i + coded - 16 * i // coded) % s


# ANCHOR_END: interleave


def _symbols(coded, width: int, first: int) -> np.ndarray:
    """Coded bits to OFDM symbols with their cyclic prefixes; first numbers the pilots."""
    place = interleaver(width)
    blocks = np.asarray(coded).reshape(-1, len(place))
    sent = np.empty_like(blocks)
    sent[:, place] = blocks
    labels = sent.reshape(len(blocks), len(DATA), width) @ (1 << np.arange(width)[::-1])
    spectra = np.zeros((len(blocks), N), complex)
    spectra[:, DATA] = points(width)[labels]
    spectra[:, PILOTS] = PILOT_VALUES * POLARITY[(first + np.arange(len(blocks))) % 127, None]
    time = np.fft.ifft(spectra) * N / np.sqrt(52)
    return np.hstack([time[:, -CP:], time]).ravel()


def preamble() -> np.ndarray:
    short, long = (np.fft.ifft(x) * N / np.sqrt(52) for x in (SHORT, LONG))
    return np.concatenate([np.resize(short, 160), long[-32:], long, long])


def signal_bits(mbps: int, length: int) -> np.ndarray:
    """The SIGNAL field: the rate, the length in bytes, a parity bit and six zeros."""
    bits = [int(b) for b in RATES[mbps].signal] + [0] + [(length >> i) & 1 for i in range(12)]
    return np.array(bits + [sum(bits) & 1] + [0] * 6)


# ANCHOR: transmit
def transmit(psdu: bytes, mbps: int = 6, seed: int = 93) -> np.ndarray:
    """The samples of one frame, at 20 MHz and about unit power."""
    rate = RATES[mbps]
    if not 1 <= len(psdu) <= 4095:
        raise ValueError("a frame holds 1 to 4095 bytes")
    payload = np.unpackbits(np.frombuffer(psdu, np.uint8), bitorder="little")
    used = 16 + len(payload) + 6  # service, frame, tail
    bits = np.zeros(-(-used // rate.data) * rate.data, int)
    bits[16 : 16 + len(payload)] = payload
    bits ^= scrambler(seed, len(bits))
    bits[16 + len(payload) : used] = 0  # the tail must reach the decoder as zeros
    header = _symbols(encode(signal_bits(mbps, len(psdu)), "1/2"), 1, 0)
    return np.concatenate([preamble(), header, _symbols(encode(bits, rate.code), rate.width, 1)])


# ANCHOR_END: transmit
