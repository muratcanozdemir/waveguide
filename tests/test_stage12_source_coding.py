import numpy as np
import pytest
from stage12_source_coding.signals import (
    entropy,
    huffman_code,
    huffman_decode,
    huffman_encode,
    lzw_decode,
    lzw_encode,
    mean_length,
    mu_law,
    mu_law_inverse,
    quantise,
    sqnr_db,
)


def test_each_bit_of_quantiser_buys_six_db():
    x = np.random.default_rng(0).uniform(-1, 1, 200_000)
    for bits in (4, 8):
        assert sqnr_db(x, quantise(x, bits)) == pytest.approx(6.02 * bits, abs=0.1)


def test_mu_law_helps_quiet_signals():
    x = 0.01 * np.sin(np.linspace(0, 100, 10_000))
    companded = mu_law_inverse(quantise(mu_law(x), 8))
    assert sqnr_db(x, companded) > sqnr_db(x, quantise(x, 8)) + 20
    assert np.allclose(mu_law_inverse(mu_law(x)), x)


def test_huffman_is_prefix_free_within_a_bit_of_entropy():
    rng = np.random.default_rng(1)
    for size in (2, 5, 26):
        p = dict(enumerate(rng.dirichlet(np.ones(size))))
        code = huffman_code(p)
        words = list(code.values())
        assert not any(a != b and b.startswith(a) for a in words for b in words)
        assert sum(2.0 ** -len(w) for w in words) == pytest.approx(1)
        h = entropy(list(p.values()))
        assert h <= mean_length(p, code) < h + 1
        message = rng.integers(0, size, 100).tolist()
        assert huffman_decode(huffman_encode(message, code), code) == message
    assert huffman_code({"a": 1}) == {"a": "0"}
    with pytest.raises(ValueError):
        huffman_decode("1", {"a": "0", "b": "10", "c": "11"})


@pytest.mark.parametrize("data", [b"", b"a", b"aaaaaaa", b"TOBEORNOTTOBEORTOBEORNOT", bytes(range(256)) * 3])
def test_lzw_round_trip(data):
    assert lzw_decode(lzw_encode(data)) == data
