import json

from cdma.demo import run


def facts(result):
    return dict(result["facts"])


def percent(result, name):
    return float(facts(result)[name].rstrip("%"))


def test_the_default_run_shows_the_rake_and_the_control_working():
    result = run()
    json.dumps(result)
    assert percent(result, "Downlink bits wrong, with these fingers") < percent(
        result, "Downlink bits wrong, with one finger"
    )
    assert percent(result, "Uplink bits wrong, farthest phone") < 5


def test_without_control_the_far_phone_is_lost():
    assert percent(run(control=False), "Uplink bits wrong, farthest phone") > 20
