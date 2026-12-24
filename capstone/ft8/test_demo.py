import json

from ft8.demo import run


def facts(result):
    return dict(result["facts"])


def test_the_default_band_is_read():
    result = run()
    json.dumps(result)
    assert facts(result)["Your message"] == "read"
    assert facts(result)["Messages read"] == "6 of 6"


def test_a_message_too_long_is_explained():
    assert "Cannot send that" in facts(run(text="far too long to fit in a slot"))


def test_too_weak_a_station_is_not_read():
    assert facts(run(snr_db=-28, stations=1))["Your message"] == "not read"
