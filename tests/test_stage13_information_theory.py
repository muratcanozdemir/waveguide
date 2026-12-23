import numpy as np
import pytest
from stage13_information_theory.signals import (
    bec_capacity,
    binary_entropy,
    bsc_capacity,
    capacity_awgn,
    capacity_water_filling,
    ergodic_capacity_rayleigh,
    min_ebn0,
    mutual_information,
    outage_capacity_rayleigh,
    snr_gap_db,
    spectral_efficiency,
    water_filling,
)


def test_shannon_capacity():
    assert capacity_awgn(1e6, 15e-6, 1e-12) == pytest.approx(4e6)


def test_wideband_limit():
    assert capacity_awgn(1e12, 1.0, 1e-6) == pytest.approx(1 / (1e-6 * np.log(2)), rel=1e-4)


def test_shannon_limit_is_minus_1_59_db():
    assert 10 * np.log10(min_ebn0(1e-6)) == pytest.approx(-1.59, abs=0.01)
    assert min_ebn0(2) == pytest.approx(1.5)


def test_ergodic_capacity_matches_monte_carlo_and_is_below_awgn():
    g = np.random.default_rng(0).exponential(10, 1_000_000)
    assert ergodic_capacity_rayleigh(10) == pytest.approx(np.mean(spectral_efficiency(g)), rel=3e-3)
    assert ergodic_capacity_rayleigh(10) < spectral_efficiency(10)


def test_outage_capacity():
    rate = outage_capacity_rayleigh(10, 0.1)
    g = np.random.default_rng(1).exponential(10, 500_000)
    assert np.mean(spectral_efficiency(g) < rate) == pytest.approx(0.1, abs=2e-3)


def test_water_filling():
    p = water_filling([10.0, 1.0, 0.01], 2.0)
    assert p.sum() == pytest.approx(2)
    assert p[2] == 0
    assert p[0] + 0.1 == pytest.approx(p[1] + 1.0)  # same water level


def test_transmitter_knowledge_helps_most_at_low_snr():
    g = np.random.default_rng(2).exponential(1, 100_000)
    for snr, at_least, at_most in [(0.1, 1.2, 3), (100, 0.999, 1.01)]:
        ratio = capacity_water_filling(snr, g) / np.mean(spectral_efficiency(snr * g))
        assert at_least < ratio < at_most


def test_uncoded_qpsk_gap():
    assert snr_gap_db(2, 1e-5) == pytest.approx(9.59 - 1.76, abs=0.02)


def test_ergodic_capacity_at_very_low_snr():
    snr = np.array([1 / 499.999, 1 / 500.001, 1e-3, 1e-6])
    capacity = ergodic_capacity_rayleigh(snr)
    assert capacity == pytest.approx(snr / np.log(2), rel=3e-3)  # linear at low SNR
    assert capacity[0] / capacity[1] == pytest.approx(500.001 / 499.999, rel=1e-8)  # no step


def test_capacity_of_the_binary_channels():
    for p in (0.0, 0.1, 0.5):
        channel = [[1 - p, p], [p, 1 - p]]
        assert mutual_information([0.5, 0.5], channel) == pytest.approx(bsc_capacity(p), abs=1e-12)
        assert mutual_information([0.3, 0.7], channel) <= bsc_capacity(p) + 1e-12
    erasing = [[0.8, 0.2, 0], [0, 0.2, 0.8]]
    assert mutual_information([0.5, 0.5], erasing) == pytest.approx(bec_capacity(0.2))
    assert binary_entropy(0.5) == 1
