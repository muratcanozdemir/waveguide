import json

from satellite.demo import run


def gigabytes(result):
    return float(dict(result["facts"])["Data delivered"].split()[0])


def test_adapting_delivers_more_than_a_fixed_scheme():
    adaptive = run()
    json.dumps(adaptive)
    assert gigabytes(adaptive) > 1.5 * gigabytes(run(mode="constant"))


def test_without_tracking_most_of_the_pass_is_lost():
    assert gigabytes(run(tracking="none")) < 0.6 * gigabytes(run())


def test_the_controls_extremes_run():
    for settings in ({"altitude_km": 2000.0, "highest_deg": 15.0}, {"altitude_km": 300.0, "rain_db": 15.0}):
        run(**settings)
