"""Stage 16 — diversity combining, MIMO, multiple access and cellular geometry."""

from __future__ import annotations

from math import comb

import numpy as np

# SciPy is imported where it is used: the browser demos then need not download it.


def complex_gaussian(shape, rng):
    """Unit-power circular complex Gaussian samples: Rayleigh fading gains."""
    return (rng.standard_normal(shape) + 1j * rng.standard_normal(shape)) / np.sqrt(2)


# --- Diversity -----------------------------------------------------------------------


def combine_snr(branch_snr, method: str):
    """Output SNR of 'sc', 'egc' or 'mrc'. The last axis holds the branches (equal noise)."""
    g = np.asarray(branch_snr, dtype=float)
    if method == "sc":
        return g.max(axis=-1)
    if method == "mrc":
        return g.sum(axis=-1)
    if method == "egc":
        return np.sqrt(g).sum(axis=-1) ** 2 / g.shape[-1]
    raise ValueError(f"unknown method {method!r}")


def array_gain(method: str, L: int) -> float:
    """Mean output SNR over mean branch SNR for i.i.d. Rayleigh branches."""
    if method == "sc":
        return sum(1 / k for k in range(1, L + 1))
    if method == "mrc":
        return float(L)
    if method == "egc":
        return 1 + (L - 1) * np.pi / 4
    raise ValueError(f"unknown method {method!r}")


def outage_sc(ratio, L: int):
    """P(output < threshold) for selection combining; ratio = threshold / mean branch SNR."""
    return (-np.expm1(-np.asarray(ratio, dtype=float))) ** L


def outage_mrc(ratio, L: int):
    """The same for maximal ratio combining (a gamma distribution with L degrees)."""
    from scipy.special import gammainc

    return gammainc(L, np.asarray(ratio, dtype=float))


def ber_bpsk_mrc(mean_snr, L: int):
    """BPSK with L-branch MRC over i.i.d. Rayleigh fading, per-branch mean SNR."""
    mu = np.sqrt(np.asarray(mean_snr, dtype=float) / (1 + np.asarray(mean_snr, dtype=float)))
    return ((1 - mu) / 2) ** L * sum(comb(L - 1 + k, k) * ((1 + mu) / 2) ** k for k in range(L))


# --- MIMO ----------------------------------------------------------------------------


def alamouti_encode(symbols):
    """Pairs (s1, s2) to a (2 antennas x n) block: [s1, -s2*] and [s2, s1*], at half power each."""
    s = np.asarray(symbols, dtype=complex).reshape(-1, 2)
    first = np.stack([s[:, 0], -np.conj(s[:, 1])], axis=1).ravel()
    second = np.stack([s[:, 1], np.conj(s[:, 0])], axis=1).ravel()
    return np.stack([first, second]) / np.sqrt(2)


def alamouti_decode(received, h):
    """Linear combining for one receive antenna; h = (h1, h2) is constant over each pair.

    Returns symbol estimates scaled to the transmitted constellation.
    """
    r = np.asarray(received, dtype=complex).reshape(-1, 2)
    h1, h2 = h
    s1 = np.conj(h1) * r[:, 0] + h2 * np.conj(r[:, 1])
    s2 = np.conj(h2) * r[:, 0] - h1 * np.conj(r[:, 1])
    return np.sqrt(2) * np.stack([s1, s2], axis=1).ravel() / (np.abs(h1) ** 2 + np.abs(h2) ** 2)


def zero_forcing(received, H):
    """Spatial multiplexing receiver: undo H with its pseudo-inverse. Columns are channel uses."""
    return np.linalg.pinv(H) @ received


def mimo_capacity(H, snr: float) -> float:
    """log2 det(I + (snr / Nt) H H^*) bit/s/Hz: equal power, channel unknown at the transmitter."""
    H = np.asarray(H)
    nr, nt = H.shape
    return float(np.linalg.slogdet(np.eye(nr) + snr / nt * H @ H.conj().T)[1] / np.log(2))


