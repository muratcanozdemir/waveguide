import numpy as np
import pytest

from stage03_fourier_transform.signals import (
    ctft,
    exponential,
    exponential_spectrum,
    inverse_ctft,
    inverse_z,
    laplace_is_stable,
    rational,
    rect,
    rect_spectrum,
    z_is_stable,
)

t = np.linspace(-5, 5, 10001)
f = np.linspace(-3, 3, 61)


def test_rect_transform_is_sinc():
    assert np.allclose(ctft(lambda s: rect(s, 2.0), t, f), rect_spectrum(f, 2.0), atol=1e-5)


def test_exponential_transform():
    grid = np.linspace(0, 20, 200001)
    assert np.allclose(ctft(lambda s: exponential(s, 1.5), grid, f), exponential_spectrum(f, 1.5), atol=1e-5)


def test_inverse_recovers_gaussian():
    g = lambda s: np.exp(-np.pi * s**2)
    wide = np.linspace(-5, 5, 1001)
    X = ctft(g, t, wide)
    assert np.allclose(X, g(wide), atol=1e-8)  # the Gaussian is its own transform
    probe = np.linspace(-2, 2, 21)
    assert np.allclose(inverse_ctft(X, wide, probe), g(probe), atol=1e-8)


def test_time_shift_only_changes_phase():
    shifted = ctft(lambda s: rect(s - 0.7), t, f)
    assert np.allclose(shifted, rect_spectrum(f) * np.exp(-2j * np.pi * f * 0.7), atol=1e-2)


def test_time_scaling():
    assert np.allclose(rect_spectrum(f, 0.5), 0.5 * rect_spectrum(0.5 * f, 1.0))


def test_rational_and_stability():
    assert rational(0.0, [], [-2.0], gain=4.0) == pytest.approx(2.0)
    assert rational(1.0, [1.0], [-2.0]) == 0
    assert laplace_is_stable([-1 + 2j, -1 - 2j]) and not laplace_is_stable([1j])
    assert z_is_stable([0.5, -0.9]) and not z_is_stable([1.0])


def test_inverse_z_of_first_order():
    assert np.allclose(inverse_z([1.0], [1.0, -0.5], 6), 0.5 ** np.arange(6))


def test_inverse_z_matches_partial_fractions():
    # H(z) = 1 / ((1 - 0.5 z^-1)(1 - 0.25 z^-1)) -> 2 (0.5)^n - (0.25)^n
    n = np.arange(8)
    assert np.allclose(inverse_z([1.0], [1.0, -0.75, 0.125], 8), 2 * 0.5**n - 0.25**n)
