"""Three ways from snapshots to directions, and how many transmitters there are."""

from __future__ import annotations

import numpy as np

from doa.array import steering

GRID = np.linspace(-90, 90, 721)  # degrees, every quarter


def covariance(snapshots):
    """How each antenna's signal goes with each other's, averaged over the snapshots."""
    x = np.asarray(snapshots)
    return x @ x.conj().T / x.shape[1]


# ANCHOR: smooth
def smooth(r, size: int):
    """Average the covariance over every run of size neighbouring antennas, and its mirror.

    Transmitters that send the same signal look like one. Each shorter run sees them with a
    different phase between them, so the average tells them apart, at the cost of aperture.
    """
    runs = len(r) - size + 1
    forward = sum(r[i : i + size, i : i + size] for i in range(runs)) / runs
    return (forward + forward[::-1, ::-1].conj()) / 2


# ANCHOR_END: smooth


def count_sources(r, snapshots: int) -> int:
    """The number of transmitters, by the minimum description length (Wax and Kailath).

    Beyond the transmitters, the eigenvalues are all noise and nearly equal. Each extra
    transmitter assumed must explain enough to pay for its parameters.
    """
    values = np.maximum(np.linalg.eigvalsh(r)[::-1], 1e-12)
    size = len(values)
    costs = []
    for k in range(size):
        rest = values[k:]
        unequal = np.log(np.mean(rest)) - np.mean(np.log(rest))  # 0 when all are equal
        costs.append(snapshots * len(rest) * unequal + 0.5 * k * (2 * size - k) * np.log(snapshots))
    return int(np.argmin(costs))


# ANCHOR: spectra
def beamformer(r, angles=GRID):
    """Turn the array towards each angle in turn and measure the power from there."""
    a = steering(angles, len(r))
    return np.real(np.sum(a.conj() * (r @ a), axis=0)) / len(r) ** 2


def capon(r, angles=GRID):
    """Pass each angle unchanged while letting through as little else as possible."""
    a = steering(angles, len(r))
    loaded = r + 1e-9 * np.real(np.trace(r)) * np.eye(len(r))
    return 1 / np.real(np.sum(a.conj() * np.linalg.solve(loaded, a), axis=0))


def music(r, sources: int, angles=GRID):
    """Where the steering vector is at right angles to everything that is only noise.

    The eigenvectors of the smallest eigenvalues hold no signal. The peaks say where the
    transmitters are, but their heights are not powers.
    """
    _, vectors = np.linalg.eigh(r)  # smallest first
    noise = vectors[:, : len(r) - sources]
    a = steering(angles, len(r))
    return 1 / np.maximum(np.sum(np.abs(noise.conj().T @ a) ** 2, axis=0), 1e-12)


# ANCHOR_END: spectra


def peaks(spectrum, count: int, angles=GRID):
    """The angles of the count highest local maxima of spectrum(angles), left to right.

    A MUSIC peak can be far narrower than the grid, so each is searched again finely.
    """
    s = spectrum(angles)
    local = np.flatnonzero((s[1:-1] > s[:-2]) & (s[1:-1] >= s[2:])) + 1
    best = sorted(local, key=lambda i: -s[i])[:count]
    step = angles[1] - angles[0]
    found = []
    for i in best:
        fine = angles[i] + np.linspace(-step, step, 1001)
        found.append(float(fine[np.argmax(spectrum(fine))]))
    return sorted(found)


def estimate(snapshots, method: str = "music", sources: int | None = None, subarray: int | None = None):
    """The directions of the transmitters, and the covariance they were read from.

    With no number of sources given, it is counted. subarray smooths for coherent ones.
    """
    r = covariance(snapshots)
    if subarray:
        r = smooth(r, subarray)
    if sources is None:
        sources = count_sources(r, np.shape(snapshots)[1] * (1 if subarray is None else 2))
    sources = min(sources, len(r) - 1)
    spectra = {
        "beamformer": lambda angles: beamformer(r, angles),
        "capon": lambda angles: capon(r, angles),
        "music": lambda angles: music(r, sources, angles),
    }
    return peaks(spectra[method], sources), r


def bound(angle: float, snr_db: float, antennas: int, snapshots: int) -> float:
    """The Cramér-Rao bound for one transmitter: no unbiased estimate spreads less, degrees."""
    variance = 6 / (snapshots * 10 ** (snr_db / 10) * antennas * (antennas**2 - 1))
    return float(np.degrees(np.sqrt(variance) / (np.pi * np.cos(np.radians(angle)))))
