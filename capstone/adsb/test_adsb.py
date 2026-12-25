import numpy as np
import pytest

from adsb.message import cpr_decode, cpr_encode, identification, position, read, remainder, velocity
from adsb.radio import receive
from adsb.sky import Aircraft, fleet, listen
from adsb.tracker import track


def bits_of(text):
    return np.array([int(b) for b in f"{int(text, 16):0112b}"])


# Messages off the air with their known meaning, from J. Sun, "The 1090 Megahertz Riddle".
NAME = bits_of("8D4840D6202CC371C32CE0576098")
EVEN = bits_of("8D40621D58C382D690C8AC2863A7")
ODD = bits_of("8D40621D58C386435CC412692AD6")
MOVING = bits_of("8D485020994409940838175B284F")


@pytest.mark.parametrize("message", [NAME, EVEN, ODD, MOVING])
def test_real_messages_check_and_one_wrong_bit_shows(message):
    assert remainder(message) == 0
    damaged = message.copy()
    damaged[50] ^= 1
    assert remainder(damaged) != 0


def test_a_real_name_is_read():
    assert read(NAME) == {"address": 0x4840D6, "callsign": "KLM1023"}


def test_a_real_pair_gives_a_position_and_altitude():
    heard = track([ODD, EVEN])[0x40621D]
    assert heard["altitude"] == 38000
    assert heard["latitude"] == pytest.approx(52.2572, abs=1e-4)
    assert heard["longitude"] == pytest.approx(3.91937, abs=1e-4)


def test_a_real_velocity_is_read():
    said = read(MOVING)
    assert said["speed"] == pytest.approx(159.20, abs=0.01)
    assert said["track"] == pytest.approx(182.88, abs=0.01)
    assert said["climb"] == -832


@pytest.mark.parametrize("latitude", [-75.3, -33.9, 0.01, 41.0, 68.7])
@pytest.mark.parametrize("longitude", [-179.5, -0.2, 29.0, 151.2])
@pytest.mark.parametrize("latest", [0, 1])
def test_positions_anywhere_survive_the_compact_form(latitude, longitude, latest):
    reports = [cpr_encode(latitude, longitude, odd) for odd in (0, 1)]
    got = cpr_decode(*reports, latest)
    assert got == pytest.approx((latitude, longitude), abs=2e-4)


def test_what_is_written_is_read_back():
    a = Aircraft(0xABCDEF, "TEST 7", -12.5, 130.25, 12_325, 420.0, 300.0, 1280)
    heard = track(a.messages())[a.address]
    assert heard["callsign"] == "TEST 7"
    assert (heard["altitude"], heard["climb"], heard["messages"]) == (12_325, 1280, 4)
    assert (heard["latitude"], heard["longitude"]) == pytest.approx((-12.5, 130.25), abs=2e-4)
    assert (heard["speed"], heard["track"]) == pytest.approx((420, 300), abs=0.5)
    for message in (identification(1, "A"), position(1, 2, 3, 400, 0), velocity(1, 2, 3, 0)):
        assert remainder(message) == 0


def test_every_message_is_heard_when_none_overlap():
    rng = np.random.default_rng(1)
    samples, sent = listen(fleet(10, rng), 500, 20, rng)
    found = receive(samples)
    assert [bits.tolist() for _, bits, _ in found] == [bits.tolist() for bits, _ in sent]


def test_repairing_a_bit_recovers_more_in_noise():
    rng = np.random.default_rng(1)
    samples, _ = listen(fleet(10, rng), 500, 9, rng)
    assert len(receive(samples, correct=True)) > len(receive(samples, correct=False))


@pytest.mark.parametrize("length", [0, 100, 40_000])
def test_noise_alone_gives_nothing(length):
    rng = np.random.default_rng(1)
    assert receive(rng.standard_normal(length) + 1j * rng.standard_normal(length)) == []


def test_reports_from_far_apart_give_no_place_beyond_a_pole():
    """An even and an odd report that do not belong together can work out to no place on earth."""
    even, odd = (14977, 41064), (66684, 23823)
    assert cpr_decode(even, odd, 0) is None
    assert cpr_decode(even, odd, 1) is None
