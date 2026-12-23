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

  test "code multiplexing shares the 15 codes among at most four users" do
    reports = for rate <- [1.0, 5.0, 4.0, 3.0, 2.0], do: {rate * 1.0e6, 1.0e6}
    assert Hsdpa.grants(:max_rate, reports, 0, 15) == [{1, 15}]
    assert Hsdpa.grants(:max_rate, reports, 0, 10) == [{1, 10}, {2, 5}]
    assert Hsdpa.grants(:max_rate, reports, 0, 5) == [{1, 5}, {2, 5}, {3, 5}]
    assert Hsdpa.grants(:max_rate, reports, 0, 1) == [{1, 1}, {2, 1}, {3, 1}, {4, 1}]
    assert Hsdpa.grants(:round_robin, reports, 1, 5) == [{3, 5}, {4, 5}, {0, 5}]
  end

  test "users served together share the TTI" do
    result = Hsdpa.run(:round_robin, @snrs, ttis: 100, codes_per_user: 5)
    assert result.ttis_served == [75, 75, 75, 75]
  end

  test "impossible runs are refused" do
    assert_raise ArgumentError, fn -> Hsdpa.run(:max_rate, Enum.drop([1], 1)) end
    assert_raise ArgumentError, fn -> Hsdpa.run(:max_rate, [1], ttis: 0) end
    assert_raise ArgumentError, fn -> Hsdpa.run(:max_rate, [1], codes_per_user: 16) end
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
