defmodule HsdpaTest do
  use ExUnit.Case, async: true

  @snrs [0, 5, 10, 20]

  test "rate grows with SNR and is capped at the peak" do
    assert Hsdpa.rate(0.0) == 0.0
    assert Hsdpa.rate(10.0) > Hsdpa.rate(1.0)
    assert Hsdpa.rate(1.0e9) == 14.4e6
  end

  test "each policy picks by its own metric" do
    reports = [{1.0e6, 1.0e5}, {5.0e6, 5.0e6}, {2.0e6, 1.0e6}]
    assert Hsdpa.pick(:round_robin, reports, 4) == 1
    assert Hsdpa.pick(:max_rate, reports, 0) == 1
    assert Hsdpa.pick(:proportional_fair, reports, 0) == 0
  end

  test "Jain index" do
    assert Hsdpa.jain([2, 2, 2]) == 1.0
    assert Hsdpa.jain([9, 0, 0]) == 1 / 3
  end

  test "policies trade cell throughput against fairness" do
    [rr, max, pf] = Enum.map([:round_robin, :max_rate, :proportional_fair], &Hsdpa.run(&1, @snrs))

    assert rr.ttis_served == [500, 500, 500, 500]
    assert max.cell_bps > pf.cell_bps
    assert pf.cell_bps > rr.cell_bps
    assert pf.fairness > max.fairness
  end

  test "the same seed gives the same run" do
    assert Hsdpa.run(:proportional_fair, @snrs, ttis: 100) ==
             Hsdpa.run(:proportional_fair, @snrs, ttis: 100)
  end
end
