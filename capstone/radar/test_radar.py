import numpy as np
import pytest

from radar.__main__ import main, measure, resolved
from radar.processing import detect, directions, multiplier, range_doppler, threshold
from radar.scene import (
    ANTENNAS,
    LIGHT,
    SLOPE,
    TOP_SPEED,
    WAVELENGTH,
    Target,
    echoes,
    snr_db,
)


def frame(targets, reference_db=10.0, seed=1, **kwargs):
    return echoes(targets, reference_db, np.random.default_rng(seed), **kwargs)


def test_distance_speed_and_angle_of_several_targets():
    targets = [Target(12, 0, 30, 1), Target(25, 8, -20), Target(60, -15, 10)]
    found = detect(frame(targets))
    assert len(found) == 3
    for got, want in zip(found, targets, strict=True):
        assert got.distance == pytest.approx(want.distance, abs=0.1)
        assert got.speed == pytest.approx(want.speed, abs=0.1)
        assert got.angle == pytest.approx(want.angle, abs=1)


def test_a_target_faster_than_the_chirps_can_tell_wraps_round():
    (found,) = detect(frame([Target(30, TOP_SPEED + 5, 0)]))
    assert found.speed == pytest.approx(5 - TOP_SPEED, abs=0.1)
    # The range is off with it: the wrong Doppler shift is taken out of the beat.
    error = 2 * TOP_SPEED * 2 / WAVELENGTH * LIGHT / (2 * SLOPE)
    assert found.distance == pytest.approx(30 + error, abs=0.1)


def test_the_echo_falls_as_the_fourth_power_of_the_distance():
    assert snr_db(Target(20, 0, 0), 0) == pytest.approx(-12.04, abs=0.01)
    assert snr_db(Target(10, 0, 0, 1), 0) == pytest.approx(-10)


@pytest.mark.parametrize("looks", [1, ANTENNAS])
def test_noise_passes_the_threshold_as_often_as_designed(looks):
    rng = np.random.default_rng(3)
    power = rng.gamma(looks, size=(256, 512))
    assert np.mean(power > threshold(power, looks, 1e-2)) == pytest.approx(1e-2, rel=0.15)


def test_false_alarms_hold_through_the_windows():
    power = np.sum(np.abs(range_doppler(frame([], seed=4))) ** 2, axis=0)
    assert np.mean(power > threshold(power, ANTENNAS, 1e-2)) == pytest.approx(1e-2, rel=0.3)


def test_more_looks_need_a_smaller_multiple():
    assert multiplier(8, 200, 1e-6) < multiplier(1, 200, 1e-6)


def test_noise_alone_gives_nothing():
    assert detect(frame([], seed=2)) == []


def test_two_directions_in_one_cell():
    steps = 0.5 * np.sin(np.radians([-20, 20]))
    across = np.exp(2j * np.pi * np.outer(steps, np.arange(ANTENNAS))).sum(axis=0)
    assert sorted(directions(across, 1e-3)) == pytest.approx([-20, 20], abs=2)


def test_one_echo_in_noise_is_not_taken_for_two():
    rng = np.random.default_rng(5)
    for _ in range(200):
        angle = rng.uniform(-60, 60)
        across = 10 * np.exp(1j * np.pi * np.sin(np.radians(angle)) * np.arange(ANTENNAS))
        across = across + (rng.standard_normal(ANTENNAS) + 1j * rng.standard_normal(ANTENNAS)) / np.sqrt(2)
        (found,) = directions(across, 1.0)
        assert found == pytest.approx(angle, abs=3)


def test_cars_side_by_side_need_to_be_far_enough_apart():
    assert resolved(1, 5) == 0
    assert resolved(6, 20) > 0.9


def test_a_near_car_is_measured_and_a_far_person_is_lost():
    found, errors = measure(Target(20, 5, 10), 5)
    assert found == 1 and errors[0] < 0.1
    assert measure(Target(120, 5, 10, 1.0), 5)[0] == 0


def test_the_command_prints_its_tables(capsys):
    main(["--trials", "1"])
    assert "resolved" in capsys.readouterr().out
