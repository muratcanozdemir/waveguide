import numpy as np
import pytest

from passive import radar, sim


def test_the_streams_are_lined_up():
    rng = np.random.default_rng(0)
    signal = (rng.normal(size=60_000) + 1j * rng.normal(size=60_000)).astype(np.complex64)
    assert radar.lag(signal[1000:], signal) == 1000
    assert radar.lag(signal, signal[250:]) == -250


def test_what_stands_still_is_cancelled():
    reference, surveillance = sim.scene(0.5, [], np.random.default_rng(0), noise_db=-40)
    left = radar.cancel(surveillance, reference)
    assert np.mean(np.abs(left) ** 2) < 3e-3 * np.mean(np.abs(surveillance) ** 2)


def test_an_echo_far_under_the_direct_signal_is_found_where_it_is():
    reference, surveillance = sim.scene(4, [(14.0, 13.6, -40)], np.random.default_rng(0))
    left = radar.cancel(surveillance, reference)
    found = radar.detect(*radar.delay_doppler(left, reference, sim.RATE, 40, 30, 512), still=1.0)
    assert found[0].delay == pytest.approx(14, abs=0.3)
    assert found[0].doppler == pytest.approx(13.6, abs=0.2)


def test_nothing_is_found_where_nothing_moves():
    reference, surveillance = sim.scene(2, [], np.random.default_rng(1))
    left = radar.cancel(surveillance, reference)
    assert radar.detect(*radar.delay_doppler(left, reference, sim.RATE, 40, 30, 512), still=1.0) == []


def test_a_track_needs_to_carry_on():
    def seen(delay, doppler):
        return radar.Detection(delay, doppler, 30.0)

    frames = [[seen(80 - 0.2 * k, 13.6), seen(10, 40 - 9 * k)] for k in range(6)]
    (track,) = radar.tracks(frames)
    assert [number for number, _ in track] == list(range(6))
    from_doppler, from_delay = radar.motion(track, 4.0, 2_048_000, 509e6)
    assert from_doppler == pytest.approx(8.0, abs=0.1) and from_delay == pytest.approx(7.3, abs=0.1)
