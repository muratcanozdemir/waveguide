import numpy as np
import pytest
from stage11_digital_modulation.signals import (
    ber_bpsk,
    ber_bpsk_rayleigh,
    ber_dbpsk,
    ber_fsk,
    complex_noise,
    constellation,
    detect,
    dpsk_demodulate,
    dpsk_modulate,
    fsk_waveform,
    ser_psk,
    ser_qam,
    simulate_fsk,
    simulate_ser_ber,
)


@pytest.mark.parametrize(
    "scheme, M", [("psk", 2), ("psk", 4), ("psk", 8), ("qam", 4), ("qam", 16), ("qam", 64)]
)
def test_unit_energy_and_gray_labels(scheme, M):
    points = constellation(scheme, M)
    assert np.mean(np.abs(points) ** 2) == pytest.approx(1)
    distance = np.abs(points[:, None] - points[None, :])
    nearest = distance[distance > 1e-9].min()
    for i, j in zip(*np.nonzero(np.isclose(distance, nearest)), strict=True):
        assert bin(i ^ j).count("1") == 1
    assert np.array_equal(detect(points, points), np.arange(M))


def test_bad_constellations():
    with pytest.raises(ValueError):
        constellation("qam", 8)
    with pytest.raises(ValueError):
        constellation("fsk", 2)


@pytest.mark.parametrize("scheme, M, ebn0_db", [("psk", 2, 4), ("psk", 4, 4), ("psk", 8, 8), ("qam", 16, 8)])
def test_simulation_matches_theory(scheme, M, ebn0_db):
    esn0 = np.log2(M) * 10 ** (ebn0_db / 10)
    theory = ser_psk(esn0, M) if scheme == "psk" else ser_qam(esn0, M)
    ser, ber = simulate_ser_ber(constellation(scheme, M), ebn0_db, 200_000, np.random.default_rng(0))
    assert ser == pytest.approx(theory, rel=0.05)
    assert ber == pytest.approx(ser / np.log2(M), rel=0.1)


def test_bpsk_reference_point():
    assert ber_bpsk(10**0.96) == pytest.approx(1e-5, rel=0.05)  # 9.6 dB


def test_rayleigh_fading_ber():
    _, ber = simulate_ser_ber(constellation("psk", 2), 10, 200_000, np.random.default_rng(1), rayleigh=True)
    assert ber == pytest.approx(ber_bpsk_rayleigh(10), rel=0.05)
    assert ber_bpsk_rayleigh(1000) == pytest.approx(1 / 4000, rel=0.01)


def test_noncoherent_and_differential_error_rates_match_theory():
    rng = np.random.default_rng(6)
    assert simulate_fsk(8, 400_000, rng) == pytest.approx(ber_fsk(10**0.8), rel=0.05)
    bits = rng.integers(0, 2, 400_000)
    sent = dpsk_modulate(bits)
    turned = sent * np.exp(1.234j) + complex_noise(len(sent), 10**-0.7, rng)  # unknown phase
    assert np.mean(dpsk_demodulate(turned) != bits) == pytest.approx(ber_dbpsk(10**0.7), rel=0.07)


def test_fsk_waveform_has_constant_envelope_and_continuous_phase():
    x = fsk_waveform([1, 0, 0, 1], samples_per_bit=64)
    assert np.allclose(np.abs(x), 1)
    assert np.abs(np.diff(np.unwrap(np.angle(x)))).max() < 0.3
