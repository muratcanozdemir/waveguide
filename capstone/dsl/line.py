"""A twisted pair of copper wires, and the noise at its far end.

The line's resistance, inductance, capacitance and leakage per kilometre give it a chain
matrix; sections and unused branches are joined by multiplying matrices.
"""

from __future__ import annotations

import numpy as np

IMPEDANCE = 100.0  # ohms, of the modems at both ends
BACKGROUND_DBM_HZ = -140.0
FEXT = 7.74e-21  # far-end crosstalk coupling for 49 disturbers, with feet and hertz
FEET_PER_KM = 3280.84


# ANCHOR: primary
def primary(f):
    """R, L, G, C per km of 0.4 mm (26 gauge) pair at frequencies f, hertz."""
    f = np.maximum(np.asarray(f, float), 1.0)
    # The current crowds into the wire's skin as the frequency rises.
    r = (286.17578**4 + 0.14769620 * f**2) ** 0.25
    x = (f / 806_338.63) ** 0.92930728
    inductance = (675.36888e-6 + 488.95186e-6 * x) / (1 + x)
    g = 43e-9 * f**0.70
    return r, inductance, g, 49e-9 * np.ones_like(f)


# ANCHOR_END: primary


# ANCHOR: chain
def section(f, km: float):
    """The chain matrix (A, B, C, D) of a length of line."""
    w = 2 * np.pi * np.maximum(np.asarray(f, float), 1.0)
    r, inductance, g, c = primary(f)
    series, shunt = r + 1j * w * inductance, g + 1j * w * c
    gamma, z0 = np.sqrt(series * shunt), np.sqrt(series / shunt)
    cosh, sinh = np.cosh(gamma * km), np.sinh(gamma * km)
    return cosh, z0 * sinh, sinh / z0, cosh


def branch(f, km: float):
    """An unused length of line hanging from this point, open at its end: a bridged tap."""
    a, _, c, _ = section(f, km)
    one = np.ones_like(a)
    return one, 0 * one, c / a, one


def join(first, second):
    a, b, c, d = first
    e, g, h, i = second
    return a * e + b * h, a * g + b * i, c * e + d * h, c * g + d * i


def transfer(f, km: float, tap_km: float = 0.0, tap_at: float = 0.5):
    """What arrives, relative to a modem plugged straight into the other."""
    if tap_km:
        chain = join(join(section(f, km * tap_at), branch(f, tap_km)), section(f, km * (1 - tap_at)))
    else:
        chain = section(f, km)
    a, b, c, d = chain
    z = IMPEDANCE
    return 2 * z / (a * z + b + c * z * z + d * z)


# ANCHOR_END: chain


def watts_per_hz(dbm_hz):
    return 1e-3 * 10 ** (np.asarray(dbm_hz, float) / 10)


# ANCHOR: noise
def noise_psd(f, km: float, sent_psd, disturbers: int = 0, radios=()):
    """Noise at the receiver, watts per hertz.

    disturbers other pairs in the cable send sent_psd too, and some of it couples across.
    radios are (frequency, dBm/Hz, width) of broadcast stations the wire picks up.
    """
    f = np.asarray(f, float)
    total = watts_per_hz(BACKGROUND_DBM_HZ) * np.ones_like(f)
    if disturbers:
        coupling = FEXT * (disturbers / 49) ** 0.6 * km * FEET_PER_KM * f**2
        total = total + sent_psd * coupling * np.abs(transfer(f, km)) ** 2
    for centre, level, width in radios:
        total = total + watts_per_hz(level) * (np.abs(f - centre) <= width / 2)
    return total


# ANCHOR_END: noise
