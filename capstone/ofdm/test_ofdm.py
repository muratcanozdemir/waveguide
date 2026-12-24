import numpy as np
import pytest
from channel import awgn, carrier_offset, exponential_profile, rayleigh_taps
from stage11_digital_modulation.signals import ber_bpsk, ber_bpsk_rayleigh

from ofdm import Config, receive, synchronise, transmit
from ofdm.__main__ import main
from ofdm.experiments import MULTIPATH, bit_error_rate, n0_for
from ofdm.modem import detect
from ofdm.packet import LONGEST, listen, send

PLAIN = Config(coded=False)


def rng():
    return np.random.default_rng(5)


@pytest.mark.parametrize("coded", [False, True])
@pytest.mark.parametrize("width", [1, 2, 4, 6])
def test_a_clean_frame_arrives(width, coded):
    config = Config(bits_per_symbol=width, coded=coded)
    bits = rng().integers(0, 2, 1001)
    sent = transmit(bits, config)
    assert len(sent) == config.frame_length(len(bits))
    got = receive(sent, len(bits), config)
    assert np.array_equal(got.bits, bits)
    assert got.cfo == pytest.approx(0, abs=1e-9)


@pytest.mark.parametrize("offset", [-0.9, -0.3, 0.0, 0.45, 0.9])
def test_synchronisation_finds_the_frame_and_the_carrier(offset):
    sent = transmit(rng().integers(0, 2, 960))
    x = np.r_[np.zeros(137), sent, np.zeros(64)]
    x = awgn(carrier_offset(x, offset / 64), 0.01, rng())
    start, cfo = synchronise(x)
    assert abs(start - 137) <= 2
    assert cfo == pytest.approx(offset, abs=0.02)


# A long prefix makes the preamble repeat three times, which must not move the start.
@pytest.mark.parametrize("cp", [0, 16, 32, 64])
def test_timing_is_exact_on_a_clean_frame_for_every_prefix(cp):
    config = Config(cp=cp, advance=0)
    bits = rng().integers(0, 2, 480)
    x = np.r_[np.zeros(300), transmit(bits, config), np.zeros(300)]
    assert synchronise(x, config)[0] == 300
    assert np.array_equal(receive(x, len(bits), config).bits, bits)


def test_timing_is_rarely_lost_through_multipath():
    generator, lost = rng(), 0
    for _ in range(300):
        delay = int(generator.integers(0, 200))
        x = np.convolve(transmit(generator.integers(0, 2, 96)), rayleigh_taps(MULTIPATH, generator))
        x = awgn(np.r_[np.zeros(delay), x, np.zeros(64)], 0.1, generator)
        # Backing off 3 samples, this window keeps all 8 taps inside the prefix.
        lost += not -6 <= synchronise(x)[0] - delay <= 3
    assert lost <= 6


def test_timing_holds_in_noise_as_loud_as_the_signal():
    generator, lost = rng(), 0
    for _ in range(300):
        delay = int(generator.integers(0, 200))
        x = np.convolve(transmit(generator.integers(0, 2, 96)), rayleigh_taps(MULTIPATH, generator))
        x = carrier_offset(np.r_[np.zeros(delay), x, np.zeros(64)], generator.uniform(-0.9, 0.9) / 64)
        lost += not -6 <= synchronise(awgn(x, 1.0, generator))[0] - delay <= 3
    assert lost <= 9


def test_noise_and_silence_hold_no_frame():
    generator = rng()
    for _ in range(50):
        noise = generator.standard_normal(3000) + 1j * generator.standard_normal(3000)
        assert detect(noise) is None and listen(noise) is None
    assert listen(np.zeros(3000)) is None
    assert listen(np.zeros(10)) is None


@pytest.mark.parametrize("length", [0, 1, 100, LONGEST])
@pytest.mark.parametrize("width", [2, 4])
def test_a_packet_arrives_with_its_length(length, width):
    config = Config(bits_per_symbol=width)
    data = bytes(rng().integers(0, 256, length, dtype=np.uint8))
    x = np.r_[np.zeros(211), send(data, config), np.zeros(90)]
    got = listen(awgn(carrier_offset(x, 0.4 / 64), 0.01, rng()), config)
    assert got.ok and got.data == data and got.start == 211


def test_a_packet_cut_short_fails_its_check():
    sent = send(bytes(range(200)))
    got = listen(np.r_[np.zeros(50), sent[: len(sent) // 2], np.zeros(len(sent))])
    assert got is not None and not got.ok


def test_too_long_a_packet_is_refused():
    with pytest.raises(ValueError, match="at most"):
        send(bytes(LONGEST + 1))


def test_known_channel_matches_theory_in_noise():
    measured = bit_error_rate(PLAIN, 4, rng(), frames=200, fading=False, genie=True)
    assert measured == pytest.approx(float(ber_bpsk(10**0.4)), rel=0.08)


def test_multipath_becomes_flat_rayleigh_on_each_subcarrier():
    measured = bit_error_rate(PLAIN, 8, rng(), frames=600, powers=MULTIPATH, genie=True)
    assert measured == pytest.approx(float(ber_bpsk_rayleigh(10**0.8)), rel=0.08)


def test_prefix_shorter_than_the_channel_leaves_errors_that_no_power_removes():
    powers = exponential_profile(12, 6.0)

    def ber(cp):
        config = Config(bits_per_symbol=4, coded=False, cp=cp, advance=0)
        return bit_error_rate(config, 60, rng(), frames=40, powers=powers, genie=True)

    assert ber(0) > ber(4) > ber(8) > 0.001
    assert ber(16) == 0


def test_estimating_the_channel_costs_little():
    real = bit_error_rate(PLAIN, 10, rng(), frames=200, powers=MULTIPATH, cfo=0.3, delay=40)
    ideal = float(ber_bpsk_rayleigh(10))
    assert ideal < real < 2 * ideal


def test_coding_across_subcarriers_beats_fading():
    real = dict(frames=100, powers=MULTIPATH, cfo=0.3, delay=40)
    plain = bit_error_rate(PLAIN, 20, rng(), **real)
    coded = bit_error_rate(Config(), 20, rng(), **real)
    assert plain > 1e-3
    assert coded < plain / 20


def test_a_channel_that_moves_during_the_frame_breaks_the_estimate():
    length = Config().frame_length(960)

    def ber(turns):
        return bit_error_rate(Config(), 25, rng(), frames=20, powers=MULTIPATH, doppler=turns / length)

    assert ber(0.01) < 1e-3
    assert ber(1.0) > 0.1


def test_a_moving_channel_has_no_single_response():
    with pytest.raises(ValueError, match="no single response"):
        bit_error_rate(PLAIN, 10, rng(), frames=1, doppler=1e-4, genie=True)


def test_a_truncated_recording_still_returns_bits():
    sent = transmit(rng().integers(0, 2, 480))
    assert len(receive(sent[: len(sent) // 2], 480).bits) == 480


def test_noise_level_counts_the_code_rate():
    assert n0_for(0, Config()) == pytest.approx(2 * n0_for(0, PLAIN))


@pytest.mark.parametrize("bad", [dict(bits_per_symbol=3), dict(cp=65), dict(cp=2, advance=3)])
def test_bad_settings_are_refused(bad):
    with pytest.raises(ValueError):
        Config(**bad)


def test_command_prints_every_table(capsys):
    main(["--frames", "2"])
    out = capsys.readouterr().out
    for heading in ("known channel", "whole receiver", "prefix against", "changes during"):
        assert heading in out