def ergodic_mimo_capacity(nt: int, nr: int, snr: float, rng, trials: int = 2000) -> float:
    return float(np.mean([mimo_capacity(complex_gaussian((nr, nt), rng), snr) for _ in range(trials)]))


# --- Multiple access -----------------------------------------------------------------


def walsh_codes(n: int):
    """n orthogonal +-1 spreading codes of length n (a power of two), one per row."""
    if n < 1 or n & (n - 1):
        raise ValueError("n must be a power of two")
    codes = np.array([[1]])
    while len(codes) < n:
        codes = np.block([[codes, codes], [codes, -codes]])
    return codes


def cdma_spread(bits, codes):
    """bits is (users x symbols) of +-1. Returns the summed chip sequence."""
    return np.einsum("us,uc->sc", bits, codes).ravel()


def cdma_despread(chips, code):
    """Correlate with one user's code to recover that user's symbols."""
    return chips.reshape(-1, len(code)) @ code / len(code)


def sum_rate(scheme: str, users: int, snr: float) -> float:
    """Total bit/s/Hz for equal users on an uplink, each with full-band SNR snr.

    'orthogonal' is FDMA or TDMA with the whole power budget used in its share;
    'cdma' decodes every user treating the others as noise.
    """
    if scheme == "orthogonal":
        return float(np.log2(1 + users * snr))
    if scheme == "cdma":
        return float(users * np.log2(1 + snr / (1 + (users - 1) * snr)))
    raise ValueError(f"unknown scheme {scheme!r}")


# --- Cellular ------------------------------------------------------------------------


def cluster_size(i: int, j: int) -> int:
    """Hexagonal cluster sizes: N = i^2 + i j + j^2."""
    return i * i + i * j + j * j


def reuse_distance(cell_radius: float, N: int) -> float:
    """Distance between centres of nearest co-channel cells: D = R sqrt(3 N)."""
    return cell_radius * np.sqrt(3 * N)


def co_channel_positions(i: int, j: int, cell_radius: float = 1.0):
    """The six first-tier co-channel cell centres, as complex numbers."""
    a1 = np.sqrt(3) * cell_radius  # to a neighbouring cell
    a2 = a1 * np.exp(1j * np.pi / 3)
    first = i * a1 + j * a2
    return first * np.exp(1j * np.pi / 3 * np.arange(6))


def downlink_sir_db(user: complex, i: int, j: int, exponent: float = 4.0) -> float:
    """SIR at a user (cell centre at 0, radius 1) from the first tier of co-channel base stations."""
    signal = abs(user) ** -exponent
    interference = np.sum(np.abs(co_channel_positions(i, j) - user) ** -exponent)
    return float(10 * np.log10(signal / interference))


def erlang_b(traffic: float, channels: int) -> float:
    """Blocking probability for offered traffic (erlangs) on a number of channels."""
    b = 1.0
    for n in range(1, channels + 1):
        b = traffic * b / (n + traffic * b)
    return b


def assign_channel(cell: int, in_use: dict, neighbours: dict, channels: int):
    """Dynamic channel assignment: the lowest channel unused in the cell and its neighbours.

    Records it in in_use and returns it, or returns None (blocked).
    """
    busy = set().union(*(in_use.get(c, set()) for c in [cell, *neighbours.get(cell, [])]))
    for channel in range(channels):
        if channel not in busy:
            in_use.setdefault(cell, set()).add(channel)
            return channel
    return None


def handoffs(rx_dbm, hysteresis_db: float):
    """Serving base station over time from a (stations x time) array of received powers.

    A handoff happens only when another station is stronger by more than the hysteresis.
    """
    rx = np.asarray(rx_dbm, dtype=float)
    serving = np.empty(rx.shape[1], dtype=int)
    current = int(np.argmax(rx[:, 0]))
    for t in range(rx.shape[1]):
        best = int(np.argmax(rx[:, t]))
        if rx[best, t] > rx[current, t] + hysteresis_db:
            current = best
        serving[t] = current
    return serving
