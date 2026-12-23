"""Linear prediction: each sample as a weighted sum of the ones before, plus what is left.

The weights describe the mouth and change slowly; what is left, the residual, is close to the
source. A coder sends the weights and as little of the residual as it can get away with.
"""

from __future__ import annotations

import numpy as np

ORDER = 10  # two weights for each formant up to 4 kHz, and two to spare
FRAME = 160  # samples: 20 ms


# ANCHOR: levinson
def autocorrelation(x, order: int = ORDER):
    windowed = x * np.hamming(len(x))
    r = np.array([windowed[: len(x) - k] @ windowed[k:] for k in range(order + 1)])
    r[0] *= 1.0001  # a little noise keeps the equations well behaved
    r[1:] *= np.exp(-0.5 * (2 * np.pi * 60 / 8000 * np.arange(1, order + 1)) ** 2)
    return r


def levinson(r):
    """Solve the normal equations one order at a time (Levinson and Durbin).

    Returns the reflection coefficients. Each is between -1 and 1, which is what makes the
    filter built from them stable, and what makes them safe to quantise.
    """
    order = len(r) - 1
    a = np.zeros(order + 1)
    a[0] = 1.0
    error = r[0]
    reflections = np.zeros(order)
    if error <= 0:
        return reflections
    for i in range(1, order + 1):
        k = -(r[i] + a[1:i] @ r[i - 1 : 0 : -1]) / error
        a[1 : i + 1] = a[1 : i + 1] + k * a[i - 1 :: -1][:i]
        reflections[i - 1] = k
        error *= 1 - k * k
    return reflections


def predictor(reflections):
    """The filter A(z) = 1 + a1/z + ... that the reflection coefficients stand for."""
    a = np.array([1.0])
    for k in reflections:
        a = np.append(a, 0.0) + k * np.append(0.0, a[::-1])
    return a


# ANCHOR_END: levinson


# ANCHOR: filters
def analyse(x, a, history):
    """The residual: what the predictor did not expect. history is the input before x."""
    longer = np.concatenate([history, x])
    return np.convolve(longer, a)[len(history) : len(longer)]


def synthesise(excitation, a, history):
    """The inverse: drive the all-pole filter 1/A(z). history is the output before."""
    out = list(history)
    weights = a[:0:-1].tolist()
    order = len(weights)
    for e in excitation.tolist():
        out.append(e - sum(w * y for w, y in zip(weights, out[-order:], strict=True)))
    return np.array(out[order:])


# ANCHOR_END: filters
