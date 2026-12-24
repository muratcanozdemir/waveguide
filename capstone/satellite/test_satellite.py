import numpy as np
import pytest
from codes import ldpc

from satellite import budget, receiver
from satellite.budget import CARRIER, Rain
from satellite.modcod import TABLE
from satellite.orbit import EARTH, LIGHT, MASK_DEG, Pass
from satellite.session import follow, run_pass


def test_the_geometry_of_a_pass_overhead():
    orbit = Pass(550e3, 90.0)
    assert orbit.distance(0) == pytest.approx(550e3)
    assert orbit.elevation_deg(0) == pytest.approx(90)
    assert orbit.elevation_deg(orbit.half) == pytest.approx(MASK_DEG)
    # A low orbit goes round in about an hour and a half.
    assert 2 * np.pi / orbit.turn == pytest.approx(95.5 * 60, abs=60)
    assert orbit.distance(10) < np.hypot(EARTH, EARTH)


def test_the_highest_point_is_as_asked():
    for degrees in (15.0, 45.0, 80.0):
        assert Pass(highest_deg=degrees).elevation_deg(0) == pytest.approx(degrees)


def test_doppler_is_the_rate_at_which_the_distance_closes():
    orbit = Pass()
    t = np.linspace(-200, 200, 9)
    closing = -(orbit.distance(t + 0.01) - orbit.distance(t - 0.01)) / 0.02
    np.testing.assert_allclose(orbit.doppler(t, CARRIER), CARRIER * closing / LIGHT, rtol=1e-6)
    assert orbit.doppler(-100, CARRIER) > 0 > orbit.doppler(100, CARRIER)


def test_the_budget_adds_up():
    orbit = Pass(550e3, 90.0)
    terms = budget.terms(orbit, 0.0)
    assert terms["path"] == pytest.approx(-168.6, abs=0.1)
    assert budget.snr_db(orbit, 0.0) == pytest.approx(16.0, abs=0.2)
    # Twice as far is 6 dB less.
    assert budget.terms(Pass(1100e3, 90.0), 0.0)["path"] == pytest.approx(terms["path"] - 6.02, abs=0.01)


def test_rain_costs_more_low_in_the_sky():
    orbit, rain = Pass(), Rain(3.0, middle=200.0)
    loss = budget.snr_db(orbit, 200.0) - budget.snr_db(orbit, 200.0, rain)
    assert loss == pytest.approx(3.0 / np.sin(np.radians(orbit.elevation_deg(200.0))))


@pytest.mark.parametrize("offset", [-4e5, -1234.0, 0.0, 2.7e5])
def test_acquisition_finds_the_carrier(offset):
    rng = np.random.default_rng(0)
    got = receiver.through(receiver.known(receiver.PREAMBLE), 0.0, offset, rng)
    assert receiver.acquire(got) == pytest.approx(offset, abs=300)


def test_a_second_order_tracker_keeps_up_with_a_changing_frequency():
    orbit = Pass()
    first, second = (np.sqrt(np.mean(follow(orbit, second_order=s).error[20:] ** 2)) for s in (False, True))
    assert second < 300 < 1500 < first


@pytest.mark.parametrize("scheme", TABLE, ids=lambda s: f"{s.bits_per_symbol}-{s.rate}")
def test_frames_are_read_with_a_little_carrier_left(scheme):
    rng = np.random.default_rng(0)
    for _ in range(5):
        bits = rng.integers(0, 2, scheme.code.k)
        sent = receiver.send_frame(bits, scheme)
        got, _ = receiver.read_frame(receiver.through(sent, scheme.needs_db + 3, 2000.0, rng), scheme)
        assert np.array_equal(got, bits)


@pytest.mark.parametrize("scheme", TABLE, ids=lambda s: f"{s.bits_per_symbol}-{s.rate}")
def test_every_code_word_passes_its_checks(scheme):
    word = ldpc.encode(np.random.default_rng(0).integers(0, 2, scheme.code.k), scheme.code)
    assert len(word) == scheme.code.n and ldpc.failing(word, scheme.code) == 0


def test_schemes_are_in_order_of_need_and_of_rate():
    assert [s.needs_db for s in TABLE] == sorted(s.needs_db for s in TABLE)
    assert [s.efficiency for s in TABLE] == sorted(s.efficiency for s in TABLE)


def test_the_pass_delivers_more_than_half_of_shannon():
    result = run_pass()
    assert result.gigabytes > 0.55 * result.shannon_gigabytes


def test_old_reports_lose_frames_in_a_shower():
    fresh, stale = (run_pass(rain=Rain(10.0), delay=d, frames=8) for d in (0.02, 30.0))
    assert stale.failed > 3 * max(fresh.failed, 1)


def test_unknown_choices_are_refused():
    for settings in ({"mode": "best"}, {"tracking": "perfect"}):
        with pytest.raises(ValueError):
            run_pass(**settings)
