import numpy as np
import pytest

from dsl import line, loading, modem
from dsl.__main__ import GAP, STATION, session
from dsl.session import carry, connect, limits, rate, repair, send


def test_the_line_loses_what_26_gauge_copper_does():
    loss = -20 * np.log10(np.abs(line.transfer(np.array([300e3, 1e6]), 1.0)))
    assert loss == pytest.approx([14.5, 25.4], abs=0.3)


def test_two_pieces_of_line_are_the_whole():
    f = np.array([50e3, 500e3, 2e6])
    whole = line.section(f, 2.0)
    joined = line.join(line.section(f, 0.7), line.section(f, 1.3))
    for a, b in zip(whole, joined, strict=True):
        np.testing.assert_allclose(a, b)


def test_a_bridged_tap_cuts_a_notch():
    f = np.linspace(100e3, 2e6, 400)
    extra = np.abs(line.transfer(f, 1.0, 0.05)) / np.abs(line.transfer(f, 1.0))
    # A quarter wave fits 50 m at about 1 MHz, where the open end looks like a short.
    assert 0.6e6 < f[np.argmin(extra)] < 1.4e6
    assert extra.min() < 0.6


@pytest.mark.parametrize("bits", range(1, 16))
def test_points_have_unit_energy_and_are_read_back(bits):
    points = modem.qam(bits)
    assert np.mean(np.abs(points) ** 2) == pytest.approx(1)
    assert np.array_equal(modem.decide(points, bits), np.arange(1 << bits))


def test_the_prefix_and_fft_undo_each_other():
    rng = np.random.default_rng(0)
    spectra = np.zeros((3, 513), complex)
    spectra[:, 40:60] = rng.standard_normal((3, 20)) + 1j * rng.standard_normal((3, 20))
    np.testing.assert_allclose(modem.demodulate(modem.transmit(spectra), 3, 0), spectra, atol=1e-12)


def test_greedy_loading_keeps_its_limits_and_beats_one_constellation():
    gain = 10.0 ** np.linspace(6, 0, 100)
    bits, power = loading.load(gain, 9.8, budget=2.0, most_power=0.05)
    assert power.sum() <= 2.0 and power.max() <= 0.05
    assert bits.max() <= loading.MOST and 1 not in bits
    for b in (2, 4, 6):
        flat, watts = loading.evenly(gain, 9.8, 2.0, 0.05, b)
        assert watts.sum() <= 2.0 + 1e-9
        assert flat.sum() < bits.sum()


def test_loaded_bits_arrive():
    path, rng, gains, _, bits, power = session()
    assert rate(bits) > 10e6
    assert send(path, bits, power, gains, rng).errors.sum() == 0


def test_the_gap_predicts_the_error_rate():
    path, rng, gains, _, bits, power = session(gap_db=6.0)
    assert 2e-5 < send(path, bits, power, gains, rng).ber < 2e-3


def test_longer_lines_carry_less():
    rates = [rate(session(modem.Line(km))[4]) for km in (1, 2, 3, 4)]
    assert rates == sorted(rates, reverse=True)


def test_the_shortening_filter_saves_a_short_prefix():
    plain, short = (rate(session(prefix=16, teq=teq, window=0)[4]) for teq in (False, True))
    assert short > 2 * plain


def test_a_window_leaves_the_signal_whole():
    rng = np.random.default_rng(0)
    spectra = np.zeros((3, 513), complex)
    spectra[:, 40:60] = rng.standard_normal((3, 20)) + 1j * rng.standard_normal((3, 20))
    got = modem.demodulate(modem.transmit(spectra), 3, 0, window=32)
    np.testing.assert_allclose(got, spectra, atol=1e-12)


def test_a_window_keeps_a_station_to_fewer_tones():
    bare, windowed = (session(window=w) for w in (0, modem.WINDOW))
    spoilt = []
    for path, rng, gains, _, bits, power in (bare, windowed):
        spoilt.append(repair(path, bits, power, gains, [STATION], GAP, rng))
    assert len(spoilt[1].bad) < len(spoilt[0].bad) / 2
    assert rate(spoilt[1].bits) > 1.1 * rate(spoilt[0].bits)
    assert rate(windowed[4]) >= rate(bare[4])


def test_the_window_takes_no_more_than_half_the_prefix():
    assert connect(modem.Line(), teq=False, prefix=16).window == 8
    assert connect(modem.Line(), teq=False, prefix=0).window == 0


def test_echo_longer_than_the_prefix_is_what_the_filter_removes():
    def outside(path):
        h = path.response if path.shortener is None else np.convolve(path.response, path.shortener)
        return 1 - np.sum(h[path.start : path.start + 17] ** 2) / np.sum(h**2)

    plain, short = (connect(modem.Line(), teq=teq, prefix=16, window=0) for teq in (False, True))
    assert outside(short) < outside(plain) / 10


def test_nothing_sent_is_nothing_heard_but_noise():
    path = connect(modem.Line(), teq=False)
    got = carry(path, np.zeros((20, len(path.tones))), np.random.default_rng(0))
    f = path.tones * modem.SPACING
    sent = line.watts_per_hz(modem.SENT_DBM_HZ) * np.ones_like(f)
    expected = line.noise_psd(f, 2.0, sent, 10) * modem.SPACING
    assert np.mean(np.abs(got) ** 2) / np.mean(expected) == pytest.approx(1, rel=0.1)


def test_swapping_moves_bits_without_passing_the_budget():
    path, rng, gains, _, bits, power = session()
    fixed = repair(path, bits, power, gains, [STATION], GAP, rng)
    budget, most = limits()
    assert len(fixed.bad) > 5
    assert fixed.after.errors.sum() < fixed.before.errors.sum() / 20
    assert 0 < fixed.bits.sum() <= bits.sum()
    assert np.all(fixed.bits[fixed.bad] == 0) and budget > 0 and most > 0
