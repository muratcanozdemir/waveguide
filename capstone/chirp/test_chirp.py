import numpy as np
import pytest

from chirp.link import chirp, dechirp, decode, encode, impair, payload_symbols, receive, synchronise, transmit

TEXT = bytes(range(20))


def heard(sf=8, snr_db=0.0, cfo=0.0, delay=0, seed=1, coded=True):
    return impair(transmit(TEXT, sf, coded), sf, snr_db, cfo, delay, np.random.default_rng(seed))


@pytest.mark.parametrize("sf", [7, 10])
def test_each_value_dechirps_to_its_own_line(sf):
    for value in (0, 1, 2**sf // 2, 2**sf - 1):
        line = np.abs(dechirp(chirp(value, sf), sf)[0])
        assert line[value] == pytest.approx(2**sf)
        assert np.sum(line > 1e-6) == 1


@pytest.mark.parametrize("sf", [7, 9, 12])
@pytest.mark.parametrize("coded", [True, False])
def test_coding_is_undone(sf, coded):
    values = encode(TEXT, sf, coded)
    assert len(values) == payload_symbols(len(TEXT), sf, coded)
    assert values.max() < 2**sf
    assert decode(values, len(TEXT), sf, coded) == (TEXT, True)


def test_any_one_chirp_can_be_lost():
    values = encode(TEXT, 8)
    for i in range(len(values)):
        damaged = values.copy()
        damaged[i] ^= 0xFF
        assert decode(damaged, len(TEXT), 8) == (TEXT, True)


@pytest.mark.parametrize("sf", [7, 9])
@pytest.mark.parametrize("delay", [0, 1, 77, 400])
@pytest.mark.parametrize("cfo", [-20.0, -0.5, 0.0, 3.3, 20.0])
def test_time_and_frequency_are_told_apart(sf, delay, cfo):
    start, found = synchronise(heard(sf, 10.0, cfo, delay), sf)
    assert start == delay
    assert found == pytest.approx(cfo, abs=0.1)


def test_frames_arrive_from_below_the_noise():
    got = [receive(heard(8, -10, 6.5, 300, seed), len(TEXT), 8) for seed in range(20)]
    assert all(g.ok and g.data == TEXT for g in got)


def test_a_higher_spreading_factor_reaches_further():
    lost = [sum(not receive(heard(sf, -14, 5, 99, s), len(TEXT), sf).ok for s in range(20)) for sf in (8, 10)]
    assert lost[0] > 15 and lost[1] == 0


def test_noise_alone_fails_the_checksum():
    rng = np.random.default_rng(1)
    noise = rng.standard_normal(20_000) + 1j * rng.standard_normal(20_000)
    assert not receive(noise, len(TEXT), 8).ok
