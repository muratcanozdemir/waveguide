import numpy as np
import pytest
from stage07_modulation.signals import (
    am_efficiency,
    am_modulate,
    dsb_sc_modulate,
    envelope_detect,
    spectrum,
    synchronous_demodulate,
)

fs, fc, fm = 100_000.0, 5_000.0, 100.0
t = np.arange(2000) / fs  # two message periods
m = np.cos(2 * np.pi * fm * t)


def lines(x):
    f, a = spectrum(x, fs)
    return {float(fi): float(round(ai, 6)) for fi, ai in zip(f, a, strict=True) if ai > 1e-6}


def test_am_spectrum_is_carrier_plus_two_sidebands():
    assert lines(am_modulate(m, t, fc, index=0.8)) == {fc - fm: 0.4, fc: 1.0, fc + fm: 0.4}


def test_dsb_sc_has_no_carrier():
    assert lines(dsb_sc_modulate(m, t, fc)) == {fc - fm: 0.5, fc + fm: 0.5}


def test_synchronous_detection_recovers_the_message():
    s = am_modulate(m, t, fc, index=1.5)  # over-modulated is fine for synchronous detection
    assert np.allclose(synchronous_demodulate(s, t, fs, fc, 500), 1 + 1.5 * m)


def test_phase_error_scales_the_output():
    s = dsb_sc_modulate(m, t, fc)
    out = synchronous_demodulate(s, t, fs, fc, 500, phase_error=np.pi / 3)
    assert np.allclose(out, 0.5 * m)


def test_envelope_detector_follows_am():
    s = am_modulate(m, t, fc, index=0.5)
    out = envelope_detect(s, fs, time_constant=2e-3)
    assert np.max(np.abs(out - (1 + 0.5 * m))[100:]) < 0.16


def test_envelope_detector_fails_when_over_modulated():
    s = am_modulate(m, t, fc, index=2.0)
    out = envelope_detect(s, fs, time_constant=2e-3)
    assert np.max(np.abs(out - (1 + 2 * m))[100:]) > 0.5


def test_efficiency():
    assert am_efficiency(1.0) == pytest.approx(1 / 3)
    s = am_modulate(m, t, fc, index=0.8)
    carrier = am_modulate(m, t, fc, index=0.0)
    assert am_efficiency(0.8) == pytest.approx(1 - np.mean(carrier**2) / np.mean(s**2))
