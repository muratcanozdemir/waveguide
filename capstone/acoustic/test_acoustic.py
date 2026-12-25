import numpy as np
import pytest
from ofdm.modem import receive, transmit
from scipy.io import wavfile
from scipy.signal import resample_poly

from acoustic import FS, hear, play
from acoustic.__main__ import main, read_wav, write_wav
from acoustic.link import CONFIG, ask, converse, hear_request
from acoustic.packets import BITS, PAYLOAD, parse, parse_request, request, split
from acoustic.passband import to_audio, to_baseband
from acoustic.room import room

DATA = bytes(np.random.default_rng(0).integers(0, 256, 300, dtype=np.uint8))


def rng():
    return np.random.default_rng(3)


@pytest.mark.parametrize("size", [0, 1, PAYLOAD, PAYLOAD + 1, 300])
def test_packets_carry_the_file(size):
    packets = split(DATA[:size])
    assert all(len(bits) == BITS for bits in packets)
    parsed = [parse(bits) for bits in packets]
    assert [p[0] for p in parsed] == list(range(len(packets)))
    assert {p[1] for p in parsed} == {len(packets)}
    assert b"".join(p[2] for p in parsed) == DATA[:size]


def test_one_wrong_bit_is_noticed():
    bits = split(DATA)[0]
    for i in range(0, BITS, 7):
        damaged = bits.copy()
        damaged[i] ^= 1
        assert parse(damaged) is None


def test_a_file_too_long_for_the_header_is_refused():
    with pytest.raises(ValueError, match="too long"):
        split(bytes(0x10000 * PAYLOAD))


def test_passband_and_back():
    # Band-limited noise: everything inside what the modem occupies.
    spectrum = np.zeros(600, complex)
    spectrum[:200] = rng().standard_normal(200) + 1j * rng().standard_normal(200)
    baseband = np.fft.ifft(spectrum)
    assert to_baseband(to_audio(baseband)) == pytest.approx(baseband, abs=1e-9)


def test_audio_stays_in_its_band():
    audio = play(DATA)
    power = np.abs(np.fft.rfft(audio)) ** 2
    f = np.fft.rfftfreq(len(audio), 1 / FS)
    assert np.sum(power[(f >= 3000) & (f <= 9000)]) > 0.999 * power.sum()
    assert np.max(np.abs(audio)) == pytest.approx(0.9)


@pytest.mark.parametrize(
    "conditions",
    [
        dict(),
        dict(snr_db=10),
        dict(reverb_s=0.001),
        dict(clock_ppm=100),
        dict(clock_ppm=-100),
        dict(gain=0.001),
    ],
    ids=str,
)
def test_the_file_survives_a_room(conditions):
    got = hear(room(play(DATA), rng(), **conditions))
    assert got.data == DATA
    assert got.total == 5 and got.missing == []


@pytest.mark.parametrize("ppm", [300, -600, 1000])
def test_a_clock_error_is_found_and_undone(ppm):
    got = hear(room(play(DATA), rng(), clock_ppm=ppm))
    assert got.data == DATA
    assert abs(got.clock_ppm - ppm) <= 250


def test_a_request_names_its_packets_and_is_not_taken_for_one():
    bits = request([3, 700])
    assert parse_request(bits) == ([3, 700], 1)
    assert parse(bits) is None
    assert parse_request(split(DATA)[0]) is None
    assert hear_request(room(ask([0, 4], 2), rng(), clock_ppm=400)) == ([0, 4], 2)
    assert hear_request(np.zeros(FS)) is None


def test_only_what_is_missing_is_sent_again():
    turns = []

    def channel(audio):
        turns.append(len(audio))
        heard = audio.copy()
        if len(turns) == 1:
            fifth = len(audio) // 5
            heard[2 * fifth : 3 * fifth] = 0  # the third packet is drowned out
        return room(heard, rng())

    got, sent = converse(DATA, channel)
    assert got.data == DATA
    assert len(sent) == 3 and len(sent[2]) < 0.3 * len(sent[0])


def test_when_nothing_is_heard_the_whole_file_is_sent_again():
    turns = []

    def channel(audio):
        turns.append(len(audio))
        return np.zeros(FS) if len(turns) == 1 else room(audio, rng())

    got, sent = converse(DATA, channel)
    assert got.data == DATA and len(sent) == 3 and len(sent[0]) == len(sent[2])


