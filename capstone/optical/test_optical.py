import numpy as np
import pytest

from optical import fec
from optical.fibre import Fibre, amplify, backpropagate, disperse, frequencies, span
from optical.link import SYMBOL_RATE, points_of, run_link, transmit

RATE = 4 * SYMBOL_RATE


def field(power_dbm=0.0, n=2048):
    symbols = points_of("16QAM")[np.random.default_rng(0).integers(0, 16, (2, n))]
    return transmit(symbols, power_dbm)


def test_the_fibre_is_standard_single_mode():
    assert Fibre().beta2 * 1e24 == pytest.approx(-21.7, abs=0.1)  # ps^2/km


def test_the_launch_power_is_that_of_both_polarisations():
    assert np.sum(np.mean(np.abs(field(3.0)) ** 2, axis=1)) == pytest.approx(1e-3 * 10**0.3)


def test_a_short_pulse_spreads_and_can_be_gathered_again():
    pulse = np.zeros((2, 4096), complex)
    pulse[0, 2048] = 1
    spread = disperse(pulse, 80, RATE)
    assert np.abs(spread).max() < 0.2
    np.testing.assert_allclose(disperse(spread, -80, RATE), pulse, atol=1e-12)
    # The band that arrives latest trails by D L times its width in wavelength.
    phase = np.angle(np.fft.fft(spread[0]) * np.conj(np.fft.fft(pulse[0])))
    delay = -np.diff(np.unwrap(np.fft.fftshift(phase))) / (2 * np.pi * RATE / 4096)
    band = np.fft.fftshift(frequencies(4096, RATE))
    assert np.ptp(delay) == pytest.approx(17e-6 * 80e3 * np.ptp(band) * 1550e-9**2 / 3e8, rel=0.01)


def test_the_split_steps_have_converged():
    launched = field(7.0)
    fine = span(launched, RATE, Fibre(), 80)
    error = np.sum(np.abs(span(launched, RATE, Fibre(), 10) - fine) ** 2) / np.sum(np.abs(fine) ** 2)
    assert error < 1e-4


def test_an_amplifier_restores_the_loss_and_adds_noise():
    rng = np.random.default_rng(0)
    quiet = amplify(np.zeros((2, 100_000), complex), RATE, Fibre(), rng)
    # n_sp h f (G - 1) = 8.1e-18 J in each polarisation, over the 128 GHz simulated.
    assert np.mean(np.abs(quiet) ** 2) == pytest.approx(1.03e-6, rel=0.03)


def test_backpropagation_undoes_a_noiseless_link():
    launched = field(6.0)
    arrived = span(launched, RATE, Fibre(), 40) * 10 ** (16 / 20)
    undone = backpropagate(arrived, RATE, 1, steps=40)
    linear = disperse(arrived, -80, RATE)
    error = [np.sum(np.abs(x - launched) ** 2) for x in (undone, linear)]
    assert error[0] < error[1] / 100


@pytest.mark.parametrize("modulation", ["QPSK", "16QAM", "64QAM"])
def test_a_single_span_is_read(modulation):
    assert run_link(modulation, spans=1).ber < 1e-3


def test_the_receiver_finds_the_lasers_offset():
    for offset in (-3e9, 0.0, 2e9):
        assert run_link(spans=2, offset_hz=offset).offset_hz == pytest.approx(offset, abs=2e6)


def test_the_offset_is_found_however_the_polarisations_arrive():
    for seed in range(1, 7):
        assert run_link(spans=20, power_dbm=0, seed=seed).ber < 2e-3


def test_without_compensation_dispersion_stops_the_link():
    assert run_link("QPSK", spans=2, compensate="none").ber > 0.2
    assert run_link("QPSK", spans=2).ber == 0


def test_launch_power_has_an_optimum_and_backpropagation_raises_it():
    def snr(power, compensate="dispersion"):
        return run_link(spans=20, power_dbm=power, compensate=compensate).snr_db

    assert snr(0) > snr(-6) + 3 and snr(0) > snr(4) + 5
    assert snr(2, "backpropagation") > snr(0) + 2


@pytest.mark.parametrize("code", ["5/6", "3/4"])
def test_error_correction_clears_what_the_link_gets_wrong(code):
    got = run_link(spans=20, power_dbm=-5, code=code)
    assert got.ber > 3e-3
    assert got.after_fec == 0


def test_error_correction_cannot_mend_a_lost_link():
    assert run_link(spans=20, power_dbm=-8, code="3/4").after_fec > 0.1


def test_codewords_fill_the_payload_and_come_back():
    payload = np.tile(np.arange(4096) % 32 != 0, (2, 1))
    coded = fec.encode(payload, 4, "5/6", np.random.default_rng(0))
    assert coded.data.shape == (int(payload.sum()) * 4 // 6144, 5120)
    points = points_of("16QAM")
    clean = points[coded.labels[payload]]
    assert np.array_equal(fec.decode(clean, points, "5/6", len(coded.data)), coded.data)


def test_a_code_that_is_unknown_or_has_no_room_is_refused():
    with pytest.raises(ValueError, match="code must be"):
        run_link(code="1/7", spans=1)
    with pytest.raises(ValueError, match="room"):
        run_link("QPSK", spans=1, code="5/6", symbols=2100)


def test_too_few_symbols_are_refused():
    with pytest.raises(ValueError):
        run_link(symbols=1000)
