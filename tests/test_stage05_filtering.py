import numpy as np
import pytest

from stage05_filtering.signals import (
    bandpass,
    continuous_response,
    filter_frequency,
    filter_time,
    frequency_response,
    highpass,
    lowpass,
    moving_average,
)


def gain(h, F):
    return np.abs(frequency_response(h, F))


def test_two_point_average_response():
    F = np.linspace(0, 0.5, 11)
    assert np.allclose(frequency_response([0.5, 0.5], F), np.exp(-1j * np.pi * F) * np.cos(np.pi * F))


def test_moving_average_nulls():
    assert np.allclose(gain(moving_average(4), [0.25, 0.5]), 0, atol=1e-12)
    assert gain(moving_average(4), 0)[0] == pytest.approx(1)


@pytest.mark.parametrize(
    "h, passed, stopped",
    [
        (lowpass(0.15, 101), [0, 0.1], [0.2, 0.4]),
        (highpass(0.25, 101), [0.35, 0.5], [0, 0.15]),
        (bandpass(0.15, 0.3, 101), [0.2, 0.25], [0.05, 0.4]),
    ],
)
def test_pass_and_stop_bands(h, passed, stopped):
    assert np.allclose(gain(h, passed), 1, atol=0.01)
    assert np.all(gain(h, stopped) < 0.01)


def test_symmetric_taps_give_linear_phase():
    F = np.linspace(0, 0.1, 20)
    h = lowpass(0.2, 31)
    assert np.allclose(np.angle(frequency_response(h, F) * np.exp(2j * np.pi * F * 15)), 0, atol=1e-9)


def test_even_length_highpass_is_rejected():
    with pytest.raises(ValueError):
        highpass(0.2, 10)


def test_time_and_frequency_filtering_agree():
    x = np.random.default_rng(3).standard_normal(200)
    h = lowpass(0.1, 33)
    assert np.allclose(filter_time(x, h), filter_frequency(x, h))


def test_sinusoid_is_scaled_and_shifted_by_the_response():
    fs, f = 1000.0, 50.0
    t = np.arange(400) / fs
    h = moving_average(8)
    H = continuous_response(h, f, fs)[0]
    y = filter_time(np.cos(2 * np.pi * f * t), h)[: len(t)]
    expected = abs(H) * np.cos(2 * np.pi * f * t + np.angle(H))
    assert np.allclose(y[len(h) :], expected[len(h) :])
