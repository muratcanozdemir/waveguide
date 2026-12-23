import base64
import json

from radar.demo import run


def facts(result):
    return dict(result["facts"])


def detected(**controls):
    return facts(run(**controls))["Detected"].split("\n")


def test_the_default_road_is_seen():
    result = run()
    json.dumps(result)
    assert len(facts(result)["Detected"].split("\n")) == 4
    for picture in result["images"]:
        assert len(base64.b64decode(picture["pixels"])) == 3 * picture["width"] * picture["height"]


def test_a_car_beside_yours_is_told_apart_only_when_far_enough():
    assert len(detected(apart=4, traffic=False)) == 1
    assert len(detected(apart=25, traffic=False)) == 2


def test_a_fast_car_seems_to_come_closer():
    (text,) = detected(speed=25, traffic=False)
    assert "closer" in text


def test_nothing_is_heard_of_a_faint_far_car():
    assert detected(distance=120, strength=-10, traffic=False) == ["nothing"]


def test_fewer_chirps_still_run():
    assert len(detected(chirps=32)) >= 3
