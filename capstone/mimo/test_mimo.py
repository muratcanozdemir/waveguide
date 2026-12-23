import numpy as np
import pytest
from channel import rayleigh_taps
from stage11_digital_modulation.signals import ber_bpsk_rayleigh
from stage16_mimo_cellular.signals import ber_bpsk_mrc

from mimo import Config, receive, transmit
from mimo.__main__ import main
from mimo.experiments import MULTIPATH, error_rates, through

ARRANGEMENTS = [
    dict(),
    dict(rx=2),
    dict(mode="alamouti", tx=2),
    dict(mode="alamouti", tx=2, rx=3),
    dict(tx=2, rx=2),
    dict(tx=4, rx=4),
    dict(mode="mmse", tx=2, rx=2),
    dict(mode="mmse", tx=4, rx=6),
]


def rng():
    return np.random.default_rng(6)


@pytest.mark.parametrize("coded", [False, True])
@pytest.mark.parametrize("settings", ARRANGEMENTS, ids=str)
def test_every_arrangement_recovers_a_clean_frame(settings, coded):
    config = Config(coded=coded, bits_per_symbol=4, **settings)
    generator = rng()
    bits = generator.integers(0, 2, 1000)
    taps = np.array(
        [[rayleigh_taps(MULTIPATH, generator) for _ in range(config.tx)] for _ in range(config.rx)]
    )
    got = receive(through(transmit(bits, config), taps, 1e-12, generator), len(bits), config)
    assert np.array_equal(got.bits, bits)
    true = np.moveaxis(np.fft.fft(taps, 64), 2, 0)
    loaded = np.r_[1:27, 38:64]
    assert got.channel[loaded] == pytest.approx(true[loaded], abs=1e-4)


@pytest.mark.parametrize("settings", ARRANGEMENTS, ids=str)
def test_the_antennas_together_send_unit_energy(settings):
    config = Config(**settings)
    sent = transmit(rng().integers(0, 2, 20000), config)
    # 48 of the 64 subcarriers carry data.
    assert np.sum(np.mean(np.abs(sent) ** 2, axis=1)) == pytest.approx(48 / 64, rel=0.05)


def test_the_noise_power_is_read_from_the_empty_subcarriers():
    config = Config(tx=2, rx=2)
    generator = rng()
    taps = np.ones((2, 2, 1))
    got = receive(through(transmit(np.zeros(20000, int), config), taps, 0.3, generator), 20000, config)
    assert got.noise == pytest.approx(0.3, rel=0.05)


@pytest.mark.parametrize(
    "settings, theory",
    [
        (dict(), ber_bpsk_rayleigh(10.0)),
        (dict(rx=2), ber_bpsk_mrc(10.0, 2)),
        (dict(mode="alamouti", tx=2), ber_bpsk_mrc(5.0, 2)),
        (dict(mode="alamouti", tx=2, rx=2), ber_bpsk_mrc(5.0, 4)),
        (dict(tx=2, rx=2), ber_bpsk_rayleigh(10.0)),
        (dict(tx=2, rx=4), ber_bpsk_mrc(10.0, 3)),
    ],
    ids=["1x1", "mrc", "alamouti", "alamouti-2rx", "zf", "zf-4rx"],
)
def test_measured_error_rate_matches_theory(settings, theory):
    config = Config(coded=False, **settings)
    frames = 2000 if theory < 1e-3 else 600  # rare errors come in bursts, one faded frame at a time
    measured = error_rates(config, 10, rng(), frames=frames, genie=True)[0]
    assert measured == pytest.approx(float(theory), rel=0.3 if theory < 1e-3 else 0.1)


@pytest.mark.parametrize("settings, order", [(dict(), 1), (dict(rx=2), 2)], ids=["1x1", "mrc"])
def test_diversity_makes_the_curve_steeper(settings, order):
    config = Config(coded=False, **settings)
    low, high = (error_rates(config, db, rng(), frames=600, genie=True)[0] for db in (8, 14))
    # Order L falls by about a factor of 10^L for each 10 dB; 6 dB here, not yet at the limit.
    assert np.log10(low / high) / 0.6 == pytest.approx(order, abs=0.3)


def test_mmse_beats_zero_forcing_in_noise():
    zf, mmse = (
        error_rates(Config(mode=mode, tx=2, rx=2), 8, rng(), frames=100)[0] for mode in ("zf", "mmse")
    )
    assert mmse < zf


def test_at_the_same_rate_the_code_beats_the_second_stream_in_a_strong_signal():
    stbc = error_rates(Config("alamouti", 2, 2, bits_per_symbol=4), 8, rng(), frames=150)[0]
    two_streams = error_rates(Config("mmse", 2, 2), 8, rng(), frames=150)[0]
    assert stbc < two_streams


def test_more_antennas_deliver_more_given_enough_signal():
    delivered = []
    for n in (1, 2, 4):
        config = Config("mmse", n, n, bits_per_symbol=4)
        lost = error_rates(config, 25 - 10 * np.log10(2 * n), rng(), frames=100)[1]
        delivered.append(2 * n * (1 - lost))
    assert delivered[0] < delivered[1] < delivered[2]


@pytest.mark.parametrize(
    "bad",
    [dict(mode="ml"), dict(tx=3, rx=3), dict(rx=0), dict(mode="alamouti"), dict(tx=2)],
    ids=str,
)
def test_impossible_arrangements_are_refused(bad):
    with pytest.raises(ValueError):
        Config(**bad)


def test_command_prints_every_table(capsys):
    main(["--frames", "2"])
    out = capsys.readouterr().out
    for heading in ("measured and predicted", "Four bits per symbol", "streams as antennas"):
        assert heading in out
