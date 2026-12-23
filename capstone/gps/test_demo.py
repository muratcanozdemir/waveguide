import base64
import json

from gps.demo import run


def facts(result):
    return dict(result["facts"])


def test_every_satellite_of_the_default_sky_is_found():
    result = run()
    json.dumps(result)
    assert facts(result)["Missed"] == "none"
    assert facts(result)["False alarms"] == "none"
    (picture,) = result["images"]
    assert len(base64.b64decode(picture["pixels"])) == picture["width"] * picture["height"]


def test_a_weak_sky_is_missed_and_longer_integration_helps():
    weak = facts(run(cn0=38, looks=1))["Missed"]
    assert weak != "none"
    assert len(facts(run(cn0=38, looks=10))["Missed"]) < len(weak)


def test_a_chosen_satellite_is_shown():
    assert result_title(run(show=9, coherent=10, looks=1)).startswith("Satellite 9:")


def result_title(result):
    return result["images"][0]["title"]


def test_an_empty_sky_says_so_in_every_fact():
    assert set(facts(run(count=0)).values()) == {"none"}


def test_the_delay_plot_is_scaled_to_its_peak():
    assert max(run()["lines"][1]["series"][0]["data"]) == 1
