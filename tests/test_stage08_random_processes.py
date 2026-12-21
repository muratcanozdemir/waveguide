import numpy as np
import pytest

from stage08_random_processes.signals import (
    add_awgn,
    ar1,
    ar1_psd,
    autocorrelation,
    exponential_pdf,
    gaussian_pdf,
    measured_snr_db,
    periodogram,
    q_function,
    rayleigh_pdf,
)


def integral(pdf, grid, power=0):
    return np.trapezoid(grid**power * pdf(grid), grid)


def test_pdfs_have_unit_area_and_right_moments():
    g = np.linspace(-20, 20, 40001)
    assert integral(lambda x: gaussian_pdf(x, 1, 2), g) == pytest.approx(1)
    assert integral(lambda x: gaussian_pdf(x, 1, 2), g, 2) == pytest.approx(5)
    r = np.linspace(0, 40, 40001)
    assert integral(lambda x: rayleigh_pdf(x, 2), r, 1) == pytest.approx(2 * np.sqrt(np.pi / 2))
    assert integral(lambda x: exponential_pdf(x, 3), r, 1) == pytest.approx(3, rel=1e-3)


def test_q_function():
    assert q_function(0) == pytest.approx(0.5)
    assert q_function(1) == pytest.approx(0.158655, rel=1e-5)
    assert q_function(-1) + q_function(1) == pytest.approx(1)


def test_rayleigh_from_two_gaussians_and_exponential_power():
    rng = np.random.default_rng(0)
    a, b = rng.standard_normal((2, 200_000))
    power = a**2 + b**2
    assert power.mean() == pytest.approx(2, rel=0.01)
    assert np.mean(power > 4) == pytest.approx(np.exp(-2), rel=0.02)


def test_ar1_autocorrelation_and_psd():
    x = ar1(200_000, 0.8, np.random.default_rng(1))
    assert np.allclose(autocorrelation(x, 5), 0.8 ** np.arange(6), atol=0.02)
    F, S = periodogram(x, 256)
    inner = slice(1, -1)
    assert np.allclose(S[inner], ar1_psd(F, 0.8)[inner], rtol=0.2)


def test_psd_is_transform_of_autocorrelation():
    F = np.linspace(0, 0.5, 11)
    m = np.arange(-200, 201)
    series = np.cos(2 * np.pi * np.outer(F, m)) @ (0.7 ** np.abs(m))
    assert np.allclose(series, ar1_psd(F, 0.7))


def test_white_noise_is_flat():
    x = np.random.default_rng(2).standard_normal(256_000)
    _, S = periodogram(x, 128)
    assert np.allclose(S[1:-1], 1, atol=0.12)


def test_awgn_reaches_requested_snr():
    x = np.sin(2 * np.pi * 0.01 * np.arange(100_000))
    noisy = add_awgn(x, 7.0, np.random.default_rng(3))
    assert measured_snr_db(x, noisy) == pytest.approx(7.0, abs=0.1)
