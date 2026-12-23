defmodule NetworkTest do
  use ExUnit.Case, async: true

  @cells [[0.0, 10.0, 20.0], [5.0, 15.0]]

  test "cells are read one line each, the empty ones included" do
    assert Network.parse("1.5 -3.00\n\n20.00\n") == [[1.5, -3.0], [], [20.0]]
    assert Network.parse("1.0\n\n") == [[1.0], []]
    assert Network.parse("") == []
  end

  test "a cell with no users lowers the mean cell rate" do
    one = Network.schedule(:round_robin, [[10.0]], 1, subframes: 100)
    two = Network.schedule(:round_robin, [[10.0], []], 1, subframes: 100)
    assert_in_delta two.cell_bps, one.cell_bps / 2, 1.0
    assert Network.schedule(:round_robin, [[]], 1).edge_user_bps == 0.0
  end

  test "percentiles by nearest rank" do
    assert Network.percentile([4, 1, 3, 2], 50) == 2
    assert Network.percentile([4, 1, 3, 2], 5) == 1
    assert Network.percentile([4, 1, 3, 2], 100) == 4
  end

  test "a cell's rate is what its own scheduler gives" do
    one = Network.schedule(:proportional_fair, [[5.0, 15.0]], 1, seed: 3, subframes: 100)
    alone = Lte.run(:proportional_fair, [5.0, 15.0], seed: 3, subframes: 100)
    assert_in_delta one.cell_bps, alone.cell_bps, 1.0
  end

  test "a larger reuse divides the spectrum" do
    whole = Network.schedule(:round_robin, @cells, 1, subframes: 100)
    third = Network.schedule(:round_robin, @cells, 3, subframes: 100)
    assert_in_delta third.cell_bps, whole.cell_bps / 3, 1.0
  end

  test "max rate carries the most and proportional fair treats users better" do
    best = Network.schedule(:max_rate, @cells, 1, subframes: 500)
    fair = Network.schedule(:proportional_fair, @cells, 1, subframes: 500)
    assert best.cell_bps > fair.cell_bps
    assert fair.edge_user_bps > best.edge_user_bps
  end
end
