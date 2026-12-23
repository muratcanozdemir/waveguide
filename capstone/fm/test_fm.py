import numpy as np
import pytest

from fm.rds import OFFSETS, block, crc, encode_name, read_groups, read_name
from fm.receiver import receive
from fm.station import AUDIO_RATE, MPX_RATE, modulate, multiplex, on_air

N = MPX_RATE // 2


def tone(frequency):
    return 0.5 * np.cos(2 * np.pi * frequency * np.arange(N) / MPX_RATE)


def amplitude(x, frequency):
    t = np.arange(len(x)) / AUDIO_RATE
    return 2 * abs(np.mean(x * np.exp(-2j * np.pi * frequency * t)))


def broadcast(pilot=True, seed=1, **how):
    signal = modulate(multiplex(tone(1000), tone(2400), "Radio 42", pilot))
    return receive(on_air(signal, np.random.default_rng(seed), **how))


def test_a_blocks_check_bits_match_its_word():
    bits = block(0x1234, OFFSETS[0])
    value = int("".join(map(str, bits)), 2)
    assert value >> 10 == 0x1234
    assert value & 0x3FF == crc(0x1234) ^ OFFSETS[0]


def test_the_name_is_read_from_bits_starting_anywhere():
    bits = np.tile(encode_name("Radio 42"), 2)[57:]
    assert read_name(read_groups(bits)) == "Radio 42"


def test_a_wrong_bit_costs_its_group_only():
    bits = encode_name("Radio 42")
    bits[30] ^= 1
    assert read_name(read_groups(bits)) == "··dio 42"


@pytest.mark.parametrize(
    "how", [{}, {"error_hz": -20_000}, {"error_hz": 5000, "neighbour_db": 30}, {"cnr_db": 15}]
)
def test_the_two_channels_stay_apart_and_the_name_arrives(how):
    got = broadcast(**how)
    assert got.stereo and got.name == "Radio 42"
    for channel, own, other in ((got.left, 1000, 2400), (got.right, 2400, 1000)):
        assert amplitude(channel, own) == pytest.approx(0.5, abs=0.03)
        assert amplitude(channel, other) < 0.03


def test_without_a_pilot_both_ears_get_the_sum():
    got = broadcast(pilot=False)
    assert not got.stereo
    assert np.array_equal(got.left, got.right)
    assert amplitude(got.left, 1000) == pytest.approx(0.25, abs=0.02)
    assert amplitude(got.left, 2400) == pytest.approx(0.25, abs=0.02)
