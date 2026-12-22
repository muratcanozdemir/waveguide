import numpy as np
import pytest
from stage10_digital_comms.signals import (
    HAMMING_G,
    HAMMING_H,
    ber_bpsk,
    ber_bpsk_rayleigh,
    constellation,
    conv_encode,
    detect,
    hamming_decode,
    hamming_encode,
    ser_psk,
    ser_qam,
    simulate_ser_ber,
    viterbi_decode,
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


def test_hamming_corrects_every_single_error():
    assert not (HAMMING_G @ HAMMING_H.T % 2).any()
    for value in range(16):
        data = np.array([(value >> i) & 1 for i in range(4)])
        word = hamming_encode(data)
        for position in range(7):
            bad = word.copy()
            bad[position] ^= 1
            assert np.array_equal(hamming_decode(bad), data)


def test_hamming_minimum_distance_is_three():
    words = [hamming_encode([(v >> i) & 1 for i in range(4)]) for v in range(1, 16)]
    assert min(w.sum() for w in words) == 3


def test_viterbi_corrects_scattered_errors():
    data = np.random.default_rng(2).integers(0, 2, 60)
    soft = 2.0 * conv_encode(data) - 1
    soft[[3, 30, 31, 90]] *= -1
    assert np.array_equal(viterbi_decode(soft), data)


def test_coding_gain_with_soft_decisions():
    rng = np.random.default_rng(3)
    data = rng.integers(0, 2, 20_000)
    coded = 2.0 * conv_encode(data) - 1
    ebn0 = 10 ** (4 / 10)
    sigma = np.sqrt(1 / (2 * 0.5 * ebn0))  # rate 1/2: each coded bit gets half of Eb
    decoded = viterbi_decode(coded + sigma * rng.standard_normal(len(coded)))
    assert np.mean(decoded != data) < ber_bpsk(ebn0) / 5
