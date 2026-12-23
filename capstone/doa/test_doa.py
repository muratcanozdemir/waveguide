import numpy as np
import pytest

from doa.__main__ import main, resolved, spread
from doa.array import receive, steering
from doa.locate import STATIONS, bearing, cross, locate
from doa.methods import bound, count_sources, covariance, estimate


def heard(angles, snr_db=10, seed=1, **kwargs):
    return receive(angles, snr_db, 8, 200, np.random.default_rng(seed), **kwargs)


@pytest.mark.parametrize("method", ["beamformer", "capon", "music"])
def test_well_separated_transmitters_are_found(method):
    found, _ = estimate(heard([-40, 5, 35]), method)
    assert found == pytest.approx([-40, 5, 35], abs=1.5)


def test_a_wave_from_ahead_reaches_every_antenna_together():
    assert steering(0, 4).ravel() == pytest.approx(np.ones(4))


@pytest.mark.parametrize("count", [0, 1, 2, 4])
def test_the_transmitters_are_counted(count):
    angles = [-50, -15, 20, 55][:count]
    assert count_sources(covariance(heard(angles)), 200) == count


def test_the_sharper_methods_tell_closer_transmitters_apart():
    assert resolved("beamformer", 8, 20) == 0
    assert resolved("music", 8, 20) == 1


def test_coherent_transmitters_need_smoothing():
    assert resolved("music", 12, 20, coherent=True) < 0.5
    assert resolved("music", 12, 20, coherent=True, subarray=6) > 0.9
    assert count_sources(covariance(heard([-10, 10], coherent=True)), 200) == 1


def test_uncalibrated_phases_bias_the_answer():
    assert spread(10, 30, phase_error=20) > 10 * spread(10, 30)


def test_music_reaches_the_bound():
    assert spread(10, 200) == pytest.approx(bound(10.1, 10, 8, 200), rel=0.2)


def test_exact_bearings_cross_at_the_transmitter():
    place = (40.0, 120.0)
    point, miss = cross(STATIONS, [bearing(s, place) for s in STATIONS])
    assert point == pytest.approx(place) and miss == pytest.approx(0, abs=1e-9)


def test_bearings_are_matched_to_the_right_transmitters():
    places = [(-40.0, 180.0), (60.0, 140.0)]
    per_station = [sorted(bearing(s, p) for p in places) for s in STATIONS]
    fixes = sorted(locate(per_station), key=lambda p: p[0])
    for fix, place in zip(fixes, places, strict=True):
        assert fix == pytest.approx(place, abs=1e-6)


def test_no_bearings_give_no_position():
    assert locate([[], [1.0], [2.0]]) == []


def test_the_command_prints_its_tables(capsys):
    main(["--trials", "1"])
    assert "bound" in capsys.readouterr().out
