import numpy as np
import pytest

from gps.acquisition import (
    BLOCK,
    CHIPS,
    SAMPLE_RATE,
    SATELLITES,
    Satellite,
    acquire,
    acquire_in_turn,
    antenna,
    ca_code,
    contrast,
    excise,
    remove,
    threshold,
)

# The first ten chips of satellites 1 to 32, in octal, as IS-GPS-200 lists them.
FIRST_CHIPS = (
    "1440 1620 1710 1744 1133 1455 1131 1454 1626 1504 1642 1750 1764 1772 1775 1776 "
    "1156 1467 1633 1715 1746 1763 1063 1706 1743 1761 1770 1774 1127 1453 1625 1712"
).split()


def test_every_code_starts_as_the_specification_says():
    got = [format(int("".join(map(str, ca_code(p)[:10])), 2), "o") for p in SATELLITES]
    assert got == FIRST_CHIPS


@pytest.mark.parametrize("a, b", [(1, 1), (1, 2), (19, 32)])
def test_gold_codes_correlate_at_only_three_low_values(a, b):
    x, y = 1 - 2 * ca_code(a), 1 - 2 * ca_code(b)
    values = [int(x @ np.roll(y, k)) for k in range(CHIPS)]
    if a == b:
        assert values.pop(0) == CHIPS
    assert set(values) <= {-65, -1, 63}


def test_noise_crosses_the_threshold_as_often_as_asked():
    rng = np.random.default_rng(1)
    peaks = rng.gamma(5, size=(2000, 1000)).max(axis=1)
    assert np.mean(peaks > threshold(5, 1000, 0.1)) == pytest.approx(0.1, abs=0.02)


SKY = [Satellite(3, 45, -3200.0, 17), Satellite(11, 42, 0.0, 1000), Satellite(30, 44, 4600.0, 2000)]


@pytest.mark.parametrize("coherent, looks", [(1, 10), (5, 2)])
def test_satellites_are_found_with_their_doppler_and_delay(coherent, looks):
    samples = antenna(SKY, coherent * looks, np.random.default_rng(1))
    found = {s.prn: s for s in acquire(samples, coherent, looks) if s.found}
    assert set(found) == {3, 11, 30}
    for want in SKY:
        assert abs(found[want.prn].delay - want.delay) <= 1
        assert found[want.prn].doppler == pytest.approx(want.doppler, abs=500 / coherent)


def test_longer_integration_finds_a_weaker_satellite():
    weak = [Satellite(7, 38, 1234.0, 500)]
    samples = antenna(weak, 10, np.random.default_rng(2))
    assert not acquire(samples, 1, 1, [7])[0].found
    assert acquire(samples, 1, 10, [7])[0].found


def test_a_very_strong_satellite_raises_no_others():
    samples = antenna([Satellite(5, 58, 700.0, 123)], 10, np.random.default_rng(3))
    assert [s.prn for s in acquire(samples) if s.found] == [5]


def test_taking_satellites_out_in_turn_finds_the_far_ones():
    near = Satellite(5, 62, 700.0, 123)
    far = [Satellite(9, 42, -2100.0, 900), Satellite(21, 43, 3300.0, 1500)]
    samples = antenna([near, *far], 10, np.random.default_rng(3))
    assert [s.prn for s in acquire(samples) if s.found] == [5]
    found = {s.prn: s for s in acquire_in_turn(samples) if s.found}
    assert set(found) == {5, 9, 21}
    for want in far:
        assert abs(found[want.prn].delay - want.delay) <= 1


def test_a_removed_satellite_leaves_only_noise():
    loud = Satellite(5, 60, 737.0, 123)
    samples = antenna([loud], 40, np.random.default_rng(3))
    assert np.mean(np.abs(samples) ** 2) > 1.4
    left = remove(samples, 5, 500.0, 123, 500.0)
    assert np.mean(np.abs(left) ** 2) == pytest.approx(1.0, abs=0.01)


def test_an_empty_sky_stays_empty():
    samples = antenna([], 10, np.random.default_rng(4))
    assert not any(s.found for s in acquire(samples))
    assert not any(s.found for s in acquire_in_turn(samples))


def test_too_few_samples_are_refused():
    with pytest.raises(ValueError):
        acquire(np.zeros(BLOCK), 1, 2)


def test_a_narrow_line_is_cut_out_and_the_satellites_remain():
    rng = np.random.default_rng(3)
    wanted = Satellite(7, 47.0, 1500.0, 300)
    samples = antenna([wanted], 10, rng)
    tone = 3 * np.exp(2j * np.pi * 580e3 / SAMPLE_RATE * np.arange(len(samples)))
    cleaned = excise(samples + tone)
    assert np.mean(np.abs(cleaned) ** 2) == pytest.approx(1.0, abs=0.1)
    (got,) = acquire(cleaned, satellites=[7])
    assert got.delay == 300 and contrast(got) > 2.5


def test_an_absent_satellite_has_no_contrast():
    (got,) = acquire(antenna([], 10, np.random.default_rng(0)), satellites=[7])
    assert contrast(got) < 1.6
