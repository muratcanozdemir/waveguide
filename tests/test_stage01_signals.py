import numpy as np
import pytest

from stage01_signals.signals import (
    complex_exponential,
    fundamental_period,
    is_periodic,
    phasor,
    sinusoid,
    time_reflect,
    time_scale,
    time_shift,
    unit_impulse_discrete,
    unit_step,
)


def test_unit_step_values():
    assert np.allclose(unit_step(np.array([-1.0, 0.0, 2.0])), [0.0, 1.0, 1.0])


def test_discrete_impulse():
    assert np.allclose(unit_impulse_discrete(np.arange(-2, 3)), [0, 0, 1, 0, 0])


def test_complex_exponential_matches_euler():
    t = np.linspace(0, 1, 50)
    x = complex_exponential(t, freq_hz=3.0, phase_rad=0.4, amplitude=2.0)
    assert np.allclose(x, 2.0 * (np.cos(2 * np.pi * 3 * t + 0.4) + 1j * np.sin(2 * np.pi * 3 * t + 0.4)))


def test_sinusoid_is_real_part():
    t = np.linspace(0, 1, 50)
    assert np.allclose(sinusoid(t, 5.0, 0.3), np.real(complex_exponential(t, 5.0, 0.3)))


def test_phasor_magnitude_and_angle():
    X = phasor(freq_hz=1.0, phase_rad=np.pi / 2, amplitude=3.0)
    assert abs(X) == pytest.approx(3.0)
    assert np.angle(X) == pytest.approx(np.pi / 2)


def test_time_shift_delays_signal():
    t = np.linspace(0, 10, 1001)
    x = lambda s: unit_step(s)
    y = time_shift(x, t, t0=2.0)
    assert y[t < 2].max() == 0.0 and y[t > 2.5].min() == 1.0


def test_time_scale_compresses():
    t = np.linspace(0, 2, 2001)
    x = lambda s: np.sin(2 * np.pi * s)
    y = time_scale(x, t, a=2.0)
    assert np.allclose(y, np.sin(4 * np.pi * t))


def test_time_reflect():
    t = np.linspace(-1, 1, 201)
    x = lambda s: unit_step(s)
    assert np.allclose(time_reflect(x, t), unit_step(-t))


def test_fundamental_period_of_sinusoid():
    f = 4.0
    t = np.arange(0, 2.0, 1e-3)
    T = fundamental_period(lambda s: sinusoid(s, f), t)
    assert T == pytest.approx(1 / f, abs=2e-3)
    assert is_periodic(lambda s: sinusoid(s, f), t)


def test_aperiodic_step_has_no_period():
    # Window must contain the step edge: a constant (step on t >= 0 only) is periodic.
    t = np.arange(-1.0, 1.0, 1e-3)
    assert not is_periodic(unit_step, t)


def test_constant_signal_is_periodic_with_any_period():
    t = np.arange(0, 2.0, 1e-3)
    assert is_periodic(lambda s: np.ones_like(s), t)


def test_discrete_period_needs_rational_frequency():
    n = np.arange(0, 100)
    assert fundamental_period(lambda k: np.cos(2 * np.pi * 0.3 * k), n) == 10
    assert fundamental_period(np.cos, n) is None


def test_same_frequency_sinusoids_add_as_phasors():
    t = np.linspace(0, 2, 500)
    X = phasor(1.0, 0.0, 3.0) + phasor(1.0, np.pi / 2, 4.0)
    total = sinusoid(t, 1.0, 0.0, 3.0) + sinusoid(t, 1.0, np.pi / 2, 4.0)
    assert np.allclose(total, sinusoid(t, 1.0, np.angle(X), abs(X)))


def test_impulse_and_step_give_each_other():
    n = np.arange(-5, 6)
    assert np.allclose(unit_impulse_discrete(n), unit_step(n) - unit_step(n - 1))
    assert np.allclose(np.cumsum(unit_impulse_discrete(n)), unit_step(n))


def test_a_constant_is_periodic_without_a_fundamental_period():
    t = np.linspace(0, 10, 1001)
    constant = lambda s: np.full_like(s, 3.0)
    assert fundamental_period(constant, t) is None
    assert is_periodic(constant, t)


def test_a_slow_ramp_on_a_large_offset_is_not_periodic():
    t = np.linspace(0, 10, 1001)
    assert fundamental_period(lambda s: 1000 + 1e-3 * s, t) is None


def test_fundamental_period_of_a_large_signal():
    t = np.linspace(0, 10, 1001)
    assert fundamental_period(lambda s: sinusoid(s, 2.0, amplitude=1e9), t) == pytest.approx(0.5)
