import numpy as np
import pytest

from stage12_mimo_cellular.signals import (
    alamouti_decode,
    alamouti_encode,
    array_gain,
    assign_channel,
    ber_bpsk_mrc,
    cdma_despread,
    cdma_spread,
    cluster_size,
    co_channel_positions,
    combine_snr,
    complex_gaussian,
    downlink_sir_db,
    ergodic_mimo_capacity,
    erlang_b,
    handoffs,
    mimo_capacity,
    outage_mrc,
    outage_sc,
    reuse_distance,
    sum_rate,
    walsh_codes,
    zero_forcing,
)


@pytest.mark.parametrize("method", ["sc", "egc", "mrc"])
def test_array_gain_matches_simulation(method):
    snr = np.abs(complex_gaussian((300_000, 4), np.random.default_rng(0))) ** 2
    assert combine_snr(snr, method).mean() == pytest.approx(array_gain(method, 4), rel=0.01)


def test_mrc_is_best_and_sc_worst():
    snr = np.abs(complex_gaussian((1000, 3), np.random.default_rng(1))) ** 2
    sc, egc, mrc = (combine_snr(snr, m) for m in ("sc", "egc", "mrc"))
    assert np.all(mrc >= egc - 1e-12) and np.all(mrc >= sc) and sc.mean() < egc.mean()


def test_outage_formulas_match_simulation():
    snr = np.abs(complex_gaussian((400_000, 2), np.random.default_rng(2))) ** 2
    assert np.mean(snr.max(1) < 0.3) == pytest.approx(outage_sc(0.3, 2), rel=0.03)
    assert np.mean(snr.sum(1) < 0.3) == pytest.approx(outage_mrc(0.3, 2), rel=0.03)


def test_mrc_ber_has_diversity_order_L():
    for L in (1, 2, 4):
        ratio = ber_bpsk_mrc(1000, L) / ber_bpsk_mrc(10_000, L)
        assert np.log10(ratio) == pytest.approx(L, abs=0.02)


def test_alamouti_recovers_symbols_without_channel_knowledge_at_transmitter():
    rng = np.random.default_rng(3)
    s = (rng.choice([-1, 1], 20) + 1j * rng.choice([-1, 1], 20)) / np.sqrt(2)
    X = alamouti_encode(s)
    assert np.allclose(np.sum(np.abs(X) ** 2, axis=0), 1)  # total power 1 per channel use
    h = complex_gaussian(2, rng)
    assert np.allclose(alamouti_decode(h @ X, h), s)


def test_zero_forcing_separates_streams():
    rng = np.random.default_rng(4)
    H = complex_gaussian((4, 3), rng)
    x = complex_gaussian((3, 10), rng)
    assert np.allclose(zero_forcing(H @ x, H), x)


def test_mimo_capacity():
    assert mimo_capacity(np.eye(1), 3.0) == pytest.approx(2.0)
    assert mimo_capacity(np.sqrt(2) * np.eye(2), 3.0) == pytest.approx(4.0)
    rng = np.random.default_rng(5)
    one, two, four = (ergodic_mimo_capacity(n, n, 100.0, rng, 500) for n in (1, 2, 4))
    assert two / one == pytest.approx(2, rel=0.15) and four / two == pytest.approx(2, rel=0.1)


def test_walsh_cdma_round_trip():
    codes = walsh_codes(8)
    assert np.array_equal(codes @ codes.T, 8 * np.eye(8))
    bits = np.random.default_rng(6).choice([-1, 1], (8, 5))
    chips = cdma_spread(bits, codes)
    assert all(np.array_equal(cdma_despread(chips, codes[u]), bits[u]) for u in range(8))
    with pytest.raises(ValueError):
        walsh_codes(6)


def test_orthogonal_access_beats_treating_interference_as_noise():
    assert sum_rate("orthogonal", 1, 5) == pytest.approx(sum_rate("cdma", 1, 5))
    assert sum_rate("orthogonal", 10, 5) > sum_rate("cdma", 10, 5)
    assert sum_rate("cdma", 1000, 5) < np.log2(np.e) + 0.01


def test_reuse_geometry():
    assert [cluster_size(1, 0), cluster_size(1, 1), cluster_size(2, 1), cluster_size(2, 2)] == [1, 3, 7, 12]
    for i, j in [(1, 1), (2, 1), (2, 2)]:
        distance = np.abs(co_channel_positions(i, j))
        assert np.allclose(distance, reuse_distance(1.0, cluster_size(i, j)))


def test_sir_improves_with_cluster_size():
    edge = 1j  # a cell vertex
    assert downlink_sir_db(edge, 1, 1) < downlink_sir_db(edge, 2, 1) < downlink_sir_db(edge, 2, 2)
    assert 17 < downlink_sir_db(edge, 2, 1) < 19  # N = 7, about the classic 18 dB


def test_erlang_b():
    assert erlang_b(1.0, 1) == pytest.approx(0.5)
    assert erlang_b(10.0, 15) == pytest.approx(0.0365, abs=5e-4)
    # Trunking efficiency: one big pool blocks less than two halves.
    assert erlang_b(20.0, 30) < erlang_b(10.0, 15)


def test_dynamic_channel_assignment():
    in_use, neighbours = {}, {0: [1], 1: [0, 2], 2: [1]}
    assert assign_channel(0, in_use, neighbours, 2) == 0
    assert assign_channel(1, in_use, neighbours, 2) == 1
    assert assign_channel(1, in_use, neighbours, 2) is None
    assert assign_channel(2, in_use, neighbours, 2) == 0  # reused two cells away


def test_hysteresis_prevents_ping_pong():
    wobble = np.tile([1.0, -1.0], 20)
    rx = np.stack([-80 + wobble, -80 - wobble])
    assert np.count_nonzero(np.diff(handoffs(rx, 0.0))) == 39
    assert np.count_nonzero(np.diff(handoffs(rx, 3.0))) == 0


def test_mrc_outage_keeps_precision_for_small_ratios():
    ratio = np.array([1e-4, 1e-5])
    assert outage_mrc(ratio, 4) == pytest.approx(ratio**4 / 24, rel=1e-3, abs=0)
