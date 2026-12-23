import base64
import json

import pytest

from chirp.demo import MAX_BYTES, run


def facts(result):
    return dict(result["facts"])


def test_the_message_arrives_from_below_the_noise():
    result = run()
    json.dumps(result)
    assert facts(result)["Received"] == "Hello, far away!"
    assert facts(result)["Checksum"] == "correct"
    (picture,) = result["images"]
    assert len(base64.b64decode(picture["pixels"])) == picture["width"] * picture["height"]


def test_deep_noise_is_reported():
    assert facts(run(snr_db=-20))["Checksum"] == "failed"


@pytest.mark.parametrize("sf", [7, 10])
def test_long_and_empty_messages_run(sf):
    assert len(facts(run(message="x" * 99, sf=sf, snr_db=0))["Received"]) == MAX_BYTES
    assert facts(run(message="", sf=sf, coded=False, snr_db=0))["Checksum"] == "correct"
