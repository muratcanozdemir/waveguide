import numpy as np
import pytest

from voice.call import call, distortion, playout_delays
from voice.codecs import CODECS, FRAME, PulseCoder
from voice.lpc import analyse, autocorrelation, levinson, predictor, synthesise
from voice.path import bursty_losses, over_radio, queueing_delays
from voice.speech import speech

VOICE = speech(3.0)


def test_levinson_solves_the_normal_equations():
    r = autocorrelation(VOICE[1000:1160])
    a = predictor(levinson(r))
    toeplitz = np.array([[r[abs(i - j)] for j in range(10)] for i in range(10)])
    assert a[1:] == pytest.approx(np.linalg.solve(toeplitz, -r[1:]))
    assert np.all(np.abs(np.roots(a)) < 1)


def test_synthesis_undoes_analysis():
    a = predictor(levinson(autocorrelation(VOICE[1000:1160])))
    before, x = VOICE[990:1000], VOICE[1000:1160]
    assert synthesise(analyse(x, a, before), a, before) == pytest.approx(x)


def test_silence_has_no_predictor():
    assert not levinson(np.zeros(11)).any()


@pytest.mark.parametrize("name", CODECS)
def test_each_codec_sends_the_bits_it_claims(name):
    kind = CODECS[name]
    bits = kind().encode(VOICE[1600 : 1600 + FRAME])
    assert len(bits) == kind.bits_per_frame == kind.rate // 50
    assert set(bits) <= {0, 1}
    assert kind().decode(bits).shape == (FRAME,)


def test_fewer_bits_cost_more_distortion():
    got = [distortion(VOICE, call(VOICE, codec).played) for codec in ("mulaw", "pulses", "vocoder")]
    assert got[0] < 3 < got[1] < 8 < got[2]


def test_the_pulse_coder_follows_the_waveform():
    played = call(VOICE, "pulses").played
    original = VOICE[: len(played)]
    assert 10 * np.log10(np.sum(original**2) / np.sum((original - played) ** 2)) > 6


def test_a_concealed_frame_carries_on_and_fades():
    decoder, encoder = PulseCoder(), PulseCoder()
    spoken = decoder.decode(encoder.encode(VOICE[1600 : 1600 + FRAME]))
    for _ in range(12):
        last = decoder.conceal(0.6)
    assert np.abs(last).max() < 0.05 * np.abs(spoken).max()


@pytest.mark.parametrize("codec", CODECS)
def test_repeating_beats_silence(codec):
    silent, repeated = (
        distortion(VOICE, call(VOICE, codec, loss=0.15, conceal=c).played) for c in ("silence", "repeat")
    )
    assert repeated < silent


def test_losses_come_in_bursts_of_the_asked_length():
    lost = bursty_losses(200_000, 0.1, 4.0, np.random.default_rng(0))
    starts = np.sum(lost[1:] & ~lost[:-1])
    assert lost.mean() == pytest.approx(0.1, rel=0.05)
    assert lost.sum() / starts == pytest.approx(4.0, rel=0.05)


def test_more_loss_than_the_bursts_allow_is_refused():
    with pytest.raises(ValueError):
        bursty_losses(10, 0.9, 2.0, np.random.default_rng(0))


def test_other_traffic_adds_delay():
    quiet, busy = (queueing_delays(500, load, np.random.default_rng(0)) for load in (0.0, 0.7))
    assert quiet == pytest.approx(0.041)
    assert np.all(busy >= quiet - 1e-12) and busy.mean() > quiet.mean() + 0.01


def test_the_radio_hop_delivers_or_admits_it_did_not():
    bits = np.random.default_rng(0).integers(0, 2, 270)
    assert np.array_equal(over_radio(bits, 15, np.random.default_rng(1)), bits)
    assert over_radio(bits, -5, np.random.default_rng(1)) is None


@pytest.mark.parametrize("code", ["conv", "ldpc"])
def test_a_word_of_zeros_does_not_pass_the_check(monkeypatch, code):
    heard = type("Heard", (), {"bits": np.zeros(286, int)})
    if code == "conv":
        monkeypatch.setattr("voice.path.receive", lambda *a, **k: heard)
    else:
        monkeypatch.setattr("voice.path.fec.decode", lambda soft, length, rate: np.zeros(length, int))
    assert over_radio(np.ones(270, int), 10, np.random.default_rng(0), code) is None


def test_the_stronger_code_spoils_fewer_packets():
    weak = {code: call(VOICE, ebn0_db=4.5, code=code).damaged for code in ("conv", "ldpc")}
    assert weak["ldpc"] < weak["conv"] / 3


@pytest.mark.parametrize("spare", ["vocoder", "full"])
def test_a_spare_copy_covers_for_lost_packets(spare):
    def run(spare, loss):
        calls = [call(VOICE, loss=loss, spare=spare, seed=seed) for seed in range(4)]
        return np.mean([distortion(VOICE, c.played) for c in calls]), calls[0]

    (plain, without), (covered, with_spare) = run(None, 0.15), run(spare, 0.15)
    assert covered < plain - 0.2
    assert with_spare.mouth_to_ear == pytest.approx(without.mouth_to_ear + 0.02)
    assert run(spare, 0.0)[0] == pytest.approx(run(None, 0.0)[0])


def test_unknown_choices_of_protection_are_refused():
    with pytest.raises(ValueError, match="spare"):
        call(VOICE, spare="twice")
    with pytest.raises(ValueError, match="code"):
        call(VOICE, ebn0_db=8, code="turbo")


def test_the_adaptive_buffer_moves_only_in_pauses():
    delays = np.linspace(0.04, 0.1, 100)
    pauses = np.arange(100) % 25 == 0
    due = playout_delays(delays, pauses)
    assert np.all(np.diff(due)[~pauses[1:]] == 0) and due[-1] > due[0]


def test_an_adaptive_buffer_is_quicker_than_a_long_fixed_one():
    long, adaptive = call(VOICE, load=0.6, buffer=0.2), call(VOICE, load=0.6)
    assert adaptive.mouth_to_ear < long.mouth_to_ear
    assert adaptive.late < call(VOICE, load=0.6, buffer=0.045).late / 4


@pytest.mark.parametrize("codec", CODECS)
def test_a_call_that_loses_everything_is_silent(codec):
    got = call(VOICE, codec, ebn0_db=-5)
    assert got.missing == got.packets and not got.played.any()


def test_an_unknown_concealment_is_refused():
    with pytest.raises(ValueError):
        call(VOICE, conceal="guess")
