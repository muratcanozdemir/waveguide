"""Stage 4 — LTI systems: convolution, difference and differential equations, property tests.

A discrete-time system is a function from an input array to an output array of the same length.
"""

from __future__ import annotations

import numpy as np


def convolve(x, h):
    """y[n] = sum over k of x[k] h[n - k], for finite sequences starting at n = 0."""
    x, h = np.asarray(x, dtype=float), np.asarray(h, dtype=float)
    y = np.zeros(len(x) + len(h) - 1)
    for k, xk in enumerate(x):
        y[k : k + len(h)] += xk * h
    return y


def convolve_continuous(x, h, dt: float):
    """Riemann-sum approximation of y(t) = integral x(tau) h(t - tau) d tau on a grid from t = 0."""
    return convolve(x, h) * dt


def difference_equation(b, a, x):
    """Solve a[0] y[n] = sum b[k] x[n-k] - sum_{k>=1} a[k] y[n-k], starting at rest."""
    x = np.asarray(x, dtype=float)
    y = np.zeros(len(x))
    for n in range(len(x)):
        acc = sum(b[k] * x[n - k] for k in range(len(b)) if n >= k)
        acc -= sum(a[k] * y[n - k] for k in range(1, len(a)) if n >= k)
        y[n] = acc / a[0]
    return y


def impulse_response(b, a, n_samples: int):
    """Response of the difference equation to delta[n]."""
    delta = np.zeros(n_samples)
    delta[0] = 1.0
    return difference_equation(b, a, delta)


def first_order_ct_impulse_response(t, tau: float):
    """h(t) of the RC low-pass tau y'(t) + y(t) = x(t): (1/tau) exp(-t/tau) u(t)."""
    t = np.asarray(t, dtype=float)
    return np.where(t >= 0, np.exp(-np.maximum(t, 0) / tau) / tau, 0.0)


def _inputs(length: int, seed: int):
    rng = np.random.default_rng(seed)
    return rng.standard_normal(length), rng.standard_normal(length)


def is_linear(system, length: int = 32, seed: int = 0) -> bool:
    """Superposition on random inputs. A failure disproves linearity; a pass is only evidence."""
    x1, x2 = _inputs(length, seed)
    return bool(np.allclose(system(2 * x1 - 3 * x2), 2 * system(x1) - 3 * system(x2)))


def is_time_invariant(system, length: int = 32, shift: int = 5, seed: int = 0) -> bool:
    """Delaying the input must delay the output by the same amount (inputs start at rest)."""
    x, _ = _inputs(length, seed)
    delayed = np.concatenate([np.zeros(shift), x[:-shift]])
    y, y_delayed = system(x), system(delayed)
    return bool(np.allclose(y_delayed[shift:], y[:-shift]) and np.allclose(y_delayed[:shift], 0))


def is_causal(system, length: int = 32, seed: int = 0) -> bool:
    """Changing the input after n0 must not change the output up to n0."""
    x, other = _inputs(length, seed)
    for n0 in range(length - 1):
        changed = np.concatenate([x[: n0 + 1], other[n0 + 1 :]])
        if not np.allclose(system(x)[: n0 + 1], system(changed)[: n0 + 1]):
            return False
    return True


def fir_bibo_gain(h) -> float:
    """sum |h[n]|: the largest output magnitude for inputs bounded by 1."""
    return float(np.sum(np.abs(h)))


def iir_is_stable(a) -> bool:
    """A causal difference equation is BIBO stable if the roots of A(z) are inside the unit circle.

    Assumes B(z) does not cancel any root of A(z).
    """
    return bool(np.all(np.abs(np.roots(a)) < 1))
