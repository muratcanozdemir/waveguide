import numpy as np
import pytest

from ais import air, message
from ais.radio import frames, modulate, narrow, receive


def test_the_check_is_the_one_of_hdlc():
    assert message.crc(b"123456789") == 0x906E


def test_stuffing_keeps_the_flag_out_and_comes_off_again():
    payload = bytes([0xFF] * 21)
    bits = message.frame(payload)
    between = bits[32:-8]
    assert message.FLAG not in between
    assert message.unframe(between) == payload
    assert message.unframe(between[:-9]) is None


def test_a_published_message_is_read():
    # !AIVDM,1,1,,B,177KQJ5000G?tO`K>RA1wUbN0TKH,0*5C, a widely used example of a type 1 message.
    letters = "177KQJ5000G?tO`K>RA1wUbN0TKH"
    values = [ord(c) - 48 - (8 if ord(c) > 87 else 0) for c in letters]
    bits = [int(b) for v in values for b in f"{v:06b}"]
    said = message.parse(np.packbits(bits).tobytes())
    assert (said["type"], said["mmsi"]) == (1, 477553000)
    assert said["latitude"] == pytest.approx(47.582833, abs=1e-5)
    assert said["longitude"] == pytest.approx(-122.345833, abs=1e-5)
    assert (said["speed"], said["course"]) == (0.0, 51.0)


def test_reports_say_what_was_put_in_them():
    said = message.parse(message.position_report(366000001, 39.2, -76.5, 12.3, 271.4))
    assert said["latitude"] == pytest.approx(39.2) and said["longitude"] == pytest.approx(-76.5)
    assert (said["speed"], said["course"]) == (12.3, 271.4)
    named = message.parse(message.static_report(366000002, "Heron"))
    assert named == {"type": 24, "mmsi": 366000002, "name": "HERON"}


@pytest.mark.parametrize("offset", [-1500.0, 0.0, 1500.0])
def test_a_frame_is_read_with_the_carrier_off(offset):
    payload = message.position_report(366000001, 39.2, -76.5, 5, 90)
    burst = modulate(message.frame(payload))
    turned = burst * np.exp(2j * np.pi * offset / 48_000 * np.arange(len(burst)))
    assert frames(narrow(turned)) == [payload]


def test_weak_ships_are_heard():
    rng = np.random.default_rng(0)
    ships = air.fleet(5, rng)
    sent = [message.position_report(s.mmsi, s.latitude, s.longitude, s.speed, s.course) for s in ships]
    heard = {payload for _, payload in receive(air.listen(sent, 12, rng))}
    assert heard == set(sent)


def test_noise_holds_no_messages():
    rng = np.random.default_rng(1)
    assert receive(narrow(rng.normal(size=100_000) + 1j * rng.normal(size=100_000))) == []
    assert receive(np.zeros(5000, complex)) == []


@pytest.mark.parametrize("samples", [0, 1, 39, 100])
def test_too_few_samples_hold_no_message(samples):
    assert receive(np.zeros(samples, np.complex64)) == []
