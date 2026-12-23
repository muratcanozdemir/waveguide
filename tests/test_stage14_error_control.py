import numpy as np
import pytest
from stage11_digital_modulation.signals import ber_bpsk
from stage14_error_control.signals import (
    GF16,
    GF256,
    HAMMING_G,
    HAMMING_H,
    bch_decode,
    bch_encode,
    bch_generator,
    block_deinterleave,
    block_interleave,
    conv_encode,
    hamming_decode,
    hamming_distance,
    hamming_encode,
    minimum_distance,
    rs_decode,
    rs_encode,
    secded_decode,
    secded_encode,
    viterbi_decode,
)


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


@pytest.mark.parametrize("r", [3, 4, 5])
def test_secded_corrects_one_error_and_detects_two(r):
    data = np.random.default_rng(r).integers(0, 2, 2**r - r - 1)
    word = secded_encode(data, r)
    got, status = secded_decode(word)
    assert status == "ok" and np.array_equal(got, data)
    for i in range(2**r):
        bad = word.copy()
        bad[i] ^= 1
        got, status = secded_decode(bad)
        assert status == "corrected" and np.array_equal(got, data)
        for j in range(i + 1, 2**r):
            worse = bad.copy()
            worse[j] ^= 1
            assert secded_decode(worse)[1] == "detected"


@pytest.mark.parametrize("field", [GF16, GF256], ids=["GF16", "GF256"])
def test_field_has_inverses(field):
    assert sorted(field.exp[: field.order]) == list(range(1, field.order + 1))
    for a in range(1, field.order + 1):
        assert field.mul(a, field.div(1, a)) == 1
    with pytest.raises(ZeroDivisionError):
        field.div(1, 0)


def test_reed_solomon_within_its_bound():
    rng = np.random.default_rng(4)
    for _ in range(400):
        n_parity = int(rng.integers(1, 20))
        message = rng.integers(0, 256, int(rng.integers(1, 256 - n_parity)))
        word = rs_encode(message, n_parity)
        f = int(rng.integers(0, min(n_parity, len(word)) + 1))
        e = int(rng.integers(0, min((n_parity - f) // 2, len(word) - f) + 1))
        places = rng.choice(len(word), e + f, replace=False)
        bad = word.copy()
        bad[places] ^= rng.integers(1, 256, e + f)
        assert np.array_equal(rs_decode(bad, n_parity, erasures=places[:f]), message)


def test_reed_solomon_accepts_erasures_that_were_right():
    message = np.arange(20)
    assert np.array_equal(rs_decode(rs_encode(message, 4), 4, erasures=[0, 5]), message)


def test_reed_solomon_refuses_what_it_cannot_decode():
    rng = np.random.default_rng(5)
    word = rs_encode(rng.integers(0, 256, 100), 16)
    bad = word.copy()
    bad[:40] ^= rng.integers(1, 256, 40)
    with pytest.raises(ValueError):
        rs_decode(bad, 16)
    with pytest.raises(ValueError):
        rs_decode(word, 16, erasures=range(17))
    with pytest.raises(ValueError):
        rs_encode(np.zeros(250), 6)


@pytest.mark.parametrize("t, k", [(1, 11), (2, 7), (3, 5)])
def test_bch_corrects_up_to_t_errors(t, k):
    assert 16 - len(bch_generator(t)) == k
    assert set(bch_generator(t)) <= {0, 1}
    rng = np.random.default_rng(t)
    for _ in range(200):
        message = rng.integers(0, 2, k)
        word = bch_encode(message, t)
        word[rng.choice(15, int(rng.integers(0, t + 1)), replace=False)] ^= 1
        assert np.array_equal(bch_decode(word, t), message)


def test_minimum_distances():
    assert minimum_distance(HAMMING_G) == 3
    for t, k in [(1, 11), (2, 7), (3, 5)]:
        rows = [bch_encode(row, t) for row in np.eye(k, dtype=int)]
        assert minimum_distance(rows) == 2 * t + 1
    assert hamming_distance([1, 0, 1, 1], [0, 0, 1, 0]) == 2


def test_interleaver_spreads_a_burst():
    x = np.arange(28)
    assert np.array_equal(block_deinterleave(block_interleave(x, 4), 4), x)
    burst = block_interleave(x, 4)[8:12]  # four neighbours on the channel
    assert len(set(burst // 7)) == 4  # one in each row
