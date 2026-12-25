import base64
import json

from learned.demo import run


def test_behind_a_saturated_amplifier_the_network_does_best():
    result = run(echoes=False)
    json.dumps(result)
    assert dict(result["facts"])["Fewest errors"] == "neural network"
    (picture,) = result["images"]
    assert len(base64.b64decode(picture["pixels"])) == 3 * picture["width"] * picture["height"]


def test_on_a_linear_link_it_does_not():
    assert dict(run(drive=0, training=1000)["facts"])["Fewest errors"] == "linear equaliser"
