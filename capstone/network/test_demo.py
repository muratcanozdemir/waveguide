import json

from network.demo import run


def rates(result):
    return [float(text.split()[0]) for _, text in result["facts"][:2]]


def test_the_default_run_is_shared():
    result = run()
    json.dumps(result)
    assert sum(rates(result)) > 4.5
    assert float(result["facts"][2][1]) > 0.95


def test_loss_without_retries_hurts_the_radio_user():
    a, c = rates(run(loss=2, retries=0))
    assert a < 0.5 * c


def test_a_cut_link_runs():
    assert sum(rates(run(cut_at=5))) < 3.2
