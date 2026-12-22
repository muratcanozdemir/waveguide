import base64
import io
import json
import wave

from acoustic.demo import LIMIT, run
from acoustic.passband import FS


def received(result):
    return dict(result["facts"])["Received"]


def test_the_message_arrives_as_the_page_opens():
    result = run()
    assert received(result) == "Hello from the waveguide!"
    json.dumps(result)


def test_text_that_looks_like_a_number_or_is_not_ascii_arrives():
    assert received(run(message="42")) == "42"
    assert received(run(message="dalga kılavuzu 🌊")) == "dalga kılavuzu 🌊"


def test_enough_noise_loses_it():
    assert received(run(snr_db=-5)).startswith("nothing")


def test_a_long_message_is_cut_short():
    assert received(run(message="a" * 1000)) == "a" * LIMIT


def test_the_sounds_are_wav_files():
    for sound in run()["audio"]:
        with wave.open(io.BytesIO(base64.b64decode(sound["wav"]))) as file:
            assert file.getframerate() == FS
            assert file.getnframes() > FS / 10
