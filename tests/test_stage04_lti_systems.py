import numpy as np
import pytest

from stage04_lti_systems.signals import (
    convolve,
    convolve_continuous,
    difference_equation,
    fir_bibo_gain,
    first_order_ct_impulse_response,
    iir_is_stable,
    impulse_response,
    is_causal,
    is_linear,
    is_time_invariant,
)


def test_convolve_matches_numpy():
    rng = np.random.default_rng(1)
    x, h = rng.standard_normal(20), rng.standard_normal(7)
    assert np.allclose(convolve(x, h), np.convolve(x, h))
    assert np.allclose(convolve(h, x), convolve(x, h))


def test_impulse_response_of_first_order_recursion():
    assert np.allclose(impulse_response([1.0], [1.0, -0.8], 6), 0.8 ** np.arange(6))


def test_difference_equation_equals_convolution_with_h():
    x = np.random.default_rng(2).standard_normal(30)
    b, a = [1.0, 0.5], [1.0, -0.6]
    h = impulse_response(b, a, 30)
    assert np.allclose(difference_equation(b, a, x), convolve(x, h)[:30])


def test_continuous_convolution_gives_rc_step_response():
    dt, tau = 1e-3, 0.5
    t = np.arange(0, 3, dt)
    y = convolve_continuous(np.ones_like(t), first_order_ct_impulse_response(t, tau), dt)[: len(t)]
    assert np.allclose(y, 1 - np.exp(-t / tau), atol=3e-3)


@pytest.mark.parametrize(
    "system, linear, invariant, causal",
    [
        (lambda x: difference_equation([1, 2], [1, -0.5], x), True, True, True),
        (lambda x: x**2, False, True, True),
        (lambda x: x * np.arange(len(x)), True, False, True),
        (lambda x: np.concatenate([x[1:], [0.0]]), True, False, False),  # y[n] = x[n+1], cut at the end
        (lambda x: x + 1, False, False, True),  # an offset: not zero before the input starts
    ],
)
def test_property_checks(system, linear, invariant, causal):
    assert is_linear(system) == linear
    assert is_time_invariant(system) == invariant
    assert is_causal(system) == causal


def test_stability():
    assert iir_is_stable([1.0, -0.9])
    assert not iir_is_stable([1.0, -1.0])
    assert not iir_is_stable([1.0, 0.0, 1.21])
    assert fir_bibo_gain([0.5, -0.5]) == 1.0
