defmodule Network do
  @moduledoc """
  A scheduler in every cell of a network, each cell a task of its own. The users and their SINR
  come from the Python simulation (`python -m cellular users`); the scheduling is stage 16's LTE.
  """

  @doc """
  Cells from text: one line per cell, the SINR in dB of each of its users. An empty line is a
  cell with no users.
  """
  def parse(""), do: []

  def parse(text) do
    text
    |> String.replace_suffix("\n", "")
    |> String.split("\n")
    |> Enum.map(fn line -> line |> String.split() |> Enum.map(&number/1) end)
  end

  defp number(word) do
    {value, ""} = Float.parse(word)
    value
  end

  # ANCHOR: schedule
  @doc """
  Run every cell's scheduler at once. With a reuse of n, a cell has 1/n of the spectrum.
  Options are those of `Lte.run/3`. Rates are in bit/s. A cell with no users carries
  nothing, and counts in the mean cell rate.
  """
  def schedule(policy, cells, reuse, opts \\ []) do
    seed = Keyword.get(opts, :seed, 1)

    results =
      cells
      |> Enum.with_index()
      |> Task.async_stream(
        fn
          {[], _cell} -> %{throughput_bps: []}
          {sinrs, cell} -> Lte.run(policy, sinrs, Keyword.put(opts, :seed, seed + cell))
        end,
        timeout: :infinity
      )
      |> Enum.map(fn {:ok, result} -> result end)

    users = Enum.flat_map(results, fn r -> Enum.map(r.throughput_bps, &(&1 / reuse)) end)

    %{
      cell_bps: Enum.sum(users) / length(cells),
      median_user_bps: percentile(users, 50),
      edge_user_bps: percentile(users, 5),
      fairness: Lte.jain(users)
    }
  end

  # ANCHOR_END: schedule

  @doc "The value below which p per cent of the values lie (nearest rank)."
  def percentile([], _p), do: 0.0

  def percentile(values, p) do
    sorted = Enum.sort(values)
    Enum.at(sorted, max(ceil(p / 100 * length(sorted)) - 1, 0))
  end
end
