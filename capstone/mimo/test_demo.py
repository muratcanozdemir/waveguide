import json

import pytest

from mimo.demo import ARRANGEMENTS, run


def wrong_bits(result):
    """With one antenna, and with the arrangement chosen."""
    return [int(value.split()[0]) for _, value in result["facts"][:2]]


def test_a_second_antenna_repairs_the_picture():
    result = run()
    json.dumps(result)
    one, two = wrong_bits(result)
    assert one > 100
    assert two < one / 5


@pytest.mark.parametrize("arrangement", ARRANGEMENTS)
def test_every_arrangement_runs(arrangement):
    assert len(run(arrangement=arrangement)["images"]) == 3


def test_two_streams_take_less_time():
    assert float(run(arrangement="mmse")["facts"][2][1]) < 0.75
