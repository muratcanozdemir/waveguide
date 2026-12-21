import numpy as np
import pytest

from stage02_fourier_series.signals import (
    fourier_coefficients,
    harmonics,
    parseval_power,
    pulse_train,
    spectrum,
    square_wave,
    synthesize,
    triangle_wave,
)


def test_cosine_has_two_lines_of_half_amplitude():
    c = fourier_coefficients(lambda t: 3 * np.cos(2 * np.pi * 2 * t + 0.5), T0=0.5, K=3)
    freqs, amplitude, phase = spectrum(c, T0=0.5)
    assert np.allclose(freqs[amplitude > 1e-6], [-2, 2])
    assert np.allclose(amplitude[[2, 4]], 1.5)
    assert np.allclose(phase[[2, 4]], [-0.5, 0.5])


def test_square_wave_coefficients_match_closed_form():
    K = 9
    c = fourier_coefficients(square_wave, 1.0, K)
    k = harmonics(K)
    expected = np.zeros(2 * K + 1, complex)
    expected[k % 2 == 1] = 2 / (1j * np.pi * k[k % 2 == 1])
    assert np.allclose(c, expected, atol=1e-5)


def test_triangle_wave_falls_off_as_one_over_k_squared():
    c = fourier_coefficients(triangle_wave, 1.0, 5)
    k = harmonics(5)
    odd = k % 2 == 1
    assert np.allclose(c[odd], 4 / (np.pi * k[odd]) ** 2, atol=1e-6)


def test_pulse_train_dc_is_duty_cycle():
    c = fourier_coefficients(lambda t: pulse_train(t, 2.0, 0.25), 2.0, 4)
    assert c[4] == pytest.approx(0.25, abs=1e-3)


def test_synthesis_is_real_and_converges_away_from_jumps():
    t = np.linspace(0.1, 0.4, 50)
    x = synthesize(fourier_coefficients(square_wave, 1.0, 199), 1.0, t)
    assert np.allclose(x.imag, 0, atol=1e-9)
    assert np.allclose(x.real, 1, atol=0.02)


def test_gibbs_overshoot_does_not_vanish():
    t = np.linspace(0, 0.1, 4000)
    for K in (25, 101):
        peak = synthesize(fourier_coefficients(square_wave, 1.0, K), 1.0, t).real.max()
        assert peak == pytest.approx(1.179, abs=0.003)


def test_parseval():
    powers = [parseval_power(fourier_coefficients(square_wave, 1.0, K)) for K in (1, 9, 99)]
    assert powers[0] == pytest.approx(8 / np.pi**2, rel=1e-5)
    assert powers[0] < powers[1] < powers[2] < 1.0


def test_too_few_samples_is_an_error():
    with pytest.raises(ValueError):
        fourier_coefficients(square_wave, 1.0, K=8, samples=16)
