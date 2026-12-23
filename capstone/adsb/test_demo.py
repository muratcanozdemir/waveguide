import base64
import json

from adsb.demo import run


def facts(result):
    return dict(result["facts"])


def test_the_default_sky_is_mapped():
    result = run()
    json.dumps(result)
    assert facts(result)["Wrong messages accepted"] == "0"
    # All eight aircraft are heard. One overlap costs one of them its name and its position.
    aircraft = [text for _, text in result["facts"][3:]]
    assert len(aircraft) == 8
    assert sum(" at " in text for text in aircraft) == 7
    (picture,) = result["images"]
    assert len(base64.b64decode(picture["pixels"])) == 3 * picture["width"] * picture["height"]


def test_a_crowded_weak_sky_loses_messages():
    decoded = int(facts(run(count=20, snr_db=9, milliseconds=8))["Messages decoded"].split()[0])
    assert 0 < decoded < 60


def test_one_aircraft_runs():
    assert facts(run(count=1))["Messages decoded"] == "4 of 4"
