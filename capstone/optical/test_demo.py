import json

from optical.demo import run


def test_the_default_run_shows_what_backpropagation_buys():
    result = run()
    json.dumps(result)
    linear, back = (series["data"] for series in result["lines"][0]["series"])
    assert max(back) > max(linear) + 2
    assert dict(result["facts"])["Distance"] == "1600 km"
