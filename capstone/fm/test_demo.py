import base64
import io
import json
import wave

from fm.demo import run
from fm.station import AUDIO_RATE


def facts(result):
    return dict(result["facts"])


def decibels(result, fact):
    return float(facts(result)[fact].split()[0])


def test_the_default_broadcast_is_heard_in_stereo():
    result = run()
    json.dumps(result)
    assert facts(result)["Station"] == "WAVEFM  "
    (sound,) = result["audio"]
    with wave.open(io.BytesIO(base64.b64decode(sound["wav"]))) as file:
        assert (file.getnchannels(), file.getframerate(), file.getnframes()) == (2, AUDIO_RATE, AUDIO_RATE)


def test_stereo_is_noisier_than_mono():
    result = run(cnr_db=20)
    ear = decibels(result, "Sound over noise, left ear in stereo")
    both = decibels(result, "Sound over noise, both ears together")
    assert both > ear + 6


def test_a_weak_station_loses_its_name_before_its_sound():
    result = run(cnr_db=7)
    assert facts(result)["Station"] == "no name heard"
    assert decibels(result, "Sound over noise, both ears together") > 10
