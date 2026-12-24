import numpy as np
import pytest

from fm.rds import OFFSETS, block, bursts, crc, encode_name, read_groups, read_name, read_text, syndrome
from fm.receiver import receive
from fm.station import AUDIO_RATE, MPX_RATE, PILOT, lowpass, modulate, multiplex, on_air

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


def test_every_short_burst_has_a_syndrome_of_its_own():
    table = bursts(2)
    assert len(table) == 26 + 25
    sent = int("".join(map(str, block(0xBEEF, OFFSETS[2]))), 2)
    for pattern in table.values():
        assert table[syndrome(sent ^ pattern, OFFSETS[2])] == pattern


def test_wrong_bits_are_mended_once_the_blocks_are_found():
    bits = np.tile(encode_name("Radio 42"), 3)
    for at in range(30, len(bits), 104):
        bits[at : at + 2] ^= 1  # a pair, as differential coding turns one wrong bit into
    assert read_groups(bits) == []
    assert read_name(read_groups(bits, repair=2)) == "Radio 42"


def test_noise_is_not_mended_into_messages():
    rng = np.random.default_rng(0)
    assert not any(read_groups(rng.integers(0, 2, 1200), repair=2) for _ in range(50))


def test_a_weak_station_is_turned_towards_mono():
    strong, weak = broadcast(cnr_db=30), broadcast(cnr_db=10)
    assert strong.blend == 1
    assert 0.3 < weak.blend < 0.8
    silent = np.zeros(N)
    iq = on_air(
        modulate(
            multiplex(silent, silent, None) + 0.08 * np.cos(2 * np.pi * PILOT * np.arange(N) / MPX_RATE)
        ),
        np.random.default_rng(1),
        8,
    )
    hiss, blended = (np.mean(receive(iq, blend=b).left ** 2) for b in (False, True))
    assert blended < hiss / 4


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


def test_radiotext_is_read_up_to_its_end():
    words = [0x4869, 0x2074, 0x6865, 0x720D]  # "Hi ther" and a carriage return
    groups = [(0, 0x2000, words[0], words[1]), (0, 0x2001, words[2], words[3])]
    assert read_text(groups) == "Hi ther"
    assert read_text(groups[1:]) == "····her"
    assert read_text([]) == ""


@pytest.mark.parametrize("turn, drift", [(np.pi / 2, 0.0), (0.3, 3.0), (-1.0, -4.0)])
def test_the_name_is_read_from_a_data_carrier_not_locked_to_the_pilot(turn, drift):
    t = np.arange(MPX_RATE) / MPX_RATE
    silence = np.zeros_like(t)
    plain = multiplex(silence, silence, None)
    data = multiplex(silence, silence, "WAVEFM") - plain
    # The data alone, moved off by a phase and a few hertz.
    analytic = data * np.exp(-3j * 2 * np.pi * PILOT * t)
    low = lowpass(analytic, MPX_RATE, 3000, 1000)
    moved = 2 * np.real(low * np.exp(1j * (3 * 2 * np.pi * PILOT * t + turn + 2 * np.pi * drift * t)))
    got = receive(on_air(modulate(plain + moved), np.random.default_rng(0)))
    assert got.name.strip() == "WAVEFM"
