import json

from cellsearch.demo import run


def test_the_default_run_finds_both_cells_and_places_the_phone():
    result = run()
    json.dumps(result)
    facts = dict(result["facts"])
    assert facts["Cells found"] == "2" and "Cell 17" in facts and "Cell 318" in facts
    assert "5.0" in facts["Cell hears it"] or "4.9" in facts["Cell hears it"]


def test_in_heavy_noise_nothing_is_found():
    assert dict(run(snr_db=-15.0)["facts"])["Cells found"] == "0"


def test_a_neighbour_underneath_is_found_only_by_cancelling():
    found = [dict(run(later=1.0, weaker_db=10.0, snr_db=10.0, cancel=c)["facts"]) for c in (False, True)]
    assert [f["Cells found"] for f in found] == ["1", "2"]
