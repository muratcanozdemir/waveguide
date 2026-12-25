import json

from stack.demo import run


def test_the_page_gets_traces_and_sound():
    result = run()
    json.dumps(result)
    assert [len(line["series"][0]["data"]) for line in result["lines"]] == [80] * 4
    assert len(result["audio"]) == 2
    assert dict(result["facts"])["Longest the download stood still"] == "1.01 s"
