import numpy as np
import pytest

from ft8 import code, deep
from ft8.__main__ import main, read
from ft8.decoder import decode
from ft8.message import Heard, hash22, pack, unpack
from ft8.radio import COSTAS, DATA, MARKERS, tones
from ft8.sky import slot
from ft8.tables import CHECKS

MESSAGES = (
    "CQ Q1ABC JO21",
    "Q2XYZ Q1ABC -07",
    "Q2XYZ Q1ABC R+12",
    "Q1ABC Q2XYZ RR73",
    "Q1ABC Q2XYZ 73",
    "Q1ABC Q2XYZ",
    "CQ OK2BV JN89",
    "HELLO WORLD",
)


def test_every_parity_row_satisfies_every_check():
    rng = np.random.default_rng(0)
    words = np.stack([code.encode(rng.integers(0, 2, 77)) for _ in range(50)])
    assert code.passes(words).all()
    assert len(CHECKS) == 83 and sorted({sum(b in c for c in CHECKS) for b in range(174)}) == [3]


@pytest.mark.parametrize("text", MESSAGES)
def test_a_message_packs_and_unpacks(text):
    assert unpack(pack(text)) == text


@pytest.mark.parametrize("text", ["THIS IS FAR TOO LONG TO SEND", "lower case"])
def test_what_does_not_fit_is_refused(text):
    with pytest.raises(ValueError):
        pack(text)


def test_a_heard_call_is_recognised_by_its_hash():
    heard = Heard()
    assert heard.find(hash22("PJ4/Q1ABC") >> 10, 12) == "<...>"
    heard.add("PJ4/Q1ABC")
    assert heard.find(hash22("PJ4/Q1ABC") >> 10, 12) == "<PJ4/Q1ABC>"


def test_the_markers_frame_the_data():
    sent = tones(code.encode(pack(MESSAGES[0])))
    assert len(sent) == 79 and len(DATA) == 58
    for marker in MARKERS:
        assert tuple(sent[marker : marker + 7]) == COSTAS


def test_belief_propagation_mends_wrong_bits():
    rng = np.random.default_rng(1)
    word = code.encode(pack(MESSAGES[0]))
    likelihood = 4.0 * (2 * word - 1) + rng.normal(0, 2.5, (1, 174))
    assert np.sum((likelihood[0] > 0) != word) > 3
    bits, good = code.decode(likelihood)
    assert good[0] and np.array_equal(bits[0], word)


def test_judging_symbols_together_makes_fewer_wrong_bits():
    rng = np.random.default_rng(5)
    word = code.encode(pack(MESSAGES[0]))
    clean = np.zeros((40, 79, 8), complex)
    clean[:, np.arange(79), tones(word)] = 1
    noisy = clean + 0.3 * (rng.standard_normal(clean.shape) + 1j * rng.standard_normal(clean.shape))
    wrong = [np.sum((deep.together(noisy, n) > 0) != word) for n in (1, 2, 3)]
    assert wrong[2] < wrong[1] < wrong[0]


def test_ordered_statistics_mends_what_belief_propagation_cannot():
    rng = np.random.default_rng(6)
    word = code.encode(pack(MESSAGES[0]))
    failed = mended = 0
    for _ in range(40):
        likelihood = 4.0 * (2 * word - 1) + rng.normal(0, 3.2, 174)
        if code.decode(likelihood[None])[1][0]:
            continue
        failed += 1
        near, disagreement = deep.ordered(likelihood, 2)
        assert code.passes(near[None]).all() and 0 <= disagreement < 1
        mended += np.array_equal(near, word)
    assert failed >= 10 and mended > failed / 3


def test_a_second_look_reads_weaker_stations():
    read = {False: 0, True: 0}
    for seed in range(12):
        audio = slot([(MESSAGES[0], 1234.0, 0.21, 0.0)], -19.5, np.random.default_rng(seed))
        for closer in read:
            read[closer] += any(d.text == MESSAGES[0] for d in decode(audio, 1, closer=closer))
    assert read[True] >= read[False] + 3


def test_several_stations_are_read_at_once():
    rng = np.random.default_rng(2)
    sent = [
        (MESSAGES[0], 600.0, 0.0, 6.0),
        (MESSAGES[1], 1400.0, 0.7, 0.0),
        (MESSAGES[3], 2200.0, -0.4, 12.0),
    ]
    got = {d.text: d for d in decode(slot(sent, -12, rng))}
    assert set(got) == {s[0] for s in sent}
    for text, frequency, offset, level in sent:
        assert got[text].frequency == pytest.approx(frequency, abs=3.2)
        assert got[text].offset == pytest.approx(offset, abs=0.08)
        assert got[text].snr == pytest.approx(-12 + level, abs=4)


@pytest.mark.parametrize("snr_db", [-15, -3])
def test_the_reported_snr_is_the_one_in_2500_hz(snr_db):
    errors = []
    for seed in range(8):
        audio = slot([(MESSAGES[0], 1000.0 + 37 * seed, 0.0, 0.0)], snr_db, np.random.default_rng(seed))
        errors.append(decode(audio, 1)[0].snr - snr_db)
    assert np.mean(errors) == pytest.approx(0, abs=1)


def test_taking_out_the_strong_station_finds_the_one_under_it():
    sent = [(MESSAGES[0], 1000.0, 0.0, 20.0), (MESSAGES[1], 1015.0, 0.16, 0.0)]
    audio = slot(sent, -12, np.random.default_rng(3))
    assert {d.text for d in decode(audio, 1)} == {MESSAGES[0]}
    assert {d.text for d in decode(audio, 3)} == {MESSAGES[0], MESSAGES[1]}


def test_noise_and_silence_say_nothing():
    assert decode(np.random.default_rng(4).standard_normal(180_000)) == []
    assert decode(np.zeros(180_000), ordered=2) == []


def test_the_command_writes_a_file_it_can_read(tmp_path, capsys):
    path = str(tmp_path / "x.wav")
    main([path, "--send", "cq q1abc jo21"])
    assert len(read(path)) == 180_000
    main([path])
    assert "CQ Q1ABC JO21" in capsys.readouterr().out
