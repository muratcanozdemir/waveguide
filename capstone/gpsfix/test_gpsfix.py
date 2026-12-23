from unittest.mock import create_autospec

import numpy as np
import pytest

from gpsfix.__main__ import main, measure
from gpsfix.message import decode_word, encode_word, find_time, subframe
from gpsfix.orbits import LIGHT, ecef, geodetic, satellite, seen_from
from gpsfix.radio import visible
from gpsfix.solve import solve


def test_a_word_survives_and_one_wrong_bit_is_noticed():
    rng = np.random.default_rng(0)
    for before in ((0, 0), (0, 1), (1, 0), (1, 1)):
        data = rng.integers(0, 2, 24).tolist()
        word = encode_word(data, before)
        assert decode_word(word, before) == data
        for i in range(30):
            wrong = [*word]
            wrong[i] ^= 1
            assert decode_word(wrong, before) is None


@pytest.mark.parametrize("flip", [0, 1])
def test_the_time_is_found_whichever_way_up_the_bits_are(flip):
    noise = np.random.default_rng(1).integers(0, 2, 40)
    bits = np.concatenate([noise, subframe(1000), noise]) ^ flip
    assert find_time(bits) == (40, 999 * 6)


def test_noise_holds_no_time():
    assert find_time(np.random.default_rng(2).integers(0, 2, 300)) is None


def test_orbits_keep_their_height():
    positions = satellite(5, np.linspace(0, 86400, 100))
    assert np.linalg.norm(positions, axis=1) == pytest.approx(26_560e3)


def test_geodetic_undoes_ecef():
    assert geodetic(ecef(-33.9, 151.2, 250)) == pytest.approx((-33.9, 151.2, 250), abs=1e-6)


def test_exact_ranges_give_the_exact_place():
    truth, clock, time = ecef(10, 20, 30), 3e-4, 7200.0
    prns = [s.prn for s in visible(10, 20, time, 45)]
    sent = []
    for prn in prns:
        flight = 0.075
        for _ in range(5):
            flight = np.linalg.norm(seen_from(satellite(prn, time - flight), truth) - truth) / LIGHT
        sent.append(time - flight)
    ranges = [LIGHT * (time + clock - t) for t in sent]
    position, error, dilution = solve(prns, sent, ranges)
    assert position == pytest.approx(truth, abs=1e-3)
    assert error == pytest.approx(clock, abs=1e-11)
    assert 1 < dilution < 5


def test_a_recording_gives_a_position_within_metres():
    fixed, across, height = measure(1)
    assert fixed == 1 and across < 5 and height < 10


def test_an_uncorrected_ionosphere_moves_the_fix():
    assert measure(1, ionosphere=15.0)[2] > 10


def test_three_satellites_give_no_fix():
    assert measure(1, count=3)[0] == 0


def test_the_command_prints_its_tables(capsys, monkeypatch):
    # The measurements are tested above; here only what is asked of them and printed.
    fake = create_autospec(measure, return_value=(1.0, 2.0, 3.0))
    monkeypatch.setattr("gpsfix.__main__.measure", fake)
    main(["--trials", "7"])
    assert "ionosphere" in capsys.readouterr().out
    assert fake.call_count == 12 and {call.args for call in fake.call_args_list} == {(7,)}
