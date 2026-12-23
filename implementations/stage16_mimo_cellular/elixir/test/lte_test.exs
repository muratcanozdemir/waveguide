defmodule LteTest do
  use ExUnit.Case, async: true

  test "every block of every subframe has one owner" do
    result = Lte.run(:proportional_fair, [5, 10, 15], subframes: 50)
    assert length(result.grid) == 20
    assert Enum.all?(result.grid, &(length(&1) == Lte.resource_blocks()))
    assert result.grid |> List.flatten() |> Enum.all?(&(&1 in 0..2))
    assert result.grid |> Lte.draw() |> String.split("\n") |> length() == 50
  end

  test "impossible runs are refused" do
    assert_raise ArgumentError, fn -> Lte.run(:max_rate, Enum.drop([1], 1)) end
    assert_raise ArgumentError, fn -> Lte.run(:max_rate, [1], subframes: 0) end
  end

  test "max rate gives each block to the best channel" do
    reports = [
      {List.duplicate(10.0, 25) ++ List.duplicate(1.0, 25), 1.0},
      {List.duplicate(5.0, 50), 1.0}
    ]

    assert Lte.allocate(:max_rate, reports, 0) ==
             List.duplicate(0, 25) ++ List.duplicate(1, 25)
  end

  test "block capacity is capped" do
    assert Lte.block_bits(1.0e9) == 168 * 5.55
  end

  test "channel-aware scheduling gains over round robin, even between equal users" do
    snrs = [10, 10, 10, 10]
    assert Lte.run(:proportional_fair, snrs).cell_bps > 1.2 * Lte.run(:round_robin, snrs).cell_bps
  end

  test "proportional fair is fairer than max rate" do
    snrs = [0, 10, 20]
    assert Lte.run(:proportional_fair, snrs).fairness > Lte.run(:max_rate, snrs).fairness
  end
end
