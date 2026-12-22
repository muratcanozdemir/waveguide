import numpy as np
import pytest
from scipy.special import j0
from stage09_propagation.signals import (
    channel_frequency_response,
    classify_channel,
    coherence_bandwidth_hz,
    coherence_time_s,
    correlated_shadowing_db,
    doppler_shift_hz,
    fading_process,
    free_space_path_loss_db,
    log_distance_path_loss_db,
    outage_probability,
    rician_pdf,
    rms_delay_spread,
)


def test_free_space_loss():
    assert free_space_path_loss_db(1000, 2.4e9) == pytest.approx(100.05, abs=0.01)
    assert free_space_path_loss_db(2000, 2.4e9) - free_space_path_loss_db(1000, 2.4e9) == pytest.approx(
        6.02, abs=0.01
    )


def test_log_distance():
    assert log_distance_path_loss_db(100, 2e9, 2.0) == pytest.approx(free_space_path_loss_db(100, 2e9))
    step = log_distance_path_loss_db(1000, 2e9, 3.5) - log_distance_path_loss_db(100, 2e9, 3.5)
    assert step == pytest.approx(35)


def test_shadowing_statistics():
    d = np.arange(0, 200_000, 10.0)
    x = correlated_shadowing_db(d, 8.0, 50.0, np.random.default_rng(0))
    assert x.std() == pytest.approx(8, rel=0.03)
    assert np.mean(x[5:] * x[:-5]) / x.var() == pytest.approx(np.exp(-1), abs=0.03)


def test_outage():
    assert outage_probability(-90, -90, 8) == pytest.approx(0.5)
    assert outage_probability(-82, -90, 8) == pytest.approx(0.1587, abs=1e-4)


def test_delay_spread_and_coherence():
    assert rms_delay_spread([0, 1e-6], [1, 1]) == pytest.approx(0.5e-6)
    assert coherence_bandwidth_hz(0.5e-6) == pytest.approx(400e3)
    f_d = doppler_shift_hz(30, 2e9)
    assert f_d == pytest.approx(200.1, abs=0.1)
    assert coherence_time_s(f_d) == pytest.approx(2.11e-3, abs=1e-5)


def test_classification():
    assert classify_channel(10e3, 1e-4, 1e-6, 100) == ("flat", "slow")
    assert classify_channel(20e6, 1e-2, 1e-6, 100) == ("frequency-selective", "fast")


def test_two_path_channel_has_notches():
    f = np.array([0, 0.5e6, 1e6])
    H = channel_frequency_response([0, 1e-6], [1, 1], f)
    assert np.allclose(np.abs(H), [2, 0, 2], atol=1e-9)


@pytest.mark.parametrize("k", [0.0, 1.0, 10.0, 100.0])
def test_rician_pdf_is_normalised_with_given_power(k):
    r = np.linspace(0, 6, 60001)
    p = rician_pdf(r, k, mean_power=2.0)
    assert np.trapezoid(p, r) == pytest.approx(1, abs=1e-6)
    assert np.trapezoid(r**2 * p, r) == pytest.approx(2, abs=1e-5)


def test_rician_with_zero_k_is_rayleigh():
    r = np.linspace(0, 3, 10)
    assert np.allclose(rician_pdf(r, 0.0), 2 * r * np.exp(-(r**2)))


def test_clarke_fading_has_rayleigh_power_and_bessel_correlation():
    rng = np.random.default_rng(1)
    t = np.arange(20) * 1e-3
    h = np.array([fading_process(t, 50.0, rng) for _ in range(4000)])
    assert np.mean(np.abs(h) ** 2) == pytest.approx(1, rel=0.05)
    corr = np.mean(h * np.conj(h[:, :1]), axis=0)
    assert np.allclose(corr, j0(2 * np.pi * 50 * t), atol=0.06)
    assert np.mean(np.abs(h[:, 0]) ** 2 < 0.1) == pytest.approx(1 - np.exp(-0.1), abs=0.02)
