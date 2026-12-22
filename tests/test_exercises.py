"""The numbers in the chapters' exercise solutions agree with the chapter code."""

import numpy as np
import pytest
from stage01_signals import signals as s1
from stage02_fourier_series import signals as s2
from stage03_fourier_transform import signals as s3
from stage04_lti_systems import signals as s4
from stage05_filtering import signals as s5
from stage06_sampling import signals as s6
from stage07_modulation import signals as s7
from stage08_random_processes import signals as s8
from stage09_propagation import signals as s9
from stage10_digital_comms import signals as s10
from stage11_information_theory import signals as s11
from stage12_mimo_cellular import signals as s12


def approx(value, rel=5e-3):
    return pytest.approx(value, rel=rel, abs=1e-12)


def db(x):
    return 10 * np.log10(x)


def test_stage01():
    t = np.linspace(0, 2, 2001)
    x = lambda s: np.cos(10 * np.pi * s) + np.sin(15 * np.pi * s)
    assert s1.fundamental_period(x, t) == approx(0.4)
    assert s1.fundamental_period(lambda n: np.cos(0.4 * np.pi * n), np.arange(100)) == 5
    assert np.allclose(s1.sinusoid(t, 50, np.pi / 2, 2), -2 * np.sin(100 * np.pi * t))


def test_stage02():
    f = lambda t: 1 + 2 * np.cos(2 * np.pi * t) + np.sin(4 * np.pi * t)
    assert np.allclose(s2.fourier_coefficients(f, 1.0, 2), [0.5j, 1, 1, 1, -0.5j])
    c = s2.fourier_coefficients(lambda t: s2.pulse_train(t), 1.0, 4)
    assert np.abs(c[4:]) == pytest.approx([0.25, 0.225, 0.159, 0.075, 0], abs=1e-3)


def test_stage03():
    t, f = np.linspace(-20, 20, 40001), np.array([0.0, 0.3, 1.0])
    assert s3.ctft(lambda s: np.exp(-2 * np.abs(s)), t, f).real == approx(4 / (4 + (2 * np.pi * f) ** 2))
    s = 2j
    assert (s + 3) / ((s + 1) * (s + 2)) == pytest.approx(2 / (s + 1) - 1 / (s + 2))


def test_stage04():
    assert s4.convolve([1, 2, 1], [1, -1]) == pytest.approx([1, 1, -1, -1])
    assert s4.impulse_response([1, 1], [1, -0.5], 4) == pytest.approx([1, 1.5, 0.75, 0.375])
    assert s4.fir_bibo_gain(0.9 ** np.arange(500)) == approx(10)


def test_stage05():
    assert abs(s5.frequency_response([1, 0, -1], 0.25)[0]) == approx(2)
    F = np.linspace(0, 0.5, 11)
    for taps, gain in [
        ([0.5, -0.5], np.sin(np.pi * F)),
        ([0.25, 0.5, 0.25], np.cos(np.pi * F) ** 2),
        ([0.5, 0, -0.5], np.abs(np.sin(2 * np.pi * F))),
    ]:
        assert np.abs(s5.frequency_response(taps, F)) == pytest.approx(gain, abs=1e-12)
    assert np.fft.ifft(np.fft.fft([1, 1], 4) ** 2).real == pytest.approx([1, 2, 1, 0])
    assert np.fft.ifft(np.fft.fft([1, 1], 2) ** 2).real == pytest.approx([2, 2])


def test_stage06():
    assert s6.replica_frequencies(3, 8, 12) == pytest.approx([-11, -5, -3, 3, 5, 11])
    assert [s6.alias_frequency(f, 1000) for f in (200, 700, 1300)] == [200, 300, 300]
    assert s6.alias_frequency(30e3, 48e3) == 18e3
    assert s6.sinc_reconstruct([1, 0, 0], 1, 0.5) == approx(2 / np.pi)
    assert s6.linear_interpolate([1, 0], 1, 0.5) == 0.5


def test_stage07():
    assert s7.am_efficiency(0.5) == approx(1 / 9)


def test_stage08():
    assert s8.q_function(2) == approx(0.023, rel=2e-2)
    assert -174 + db(2e5) + 7 == pytest.approx(-114, abs=0.05)


def test_stage09():
    assert s9.free_space_path_loss_db(100, 900e6) == pytest.approx(71.5, abs=0.05)
    assert s9.log_distance_path_loss_db(100, 900e6, 3.5) == pytest.approx(101.5, abs=0.05)
    assert s9.outage_probability(8, 0, 8) == approx(0.16, rel=1e-2)
    spread = s9.rms_delay_spread([0, 1e-6], [1, 1])
    assert spread == approx(0.5e-6)
    assert s9.coherence_bandwidth_hz(spread) == approx(400e3)
    doppler = s9.doppler_shift_hz(100 / 3.6, 2e9)
    assert doppler == approx(185)
    assert s9.coherence_time_s(doppler) == approx(2.3e-3, rel=1e-2)
    assert s9.classify_channel(20e3, 50e-6, spread, doppler) == ("flat", "slow")
    assert s9.classify_channel(5e6, 0.2e-6, spread, doppler) == ("frequency-selective", "slow")


def test_stage10():
    assert s10.ser_psk(10, 4) == approx(1.6e-3, rel=3e-2)
    assert s10.ber_bpsk_rayleigh(100) == approx(2.5e-3, rel=1e-2)
    points = s10.constellation("psk", 4)
    for h, expected in [(1, 1 - 1j), (1j, -1 - 1j)]:
        chosen = points[s10.detect(np.array([(0.3 - 0.9j) / h]), points)[0]]
        assert chosen == pytest.approx(expected / np.sqrt(2))


def test_stage11():
    assert 2e5 * s11.spectral_efficiency(100) == approx(1.33e6)
    assert db(s11.min_ebn0(4)) == pytest.approx(5.7, abs=0.05)
    assert s11.ergodic_capacity_rayleigh(100) == approx(5.88)
    assert s11.outage_capacity_rayleigh(100, 0.01) == approx(1.0)
    assert s11.snr_gap_db(1, 1e-5) == pytest.approx(9.6, abs=0.05)


def test_stage12():
    assert [s12.combine_snr([4, 9], m) for m in ("sc", "egc", "mrc")] == [9, 12.5, 13]
    assert [s12.array_gain(m, 2) for m in ("sc", "mrc")] == [1.5, 2]
    assert [s12.outage_sc(0.1, L) for L in (1, 2, 4)] == approx([0.095, 0.0091, 8.2e-5], rel=1e-2)
    assert s12.sum_rate("orthogonal", 10, 1) == approx(3.46)
    assert s12.sum_rate("cdma", 10, 1) == approx(1.37)
    assert s12.cluster_size(2, 1) == 7
    assert s12.reuse_distance(1, 7) == approx(4.58)
    assert [db(s12.reuse_distance(1, n) ** 4 / 6) for n in (7, 3)] == approx([18.7, 11.3])
    rx = [[-70, -74, -76, -75, -80], [-75, -72, -73, -76, -72]]
    assert np.count_nonzero(np.diff(s12.handoffs(rx, 0))) == 3
    assert np.count_nonzero(np.diff(s12.handoffs(rx, 3))) == 1
