import base64
import json

from codes.demo import run


def wrong(result):
    return {term.split(":")[0]: int(value.split(",")[0]) for term, value in result["facts"][:-1]}


def test_the_default_picture_arrives_only_through_the_modern_codes():
    result = run()
    json.dumps(result)
    got = wrong(result)
    assert got["LDPC"] == got["turbo"] == got["polar"] == 0
    assert got["uncoded"] > got["convolutional"] > 0
    for picture in result["images"]:
        assert len(base64.b64decode(picture["pixels"])) == picture["width"] * picture["height"]


def test_below_the_limit_nothing_arrives():
    got = wrong(run(ebn0_db=0.0, size=1, iterations=5))
    assert min(got.values()) > 0
