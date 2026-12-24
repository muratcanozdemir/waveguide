"""Modulation, coding, synchronisation and demodulation of chirps.

One sample per chip, so the sample rate is the bandwidth and a symbol of spreading factor sf
is 2**sf samples. Signals have unit power, so noise of power n0 per sample is a signal to
noise ratio of 1/n0 in the bandwidth. Carrier offsets are in bins of 1/2**sf cycles per sample.

It follows the ideas of LoRa but is not compatible with it.
"""

from __future__ import annotations

import zlib
from dataclasses import dataclass

import numpy as np
from channel import awgn, carrier_offset
from stage14_error_control.signals import hamming_decode, hamming_encode

PREAMBLE = 8  # plain up-chirps
SFD = 2  # down-chirps after them, which tell time apart from frequency
_WHITEN = np.random.default_rng(868).integers(0, 2, 1 << 12)
# The sixteen Hamming codewords, in the order of the four data bits that each carries.
_WORDS = hamming_encode((np.arange(16)[:, None] >> np.arange(4)[::-1] & 1).ravel()).reshape(16, 7)


# ANCHOR: chirp
def chirp(value: int, sf: int):
    """The up-chirp that carries value: the base chirp, started value chips into its sweep."""
    size = 2**sf
    n = np.arange(size)
    return np.exp(2j * np.pi * (n**2 / (2 * size) + (value / size - 0.5) * n))


def dechirp(samples, sf: int, down: bool = False):
    """The spectrum of each window after the sweep is taken out: a chirp becomes one line."""
    base = chirp(0, sf)
    windows = np.reshape(samples, (-1, 2**sf))
    return np.fft.fft(windows * (base if down else base.conj()), axis=1)


# ANCHOR_END: chirp


def _gray(x):
    return x ^ (x >> 1)


def _ungray(x):
    for shift in (8, 4, 2, 1):
        x = x ^ (x >> shift)
    return x


