import json

import numpy as np
import pytest

from ofdm.demo import ECHOES, picture, run


def wrong_bits(result):
    return int(dict(result["facts"])["Wrong bits"].split()[0])


def test_the_picture_arrives_intact_as_the_page_opens():
    result = run()
    sent, received = result["images"]
    assert sent["pixels"] == received["pixels"]
    assert wrong_bits(result) == 0
    json.dumps(result)


def test_noise_damages_the_picture():
    assert wrong_bits(run(ebn0_db=2)) > 100


def test_long_echoes_need_the_prefix():
    clean = dict(ebn0_db=30, coded=False, echoes="long")
    assert wrong_bits(run(prefix=0, **clean)) > 10 * wrong_bits(run(prefix=16, **clean))


@pytest.mark.parametrize("echoes", ECHOES)
@pytest.mark.parametrize("bits_per_symbol", [2, 4, 6])
def test_every_choice_runs(echoes, bits_per_symbol):
    assert run(echoes=echoes, bits_per_symbol=bits_per_symbol, prefix=8)["images"]


def test_picture_has_the_stated_size():
    assert picture().shape == (64, 64)
    assert picture().dtype == np.uint8
