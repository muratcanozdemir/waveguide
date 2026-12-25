import base64
import json

from ais.demo import run


def test_every_ship_is_named_and_placed():
    result = run()
    json.dumps(result)
    facts = dict(result["facts"])
    assert facts["Messages read"] == "10 of 10"
    assert facts["Wrong messages accepted"] == "0"
    assert sum(" at " in text and "no name" not in text for _, text in result["facts"][2:]) == 5
    (picture,) = result["images"]
    assert len(base64.b64decode(picture["pixels"])) == 3 * picture["width"] * picture["height"]


def test_ships_fade_into_the_noise():
    assert int(dict(run(snr_db=2)["facts"])["Messages read"].split()[0]) < 5
