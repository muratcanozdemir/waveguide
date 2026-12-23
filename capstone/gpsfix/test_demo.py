import base64
import json

from gpsfix.demo import run


def facts(result):
    return dict(result["facts"])


def test_the_default_recording_is_placed():
    result = run()
    json.dumps(result)
    assert float(facts(result)["Error of the average"].split()[0]) < 5
    assert facts(result)["Position"].startswith("41.0000")
    for picture in result["images"]:
        assert len(base64.b64decode(picture["pixels"])) == 3 * picture["width"] * picture["height"]


def test_too_few_satellites_say_so():
    result = run(count=3)
    assert facts(result)["Position"].startswith("no fix")
    assert result["lines"] == []
