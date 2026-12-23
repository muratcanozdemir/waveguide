import numpy as np
import pytest

from codes import ldpc, polar
from codes.__main__ import main
from codes.link import CODES, K, errors, limit_db


def message(seed=0):
    return np.random.default_rng(seed).integers(0, 2, K)


@pytest.mark.parametrize("name", CODES)
def test_every_code_returns_what_was_sent_without_noise(name):
    encode, decode = CODES[name]
    sent = message()
    assert np.array_equal(decode(20.0 * encode(sent) - 10), sent)


def test_ldpc_words_satisfy_every_check():
    for seed in range(5):
        word = ldpc.encode(message(seed))
        assert len(word) == ldpc.N and ldpc.failing(word) == 0
    word[7] ^= 1
    assert ldpc.failing(word) > 0


def test_the_ldpc_matrix_has_no_cycle_of_four():
    pairs = set()
    bits_of_check = [set(row) for block in ldpc.checks() for row in block.tolist()]
    for check in bits_of_check:
        ordered = sorted(check)
        for i, a in enumerate(ordered):
            for b in ordered[i + 1 :]:
                assert (a, b) not in pairs
                pairs.add((a, b))


def test_the_polar_transform_undoes_itself():
    u = np.random.default_rng(0).integers(0, 2, polar.N)
    assert np.array_equal(polar.transform(polar.transform(u)), u)


def test_polar_positions():
    assert int((~polar.frozen()).sum()) == K + polar.CRC_BITS
    # The first position is the worst and the last the best.
    means = polar.reliability()
    assert means.argmin() == 0 and means.argmax() == polar.N - 1


def test_the_crc_notices_any_single_error():
    sent = message()
    good = polar.crc(sent)
    for i in (0, 100, K - 1):
        flipped = sent.copy()
        flipped[i] ^= 1
        assert not np.array_equal(polar.crc(flipped), good)


def test_the_modern_codes_beat_the_old_one():
    wrong = {name: errors(name, 2.5, 20)[0] for name in CODES}
    assert wrong["LDPC"] == 0 and wrong["polar, list of 8"] == 0
    assert 0 < wrong["convolutional"] < wrong["uncoded"]


def test_a_list_decodes_more_than_one_path_does():
    assert errors("polar, list of 8", 1.5, 30)[1] < errors("polar, SC", 1.5, 30)[1]


def test_no_code_works_below_shannons_limit():
    for name in ("LDPC", "polar, list of 8"):
        assert errors(name, limit_db() - 0.5, 5)[1] == 1


def test_shannons_limit_for_two_levels():
    assert limit_db(0.5) == pytest.approx(0.187, abs=0.005)
    assert limit_db(0.75) == pytest.approx(1.63, abs=0.02)


def test_the_command_prints_its_tables(capsys):
    main(["--blocks", "1"])
    assert "Bit error rate" in capsys.readouterr().out
