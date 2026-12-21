import numpy as np

from stage06_sampling.signals import (
    alias_frequency,
    is_aliased,
    linear_interpolate,
    nyquist_rate,
    replica_frequencies,
    sample,
    sinc_reconstruct,
    zero_order_hold,
)


def tone(f):
    return lambda t: np.cos(2 * np.pi * f * t)


def test_nyquist_and_aliasing_decision():
    assert nyquist_rate(4000) == 8000
    assert is_aliased(5000, 8000)
    assert is_aliased(4000, 8000)  # exactly fs = 2f is not enough
    assert not is_aliased(3999, 8000)


def test_alias_frequency_folds():
    assert alias_frequency(3, 10) == 3
    assert alias_frequency(7, 10) == 3
    assert alias_frequency(13, 10) == 3


def test_aliased_tones_have_identical_samples():
    _, a = sample(tone(7), 10, 2)
    _, b = sample(tone(3), 10, 2)
    assert np.allclose(a, b)


def test_sine_at_half_rate_is_lost():
    _, x = sample(lambda t: np.sin(2 * np.pi * 5 * t), 10, 2)
    assert np.allclose(x, 0, atol=1e-12)


def test_replicas():
    assert np.allclose(replica_frequencies(3, 10, 15), [-13, -7, -3, 3, 7, 13])


def test_sinc_reconstruction_between_samples():
    fs = 20.0
    _, x = sample(tone(3), fs, 100)
    t = np.linspace(45, 55, 300)  # far from the ends, where truncation is small
    assert np.allclose(sinc_reconstruct(x, fs, t), tone(3)(t), atol=5e-3)


def test_all_interpolators_pass_through_the_samples():
    fs = 8.0
    t, x = sample(tone(1), fs, 2)
    for reconstruct in (sinc_reconstruct, zero_order_hold, linear_interpolate):
        assert np.allclose(reconstruct(x, fs, t), x)


def test_hold_is_cruder_than_linear():
    fs = 20.0
    _, x = sample(tone(1), fs, 3)
    t = np.linspace(0.5, 2.5, 500)
    error = lambda f: np.max(np.abs(f(x, fs, t) - tone(1)(t)))
    assert error(linear_interpolate) < error(zero_order_hold)