def payload_symbols(n_bytes: int, sf: int, coded: bool = True) -> int:
    """Chirps needed for n_bytes of data and their checksum."""
    bits = 8 * (n_bytes + 4)
    if not coded:
        return -(-bits // sf)
    codewords = bits // 4
    return 7 * -(-codewords // sf)


# ANCHOR: code
def encode(data: bytes, sf: int, coded: bool = True):
    """The chirp values that carry data and its checksum."""
    checked = data + zlib.crc32(data).to_bytes(4, "big")
    bits = np.unpackbits(np.frombuffer(checked, np.uint8)).astype(int)
    bits = bits ^ _WHITEN[: len(bits)]
    if coded:
        words = hamming_encode(bits).reshape(-1, 7)
        words = np.pad(words, ((0, -len(words) % sf), (0, 0)))
        # Interleave sf codewords over 7 chirps, so that a lost chirp costs each only one bit.
        bits = words.reshape(-1, sf, 7).transpose(0, 2, 1).ravel()
    bits = np.pad(bits, (0, -len(bits) % sf))
    labels = bits.reshape(-1, sf) @ (1 << np.arange(sf)[::-1])
    # Gray: the usual mistake, one bin to the side, then costs one bit.
    return _ungray(labels)


def decode(values, n_bytes: int, sf: int, coded: bool = True):
    """The data and whether its checksum matched."""
    bits = ((_gray(np.asarray(values))[:, None] >> np.arange(sf)[::-1]) & 1).ravel()
    size = 8 * (n_bytes + 4)
    if coded:
        words = bits.reshape(-1, 7, sf).transpose(0, 2, 1).reshape(-1, 7)
        bits = hamming_decode(words[: size // 4].ravel())
    return _checked(bits[:size])


def _checked(bits):
    """The data of the whitened bits, and whether its checksum matched."""
    checked = np.packbits(bits ^ _WHITEN[: len(bits)]).tobytes()
    data, check = checked[:-4], checked[-4:]
    return data, zlib.crc32(data).to_bytes(4, "big") == check


# ANCHOR_END: code


# ANCHOR: soft
def decode_soft(spectra, n_bytes: int, sf: int):
    """As decode(), for a coded frame, from the height of every line of every chirp.

    A bit leans towards 1 by as much as the tallest line whose value has a 1 there exceeds the
    tallest that has a 0. Each codeword is then the one that these leanings favour most, so
    that a doubtful bit gives way to six sure ones.
    """
    lines = np.abs(np.asarray(spectra))
    bit = (_gray(np.arange(2**sf))[:, None] >> np.arange(sf)[::-1]) & 1  # value by bit
    leaning = np.stack([lines[:, b == 1].max(axis=1) - lines[:, b == 0].max(axis=1) for b in bit.T], axis=1)
    words = leaning.reshape(-1, 7, sf).transpose(0, 2, 1).reshape(-1, 7)
    size = 8 * (n_bytes + 4)
    best = np.argmax(words[: size // 4] @ (2 * _WORDS.T - 1), axis=1)
    return _checked((best[:, None] >> np.arange(4)[::-1] & 1).ravel())


# ANCHOR_END: soft


def transmit(data: bytes, sf: int = 7, coded: bool = True):
    """One frame: the preamble, the down-chirps and then the data."""
    preamble = [chirp(0, sf)] * PREAMBLE + [chirp(0, sf).conj()] * SFD
    return np.concatenate(preamble + [chirp(v, sf) for v in encode(data, sf, coded)])


def impair(x, sf: int, snr_db: float, cfo_bins: float, delay: int, rng):
    """The frame after delay samples of nothing, off in frequency and buried in noise."""
    y = np.pad(np.asarray(x, dtype=complex), (delay, 2 * 2**sf))
    y = carrier_offset(y, cfo_bins / 2**sf)
    return awgn(y, 10 ** (-snr_db / 10), rng)


def _signed(value, size: int):
    """value modulo size, in [-size/2, size/2)."""
    return (value + size // 2) % size - size // 2


# ANCHOR: synchronise
def synchronise(samples, sf: int) -> tuple[int, float]:
    """Where the frame begins, and the carrier offset in bins (within a quarter of the band).

    A window on the preamble dechirps to a line whose place is the sum of the timing error and
    the frequency error. A window on a down-chirp gives their difference. Both together give
    each alone.
    """
    r = np.asarray(samples, dtype=complex)
    size = 2**sf
    r = np.pad(r, (0, -len(r) % size + (PREAMBLE + SFD + 2) * size))
    spectra = dechirp(r, sf)
    # Six windows in a row with their power in one bin can only be the preamble.
    power = np.abs(spectra) ** 2
    runs = sum(power[k : len(power) - 6 + k] for k in range(6))
    window, line = np.unravel_index(np.argmax(runs), runs.shape)

    # The preamble repeats, so what turns from one window to the next is the offset's fraction.
    peaks = spectra[window : window + 6, line]
    fraction = float(np.angle(np.sum(peaks[1:] * np.conj(peaks[:-1]))) / (2 * np.pi))
    r = carrier_offset(r, -fraction / size)

    # Move the window back to the start of a chirp, taking the offset to be small for now.
    start = int(window) * size - int(line)
    start += size if start < 0 else 0

    def strongest(at, count, down):
        power = np.abs(dechirp(r[at : at + count * size], sf, down)) ** 2
        total = power.sum(axis=0)
        return int(np.argmax(total)), float(total.max())

    # The down-chirps follow within the next few symbols.
    first = max(range(4, PREAMBLE + 3), key=lambda j: strongest(start + j * size, SFD, True)[1])
    sfd = start + first * size
    up = _signed(strongest(sfd - 3 * size, 2, False)[0], size)
    down = _signed(strongest(sfd, SFD, True)[0], size)
    cfo = (up + down) // 2
    late = (up - down) // 2
    return max(sfd - late - PREAMBLE * size, 0), cfo + fraction


# ANCHOR_END: synchronise


@dataclass
class Reception:
    data: bytes
    ok: bool  # the checksum matched
    start: int  # sample where the receiver took the frame to begin
    cfo: float  # carrier offset it removed, bins
    values: np.ndarray  # the chirp values it decided on
    spectra: np.ndarray  # dechirped magnitude of each payload symbol


# ANCHOR: receive
def receive(
    samples, n_bytes: int, sf: int = 7, coded: bool = True, start=None, cfo: float = 0.0, soft: bool = True
):
    """Recover n_bytes. Passing start and cfo skips synchronisation, to measure what it costs."""
    r = np.asarray(samples, dtype=complex)
    size = 2**sf
    if start is None:
        start, cfo = synchronise(r, sf)
    r = carrier_offset(r, -cfo / size)
    first = start + (PREAMBLE + SFD) * size
    stop = first + payload_symbols(n_bytes, sf, coded) * size
    r = np.pad(r, (0, max(stop - len(r), 0)))
    spectra = np.abs(dechirp(r[first:stop], sf))
    # Each symbol is whichever line is strongest; the phase is never needed.
    values = np.argmax(spectra, axis=1)
    # With a code, how far the other lines fell short says which bits to doubt.
    data, ok = decode_soft(spectra, n_bytes, sf) if soft and coded else decode(values, n_bytes, sf, coded)
    return Reception(data, ok, start, cfo, values, spectra)


# ANCHOR_END: receive
