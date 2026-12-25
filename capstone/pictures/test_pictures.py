import numpy as np
import pytest

from pictures import air, apt, radio, sstv
from pictures.card import card, png


def test_the_carrier_is_found_off_tune():
    rng = np.random.default_rng(0)
    tone = np.sin(2 * np.pi * 1000 * np.arange(96_000) / 48_000)
    samples = air.through(radio.fm_modulate(tone, 48_000, 3000), 48_000, 20, rng, offset=-9000)
    assert radio.carriers(samples, 48_000, 48_000) == pytest.approx(-9000, abs=500)
    heard = radio.fm_demodulate(samples, 48_000, 6000, 1)
    assert np.abs(heard[1000:-1000] - 3000 * tone[1000:-1000]).mean() < 500


def test_lines_are_found_through_noise_and_a_wrong_clock():
    rng = np.random.default_rng(0)
    score = rng.uniform(0, 0.3, 100_000)
    starts = 137 + np.round(1001.3 * np.arange(99)).astype(int)
    score[starts] = 1
    score[starts[10:20]] = 0  # ten lines lost
    got = radio.fit_lines(score, 1000, 99, 137)
    assert got == pytest.approx(starts, abs=2)


@pytest.mark.parametrize("mode", [sstv.TINY, sstv.PD50])
def test_the_header_names_the_mode_and_the_picture_follows(mode):
    sent = card(mode.width, mode.rows)
    audio = sstv.modulate(sent, mode, 16_000)
    ((_, got, picture, syncs),) = sstv.decode(np.pad(audio, 8000), 16_000)
    assert got == mode and syncs == 1
    assert np.abs(picture.astype(float) - sent).mean() < 8


def test_a_weather_picture_comes_back_straight():
    rng = np.random.default_rng(0)
    scene = card(apt.PICTURE, 20)[..., 1] / 255
    samples = air.through(apt.modulate(scene), 50_000, 30, rng, offset=3000, clock_ppm=300)
    received, sure = apt.decode(samples, 50_000)
    assert len(received) >= 19 and np.mean(sure > 0.7) == 1
    for start in apt.FIRST:
        half = received[:, start : start + apt.PICTURE].astype(float)
        assert np.abs(half - 255 * scene[: len(half)]).mean() < 15


def test_noise_holds_no_picture():
    rng = np.random.default_rng(0)
    assert sstv.decode(rng.normal(size=100_000), 16_000) == []


def test_a_png_is_written():
    data = png(card(16, 12))
    assert data.startswith(b"\x89PNG") and data.endswith(b"IEND\xaeB`\x82")


@pytest.mark.parametrize("samples", [0, 1, 100, 500_000])
def test_apt_finds_no_lines_in_silence(samples):
    lines, sure = apt.decode(np.zeros(samples, np.complex64), 100_000, 2)
    assert lines.shape[1] == apt.WORDS
    assert len(lines) == len(sure)
    assert not np.any(sure > 0.5)


@pytest.mark.parametrize("samples", [0, 1, 100])
def test_sstv_finds_no_picture_in_too_little_sound(samples):
    assert sstv.decode(np.zeros(samples, np.float32), 24_000) == []
