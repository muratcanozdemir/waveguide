import base64
import io
import json
import wave

from voice.demo import run


def facts(result):
    return dict(result["facts"])


def test_the_default_call_arrives_whole():
    result = run()
    json.dumps(result)
    assert facts(result)["Packets not played"] == "0 of 150"
    for sound in result["audio"]:
        with wave.open(io.BytesIO(base64.b64decode(sound["wav"]))) as audio:
            assert audio.getnframes() == 24_000


def test_every_impairment_is_counted():
    got = facts(run(radio=True, ebn0_db=4, loss=10, load=60, buffer_ms=60))
    for name in ("Spoiled by the radio", "Lost in the network", "Too late"):
        assert int(got[name]) > 0, name
