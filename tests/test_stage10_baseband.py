import numpy as np
import pytest
from stage10_baseband.signals import (
    eye_traces,
    line_code,
    matched_filter,
    peak_distortion,
    rrc_pulse,
    shape,
    spectrum,
    symbol_samples,
)


def test_line_codes():
    bits = [1, 0, 1, 1]
    assert line_code(bits, "nrz", 2).tolist() == [1, 1, -1, -1, 1, 1, 1, 1]
    assert line_code(bits, "rz", 2).tolist() == [1, 0, -1, 0, 1, 0, 1, 0]
    assert line_code(bits, "manchester", 2).tolist() == [-1, 1, 1, -1, -1, 1, -1, 1]
    assert line_code(bits, "ami", 2).tolist() == [1, 1, 0, 0, -1, -1, 1, 1]
    with pytest.raises(ValueError):
        line_code(bits, "4b5b")


@pytest.mark.parametrize("name", ["manchester", "ami"])
def test_balanced_codes_have_no_dc(name):
    rng = np.random.default_rng(0)
    frequency, power = spectrum(name, rng)
    assert power[0] < 0.05 * power.max()
    assert spectrum("nrz", rng)[1][0] == pytest.approx(spectrum("nrz", rng)[1].max(), rel=0.3)


@pytest.mark.parametrize("beta", [0.25, 0.5, 1.0])
def test_matched_root_raised_cosines_recover_the_symbols(beta):
    pulse = rrc_pulse(beta, 8, span=16)
    assert np.sum(pulse**2) == pytest.approx(1)
    assert peak_distortion(pulse, 8) < 0.05
    symbols = 2 * np.random.default_rng(1).integers(0, 2, 200) - 1
    got = symbol_samples(matched_filter(shape(symbols, pulse, 8), pulse), pulse, 8, len(symbols))
    assert np.allclose(got, symbols, atol=0.05)


def test_matched_filter_noise_keeps_its_variance():
    rng = np.random.default_rng(2)
    pulse = rrc_pulse(0.35, 4)
    assert np.var(matched_filter(rng.standard_normal(200_000), pulse)) == pytest.approx(1, rel=0.02)


def test_eye_traces_are_two_symbols_long():
    assert eye_traces(np.arange(100), 8, 10).shape == (5, 16)
