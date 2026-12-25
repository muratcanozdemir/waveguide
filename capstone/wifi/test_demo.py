import base64
import json

from wifi.demo import run


def test_the_default_networks_are_all_heard():
    result = run()
    json.dumps(result)
    assert dict(result["facts"])["Frames read"] == "4 of 4"
    (picture,) = result["images"]
    assert len(base64.b64decode(picture["pixels"])) == 3 * picture["width"] * picture["height"]


def test_too_much_noise_loses_them():
    assert dict(run(mbps=54, snr_db=8)["facts"])["Frames read"] == "0 of 4"
