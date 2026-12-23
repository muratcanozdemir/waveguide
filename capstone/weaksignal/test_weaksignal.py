from unittest.mock import create_autospec

import numpy as np
import pytest

from weaksignal import code
from weaksignal.__main__ import decoded, main
from weaksignal.message import COSTAS, SYNC_AT, check, clean, pack, tones, unpack
from weaksignal.radio import RATE, SLOT, SPACING, SYMBOL, Station, band, modulate
from weaksignal.receiver import receive


@pytest.mark.parametrize("text", ["", "A", "CQ DX N0CALL", "?????????????", " LEADING"])
def test_text_survives_packing(text):
    assert unpack(pack(text)) == clean(text)


def test_text_is_cut_to_what_can_be_sent():
    assert clean("hello, world! and more") == "HELLO WORLD A"


def test_the_check_notices_any_single_error():
    bits = pack("HELLO")
    for i in range(len(bits)):
        flipped = bits.copy()
        flipped[i] ^= 1
        assert not np.array_equal(check(flipped), check(bits))


def test_a_message_is_79_tones_with_the_three_arrays():
    symbols = tones("HELLO")
    assert len(symbols) == 79 and set(symbols) <= set(range(8))
    for start in SYNC_AT:
        assert tuple(symbols[start : start + 7]) == COSTAS


def test_every_codeword_satisfies_every_check():
    h, _ = code.matrix()
    assert h.shape == (83, 174) and set(h.sum(axis=0)) == {3}
    # No two bits share two checks.
    shared = h.T.astype(int) @ h.astype(int)
    assert np.max(shared - np.diag(np.diag(shared))) == 1
    bits = np.random.default_rng(0).integers(0, 2, code.K)
    # The matrix's columns are in the order of the words.
    assert not np.any(h.astype(int) @ code.encode(bits) % 2)


def test_the_code_puts_right_what_noise_spoils():
    rng = np.random.default_rng(1)
    word = code.encode(rng.integers(0, 2, code.K))
    noisy = 2 * word - 1 + 0.6 * rng.standard_normal(code.N)
    assert np.sum((noisy > 0) != word) > 0
    assert np.array_equal(code.decode(2 * noisy / 0.36), word)


def test_the_signal_is_narrow():
    wave = modulate(tones("HELLO"), 1000)
    power = np.abs(np.fft.fft(wave)) ** 2
    frequencies = np.fft.fftfreq(len(wave), 1 / RATE)
    inside = (frequencies > 1000 - 2 * SPACING) & (frequencies < 1000 + 9 * SPACING)
    assert power[inside].sum() > 0.999 * power.sum()
    assert len(wave) == 79 * SYMBOL < SLOT


def test_stations_across_the_band_are_all_read():
    stations = [Station("FIRST", 400, 0.3, -12), Station("SECOND", 1500, 1.7, -16)]
    heard = {h.text: h for h in receive(band(stations, np.random.default_rng(0)))}
    assert set(heard) == {"FIRST", "SECOND"}
    for s in stations:
        assert heard[s.text].frequency == pytest.approx(s.frequency, abs=1)
        assert heard[s.text].start == pytest.approx(s.start, abs=0.02)
        assert heard[s.text].snr_db == pytest.approx(s.snr_db, abs=1.5)


def test_noise_alone_says_nothing():
    assert receive(band([], np.random.default_rng(0))) == []


def test_taking_the_strong_station_out_uncovers_the_weak_one():
    once = decoded(-14, 3, above_db=12, passes=1)[0]
    assert decoded(-14, 3, above_db=12)[0] > once


def test_weak_is_read_and_very_weak_is_not():
    assert decoded(-17, 4) == (1.0, 0)
    assert decoded(-24, 4) == (0.0, 0)


def test_the_command_prints_its_tables(capsys, monkeypatch):
    # The measurements are tested above; here only what is asked of them and printed.
    calls = []
    fake = create_autospec(decoded, side_effect=lambda *args, **kwargs: calls.append(args) or (0.5, 0))
    monkeypatch.setattr("weaksignal.__main__.decoded", fake)
    main(["--trials", "7"])
    assert "subtracting" in capsys.readouterr().out
    assert len(calls) == 12 and {args[1] for args in calls} == {7}
