import base64
import json

from passive.demo import run


def facts(result):
    return dict(result["facts"])


def test_both_ships_are_found():
    result = run()
    json.dumps(result)
    assert sum(text.endswith("dB up") for text in facts(result).values()) == 2
    (picture,) = result["images"]
    assert len(base64.b64decode(picture["pixels"])) == picture["width"] * picture["height"]


def test_without_cancelling_they_drown():
    assert sum(text == "not found" for text in facts(run(cancel=False, echo_db=-45)).values()) >= 1
