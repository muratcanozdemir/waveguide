import json

from receiver.demo import MAX_BYTES, run


def facts(result):
    return dict(result["facts"])


def test_the_message_arrives():
    result = run()
    json.dumps(result)
    assert facts(result)["Received"] == "Hello from a software-defined radio!"
    assert facts(result)["Checksum"] == "correct"


def test_heavy_noise_is_reported():
    assert facts(run(esn0_db=3))["Checksum"].startswith("failed")


def test_long_and_empty_messages_run():
    assert len(facts(run(message="x" * 500))["Received"]) == MAX_BYTES
    assert facts(run(message=""))["Checksum"] == "correct"
