import numpy as np
import pytest

from wifi import mac, phy
from wifi.air import through
from wifi.receiver import receive


def test_the_training_and_pilot_patterns_are_the_standards():
    assert np.count_nonzero(phy.LONG) == 52
    assert np.count_nonzero(phy.SHORT) == 12
    assert list(phy.POLARITY[:8]) == [1, 1, 1, 1, -1, -1, -1, 1]
    assert np.allclose(phy.preamble()[:16], phy.preamble()[16:32])


@pytest.mark.parametrize("width", [1, 2, 4, 6])
def test_the_interleaver_moves_every_bit_to_a_place_of_its_own(width):
    assert sorted(phy.interleaver(width)) == list(range(48 * width))


@pytest.mark.parametrize("code", ["1/2", "2/3", "3/4"])
def test_the_code_corrects_errors(code):
    rng = np.random.default_rng(0)
    bits = np.concatenate([rng.integers(0, 2, 210), np.zeros(6, int)])
    soft = 2.0 * phy.encode(bits, code) - 1
    soft[::37] *= -1
    assert np.array_equal(phy.decode(soft, code), bits)


@pytest.mark.parametrize("mbps", list(phy.RATES))
def test_a_frame_comes_back_at_every_rate(mbps):
    rng = np.random.default_rng(mbps)
    psdu = mac.seal(rng.bytes(150))
    samples = through([phy.transmit(psdu, mbps)], 30, rng, echo=0.3, offset=-150e3)
    (got,) = receive(samples)
    assert got.ok and got.psdu == psdu and got.mbps == mbps
    assert got.offset == pytest.approx(-150e3, abs=2e3)


def test_a_beacon_names_its_network():
    rng = np.random.default_rng(1)
    psdu = mac.beacon("Kahve", "02:00:00:00:00:01")
    (got,) = receive(through([phy.transmit(psdu)], 20, rng))
    assert got.frame == mac.Frame("beacon", (mac.BROADCAST, *["02:00:00:00:00:01"] * 2), "Kahve")


def test_a_damaged_frame_is_not_passed():
    assert mac.check(mac.seal(b"hello"))
    assert not mac.check(b"jello" + mac.seal(b"hello")[5:])


def test_noise_and_silence_hold_no_frames():
    rng = np.random.default_rng(2)
    assert receive(through([], 0, rng, gap=20_000)) == []
    assert receive(np.zeros(5000)) == []


def test_a_frame_cut_short_is_left_alone():
    samples = phy.transmit(mac.seal(bytes(500)), 6)
    assert receive(samples[: len(samples) // 2]) == []
