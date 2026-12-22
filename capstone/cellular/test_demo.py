import base64
import json

import pytest

from cellular.demo import COLUMNS, ROWS, run


def db(result, fact):
    return float(dict(result["facts"])[fact].removeprefix("below ").split()[0])


def test_the_map_has_a_colour_for_every_spot():
    result = run()
    json.dumps(result)
    assert len(base64.b64decode(result["images"][0]["pixels"])) == 3 * COLUMNS * ROWS


def test_reusing_less_often_quietens_the_worst_spots():
    assert db(run(reuse=7), "Worst 5% of the map") > db(run(reuse=1), "Worst 5% of the map") + 5


def test_moving_the_user_changes_what_it_hears():
    fact = "Signal to interference and noise here"
    assert db(run(x=0.1, y=0.9), fact) != db(run(x=0.55, y=0.45), fact)


@pytest.mark.parametrize("reuse", [1, 3, 4, 7])
def test_every_reuse_runs_to_the_edges_of_the_map(reuse):
    assert run(reuse=reuse, x=0.0, y=1.0)["facts"]
