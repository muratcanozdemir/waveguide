import base64
import io
import json
import wave

from weaksignal.demo import run


def facts(result):
    return dict(result["facts"])


def test_the_default_slot_is_read():
    result = run()
    json.dumps(result)
    assert facts(result)["Your message"] == "read: HELLO WORLD"
    assert len(facts(result)["Decoded"].split("\n")) == 4
    (audio,) = result["audio"]
    with wave.open(io.BytesIO(base64.b64decode(audio["wav"]))) as file:
        assert file.getnframes() == 15 * file.getframerate()
    (image,) = result["images"]
    assert len(base64.b64decode(image["pixels"])) == image["width"] * image["height"]


def test_a_covered_message_needs_subtraction():
    assert facts(run(others=0, covered=True, passes=1))["Your message"] == "not read"
    assert facts(run(others=0, covered=True))["Your message"].startswith("read")
