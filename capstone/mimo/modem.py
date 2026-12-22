"""Several antennas on each subcarrier of the OFDM modem.

A frame is one training symbol per transmit antenna and then data symbols. All the antennas
together send unit energy on a subcarrier, so noise of power n0 at each receive antenna gives
Es/N0 = 1/n0 however many there are. Signals are arrays of (antennas x samples).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from ofdm.modem import (
    DATA,
    TRAINING,
    USED,
    N,
    deinterleave,
    estimate_channel,
    interleave,
    soft_bits,
    with_prefix,
)
from ofdm.modem import Config as Ofdm
from stage10_digital_comms.signals import conv_encode, viterbi_decode
from stage12_mimo_cellular.signals import alamouti_decode, alamouti_encode, walsh_codes, zero_forcing

EMPTY = np.setdiff1d(np.arange(N), USED)  # subcarriers that carry nothing but noise
MODES = ("zf", "mmse", "alamouti")


@dataclass(frozen=True)
class Config:
    """mode 'zf' and 'mmse' send a stream per antenna; 'alamouti' sends one over two."""

    mode: str = "zf"
    tx: int = 1
    rx: int = 1
    bits_per_symbol: int = 2
    coded: bool = True
    cp: int = 16

    def __post_init__(self):
        if self.mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}")
        if self.tx not in (1, 2, 4) or self.rx < 1:
            raise ValueError("need 1, 2 or 4 transmit antennas and at least 1 receive antenna")
        if self.mode == "alamouti" and self.tx != 2:
            raise ValueError("Alamouti's code is for 2 transmit antennas")
        if self.mode != "alamouti" and self.rx < self.tx:
            raise ValueError("separating the streams needs rx >= tx")

    @property
    def streams(self) -> int:
        return 1 if self.mode == "alamouti" else self.tx

    @property
    def points(self):
        return Ofdm(bits_per_symbol=self.bits_per_symbol).points

    def symbols(self, n_bits: int) -> int:
        """Data OFDM symbols for n_bits; Alamouti's code needs them in pairs."""
        on_air = 2 * (n_bits + 2) if self.coded else n_bits
        count = -(-on_air // (len(DATA) * self.bits_per_symbol * self.streams))
        return count + count % 2 if self.mode == "alamouti" else count


@dataclass
class Reception:
    bits: np.ndarray
    channel: np.ndarray  # (64 subcarriers x rx x tx)
    noise: float  # estimated n0


# ANCHOR: transmit
def transmit(bits, config: Config):
    """The samples each transmit antenna sends, as (tx x samples)."""
    bits = np.asarray(bits, dtype=int)
    width, streams = config.bits_per_symbol, config.streams
    n_symbols = config.symbols(len(bits))
    on_air = np.zeros(n_symbols * len(DATA) * streams * width, dtype=int)
    coded = conv_encode(bits) if config.coded else bits
    on_air[: len(coded)] = coded
    if config.coded:
        on_air = interleave(on_air)
    labels = on_air.reshape(-1, width) @ (1 << np.arange(width)[::-1])
    values = config.points[labels].reshape(n_symbols, len(DATA), streams)

    spectra = np.zeros((config.tx, n_symbols, N), complex)
    if config.mode == "alamouti":
        for k, subcarrier in enumerate(DATA):
            # A pair of symbols in time on the two antennas, at half power each.
            spectra[:, :, subcarrier] = alamouti_encode(values[:, k, 0])
    else:
        for t in range(config.tx):
            spectra[t][:, DATA] = values[:, :, t] / np.sqrt(config.tx)

    # Every antenna trains at once; Walsh codes over the symbols keep them apart.
    cover = walsh_codes(config.tx)
    training = cover[:, :, None] * TRAINING / np.sqrt(config.tx)
    frame = np.concatenate([training, spectra], axis=1)
    return np.stack([with_prefix(antenna, config.cp) for antenna in frame])


# ANCHOR_END: transmit


# ANCHOR: estimate
def _train(spectra, config: Config):
    """The channel between every pair of antennas, from the training symbols."""
    cover = walsh_codes(config.tx)
    gains = np.empty((N, config.rx, config.tx), complex)
    for r in range(config.rx):
        for t in range(config.tx):
            alone = cover[t] @ spectra[r, : config.tx] / np.sqrt(config.tx)
            gains[:, r, t] = estimate_channel(alone, config.cp)
    return gains


# ANCHOR_END: estimate


# ANCHOR: separate
def _separate(y, H, n0: float, config: Config):
    """One data subcarrier: y is (rx x symbols), H is (rx x tx).

    Returns estimates of the sent points as (symbols x streams) and, for each stream, the
    weight its soft bits deserve: one over the noise left in it.
    """
    if config.mode == "alamouti":
        gain = np.sum(np.abs(H) ** 2, axis=1)  # per receive antenna
        each = np.stack([alamouti_decode(y[r], H[r]) for r in range(config.rx)])
        estimate = gain @ each / gain.sum()
        return estimate[:, None], np.array([gain.sum() / (2 * n0)])
    G = H / np.sqrt(config.tx)
    if config.mode == "zf":
        # Removes the other streams completely, and amplifies noise to do it.
        left = n0 * np.real(np.diag(np.linalg.pinv(G.conj().T @ G)))
        return zero_forcing(y, G).T, 1 / left
    # MMSE leaves a little of the other streams in, where that costs less than the noise.
    W = np.linalg.solve(G.conj().T @ G + n0 * np.eye(config.tx), G.conj().T)
    kept = np.real(np.diag(W @ G))  # each stream comes out shrunk by this much
    return (W @ y).T / kept, kept / (1 - kept)


# ANCHOR_END: separate


def receive(samples, n_bits: int, config: Config, channel=None, noise: float | None = None):
    """Recover n_bits from a frame that starts at the first sample.

    channel (64 x rx x tx) and noise replace the estimates, to compare with theory.
    """
    r = np.atleast_2d(np.asarray(samples, dtype=complex))
    step = N + config.cp
    count = config.tx + config.symbols(n_bits)
    blocks = r[:, : count * step].reshape(config.rx, count, step)[:, :, config.cp :]
    spectra = np.fft.fft(blocks, axis=2, norm="ortho")

    n0 = float(np.mean(np.abs(spectra[:, :, EMPTY]) ** 2)) if noise is None else noise
    n0 = max(n0, 1e-12)
    H = _train(spectra, config) if channel is None else np.asarray(channel, dtype=complex)

    data = spectra[:, config.tx :]
    n_symbols = data.shape[1]
    soft = np.empty((n_symbols, len(DATA), config.streams, config.bits_per_symbol))
    for k, subcarrier in enumerate(DATA):
        estimate, weight = _separate(data[:, :, subcarrier], H[subcarrier], n0, config)
        for s in range(config.streams):
            root = np.full(n_symbols, np.sqrt(weight[s]))
            soft[:, k, s] = soft_bits(estimate[:, s], root, config.points).reshape(n_symbols, -1)
    soft = soft.ravel()
    if config.coded:
        bits = viterbi_decode(deinterleave(soft)[: 2 * (n_bits + 2)])
    else:
        bits = (soft[:n_bits] > 0).astype(int)
    return Reception(bits, H, n0)
