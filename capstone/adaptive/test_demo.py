import json

import pytest

from adaptive.demo import BLOCKS, run


def delivered(result):
    return float(dict(result["facts"])["Delivered"].split()[0])


def test_a_run_has_a_point_for_every_block():
    result = run()
    json.dumps(result)
    for plot in result["lines"]:
        for series in plot["series"]:
            assert len(series["data"]) == BLOCKS


def test_a_better_channel_carries_more():
    assert delivered(run(snr_db=25)) > 2 * delivered(run(snr_db=5))


def test_following_the_channel_beats_the_fastest_fixed_scheme():
    assert delivered(run(snr_db=12)) > delivered(run(snr_db=12, scheme=7))


@pytest.mark.parametrize("harq", ["chase", "none"])
def test_every_kind_of_retransmission_runs(harq):
    assert run(harq=harq, outer_loop=False, report_error_db=2)["lines"]
