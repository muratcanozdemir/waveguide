import base64
import json

import pytest

from pictures.demo import run


@pytest.mark.parametrize("mode", ["sstv", "apt"])
def test_a_good_link_delivers_the_picture(mode):
    result = run(mode)
    json.dumps(result)
    assert int(dict(result["facts"])["Average error of a pixel"].split()[0]) < 25
    for picture in result["images"]:
        size = picture["width"] * picture["height"]
        assert len(base64.b64decode(picture["pixels"])) in (size, 3 * size)


def test_under_the_noise_there_is_no_picture():
    assert "no header" in dict(run(snr_db=-3)["facts"])["Mode in the header"]
