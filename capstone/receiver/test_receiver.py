import numpy as np
import pytest

from receiver import fec
from receiver.link import (
    PREAMBLE,
    SPS,
    Impairments,
    coarse_cfo,
    find_preamble,
    impair,
    interpolate,
    receive,
    rrc,
    transmit,
)

TEXT = bytes(np.random.default_rng(7).integers(0, 256, 200, dtype=np.uint8))


def received(bits_per_symbol=2, seed=1, how=None, code=None, **switches):
    how = how or Impairments()
    samples = impair(transmit(TEXT, bits_per_symbol, code), how, np.random.default_rng(seed))
    return receive(samples, len(TEXT), bits_per_symbol, code=code, **switches)


def test_two_root_raised_cosines_leave_no_interference():
    pulse = np.convolve(rrc(), rrc())
    at_symbols = pulse[len(pulse) // 2 % SPS :: SPS]
    assert np.sort(np.abs(at_symbols))[-1] == pytest.approx(1)
    assert np.sort(np.abs(at_symbols))[-2] < 0.01


def test_cubic_interpolation_is_exact_for_a_cubic():
    n = np.arange(10.0)
    t = np.array([1.25, 4.5, 7.9])
    assert interpolate(n**3 - 2 * n, t) == pytest.approx(t**3 - 2 * t)


@pytest.mark.parametrize("cfo", [-0.2, -0.013, 0.0, 0.07])
def test_the_fourth_power_shows_the_carrier_offset(cfo):
    how = Impairments(cfo=cfo, clock_ppm=0)
    samples = impair(transmit(TEXT), how, np.random.default_rng(1))
    assert coarse_cfo(np.convolve(samples, rrc(), "same")) == pytest.approx(cfo, abs=3e-4)


def test_the_preamble_is_found_where_it_is():
    symbols = np.concatenate([np.ones(37), 0.3j * PREAMBLE, np.ones(20)])
    start, match = find_preamble(symbols)
    assert start == 37
    assert match == pytest.approx(1)


@pytest.mark.parametrize("delay", [0.0, 0.25, 0.5, 0.75])
@pytest.mark.parametrize("clock_ppm", [-200, 200])
def test_any_sampling_instant_and_clock_error_is_recovered(delay, clock_ppm):
    got = received(how=Impairments(delay=delay, clock_ppm=clock_ppm))
    assert got.ok and got.data == TEXT


def test_the_timing_loop_follows_the_clock():
    offsets = received(how=Impairments(clock_ppm=200, esn0_db=40)).offsets[200:]
    slope = np.polyfit(np.arange(len(offsets)), offsets, 1)[0]
    assert slope == pytest.approx(200e-6 * SPS, rel=0.15)


@pytest.mark.parametrize("phase", [0.0, 1.6, 3.1, 4.7])
def test_any_carrier_phase_and_a_large_offset_are_recovered(phase):
    assert received(how=Impairments(phase=phase, cfo=-0.1)).ok


def test_16qam_gets_through_an_echo():
    got = received(4, how=Impairments(esn0_db=28, echo=0.4))
    assert got.ok and got.data == TEXT


@pytest.mark.parametrize("part", ["timing", "carrier", "equaliser"])
def test_each_part_of_the_receiver_is_needed(part):
    # The clock drifts: a fixed offset alone the equaliser could absorb without a timing loop.
    how = Impairments(echo=0.5, delay=0.5, clock_ppm=200)
    assert received(how=how).ok
    assert received(how=how, **{part: False}).evm > 1.5 * received(how=how).evm


@pytest.mark.parametrize("length", [1, 32, 95, 1632])
@pytest.mark.parametrize("rate", ["1/2", "3/4"])
def test_any_length_is_coded_and_mended(length, rate):
    rng = np.random.default_rng(3)
    bits = rng.integers(0, 2, length)
    sent = fec.encode(bits, rate)
    assert len(sent) == fec.sent_bits(rate, length)
    likelihood = 4.0 * (2 * sent - 1)
    likelihood[: len(sent) // 40] *= -1  # a burst of wrong bits
    assert np.array_equal(fec.decode(likelihood, length, rate), bits)


@pytest.mark.parametrize("bits_per_symbol, esn0_db", [(2, 6), (4, 13)])
def test_coded_frames_arrive_where_uncoded_ones_are_lost(bits_per_symbol, esn0_db):
    how = Impairments(esn0_db=esn0_db)
    for seed in range(5):
        assert not received(bits_per_symbol, seed, how).ok
        got = received(bits_per_symbol, seed, how, code="1/2")
        assert got.ok and got.data == TEXT


def test_an_unknown_code_is_refused():
    with pytest.raises(ValueError, match="code must be"):
        transmit(TEXT, 2, "9/10")


def test_noise_alone_fails_the_checksum():
    rng = np.random.default_rng(1)
    noise = rng.standard_normal(6000) + 1j * rng.standard_normal(6000)
    got = receive(noise, len(TEXT))
    assert not got.ok
    assert got.match < 0.6


def test_only_qpsk_and_16qam_are_offered():
    with pytest.raises(ValueError):
        transmit(TEXT, 3)