def same_room(seed, **conditions):
    """A room that keeps its echoes from one recording to the next, with new noise."""
    noise = np.random.default_rng([seed, 1])
    return lambda audio: room(audio, np.random.default_rng(seed), noise_rng=noise, **conditions)


def test_a_version_moves_the_bits_and_is_read_back():
    bits = split(DATA)[0]
    plain, moved = transmit(bits, CONFIG), transmit(bits, CONFIG, version=2)
    assert not np.allclose(plain, moved)
    assert np.array_equal(receive(moved, BITS, CONFIG, version=2).bits, bits)


@pytest.mark.parametrize(
    "seed, conditions, readable",
    [(2, dict(reverb_s=0.016), True), (1, dict(snr_db=1), False)],
    ids=["echo", "nothing readable"],
)
def test_copies_that_fail_alone_are_added_up(seed, conditions, readable):
    once = hear(same_room(seed, **conditions)(play(DATA)))
    assert once.data is None and bool(once.total) == readable
    assert once.soft and set(once.soft) >= set(once.missing)
    got, _ = converse(DATA, same_room(seed, **conditions))
    assert got.data == DATA and got.soft == {}


def test_a_request_that_names_nothing_asks_for_it_all():
    assert hear_request(room(ask([], 2), rng())) == ([], 2)


def test_the_command_asks_and_answers(tmp_path):
    source, first, request_, second, copy = (tmp_path / n for n in ("in", "1.wav", "ask.wav", "2.wav", "out"))
    source.write_bytes(DATA)
    audio = play(DATA)
    fifth = len(audio) // 5
    audio[2 * fifth : 3 * fifth] = 0
    write_wav(first, audio)
    assert main(["receive", str(first), str(copy), "--ask", str(request_)]) == 1
    assert main(["send", str(source), str(second), "--answer", str(request_)]) == 0
    assert main(["receive", str(first), str(second), str(copy)]) == 0
    assert copy.read_bytes() == DATA
    assert main(["send", str(source), str(second), "--answer", str(first)]) == 1


def test_an_empty_file_arrives():
    assert hear(room(play(b""), rng())).data == b""


@pytest.mark.parametrize("conditions", [dict(reverb_s=0.05), dict(clock_ppm=3000)], ids=str)
def test_too_much_echo_or_clock_error_is_reported_not_guessed(conditions):
    got = hear(room(play(DATA), rng(), **conditions))
    assert got.data is None


@pytest.mark.parametrize("audio", [np.zeros(0), np.zeros(FS), rng().standard_normal(FS)], ids=len)
def test_nothing_is_heard_in_silence_or_noise(audio):
    got = hear(audio)
    assert got.data is None and got.total == 0


def test_a_lost_packet_is_named_and_a_repeat_covers_it():
    once, twice = play(DATA), play(DATA, repeat=2)
    for audio in (once, twice):
        third = len(once) // 5
        audio[2 * third : 3 * third] = 0  # something drowns out the third packet
    got = hear(once)
    assert got.data is None and got.missing == [2]
    assert hear(twice).data == DATA


@pytest.mark.parametrize("kind", ["mono", "stereo at 44.1 kHz", "unsigned 8-bit"])
def test_recordings_in_other_formats(tmp_path, kind):
    audio, path = play(DATA), tmp_path / "heard.wav"
    if kind == "mono":
        write_wav(path, audio)
    elif kind == "unsigned 8-bit":
        wavfile.write(path, FS, np.round(audio * 127 + 128).astype(np.uint8))
    else:
        slow = resample_poly(audio, 44_100, FS).astype(np.float32)
        wavfile.write(path, 44_100, np.stack([slow, slow], axis=1))
    assert hear(read_wav(path)).data == DATA


def test_send_and_receive_a_file(tmp_path, capsys):
    source, wav, copy = tmp_path / "in", tmp_path / "out.wav", tmp_path / "copy"
    source.write_bytes(DATA)
    assert main(["send", str(source), str(wav), "--repeat", "2"]) == 0
    assert main(["receive", str(wav), str(copy)]) == 0
    assert copy.read_bytes() == DATA
    assert "received 300 bytes in 5 packets" in capsys.readouterr().out


def test_demo_reports_success_and_failure(capsys):
    assert main(["demo"]) == 0
    assert main(["demo", "--snr", "-10"]) == 1
    assert "failed" in capsys.readouterr().err
