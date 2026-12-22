import numpy as np
import pytest

from channel import awgn, carrier_offset, exponential_profile, fading_multipath, rayleigh_taps


def test_profile_has_unit_power_and_decays():
    powers = exponential_profile(8, 2.0)
    assert powers.sum() == pytest.approx(1)
    assert np.all(np.diff(powers) < 0)


def test_static_taps_have_the_asked_powers():
    rng = np.random.default_rng(0)
    taps = np.array([rayleigh_taps([0.7, 0.3], rng) for _ in range(20000)])
    assert np.mean(np.abs(taps) ** 2, axis=0) == pytest.approx([0.7, 0.3], rel=0.03)


def test_fading_without_movement_is_an_ordinary_convolution():
    x = np.random.default_rng(1).standard_normal(50) + 0j
    out = fading_multipath(x, [0.5, 0.5], 0.0, np.random.default_rng(2))
    # An impulse through the same draw shows the gains that were used.
    gains = fading_multipath(np.r_[1.0, np.zeros(49)], [0.5, 0.5], 0.0, np.random.default_rng(2))[:2]
    assert out == pytest.approx(np.convolve(x, gains))


def test_carrier_offset_turns_the_phase():
    assert carrier_offset(np.ones(5), 0.25) == pytest.approx([1, 1j, -1, -1j, 1])


def test_noise_power():
    noisy = awgn(np.zeros(100000), 0.5, np.random.default_rng(3))
    assert np.mean(np.abs(noisy) ** 2) == pytest.approx(0.5, rel=0.02)
