import json

from dsl.demo import run


def number(result, name):
    return float(dict(result["facts"])[name].split()[0])


def test_the_default_run_is_fast_and_right():
    result = run()
    json.dumps(result)
    assert number(result, "Rate after training") > 10
    assert dict(result["facts"])["Bits wrong"] == "none"


def test_the_station_is_worked_round():
    result = run(station=True)
    assert number(result, "Bits wrong with the old table") > 1e-3
    assert dict(result["facts"])["Bits wrong after moving them"] == "none"


def test_a_line_too_long_carries_little_and_does_not_fail():
    assert number(run(km=8.0), "Rate after training") < 0.5
