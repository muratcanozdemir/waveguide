import base64
import json

from doa.demo import run


def facts(result):
    return dict(result["facts"])


def errors(result):
    return [float(e.split()[0]) for e in facts(result)["Position errors"].split(",")]


def test_the_default_pair_is_found_and_placed():
    result = run()
    json.dumps(result)
    assert facts(result)["Middle array finds"].startswith("2:")
    assert max(errors(result)) < 10
    (picture,) = result["images"]
    assert len(base64.b64decode(picture["pixels"])) == 3 * picture["width"] * picture["height"]
    assert [s["name"] for s in result["lines"][0]["series"]] == ["beamformer", "Capon", "MUSIC"]


def test_the_beamformer_sees_a_close_pair_as_one():
    assert (
        facts(run(apart=8, method="beamformer"))["Middle array finds"].startswith("1:")
        or max(errors(run(apart=8, method="beamformer"))) > 10
    )


def test_one_transmitter_and_smoothing_run():
    assert max(errors(run(apart=0))) < 5
    assert facts(run(apart=20, coherent=True, smoothing=True))["Middle array finds"].startswith("2:")
