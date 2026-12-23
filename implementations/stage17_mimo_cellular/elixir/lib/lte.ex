defmodule Lte do
  @moduledoc """
  4G LTE downlink scheduling over a grid of resource blocks (frequency) and 1 ms subframes (time).
  A 10 MHz carrier has 50 resource blocks. Fading differs between subbands, so a scheduler can
  give each user the part of the band where its channel is good.
  """

  @resource_blocks 50
  @subband 5
  # 12 subcarriers x 14 OFDM symbols, ignoring control and reference signal overhead.
  @elements_per_block 168
  @max_efficiency 5.55
  @gap 3.0

  defmodule User do
    use GenServer

    def start_link(opts), do: GenServer.start_link(__MODULE__, opts)

    @doc "Advance the channel one subframe. Returns {bits possible per block, average}."
    def report(user), do: GenServer.call(user, :report)

    @doc "report/1 for every user at once: all are asked before any reply is awaited."
    def report_all(users) do
      users
      |> Enum.map(&:gen_server.send_request(&1, :report))
      |> Enum.map(fn request ->
        {:reply, report} = :gen_server.receive_response(request, :infinity)
        report
      end)
    end

    def serve(user, bits), do: GenServer.call(user, {:serve, bits})
    def total_bits(user), do: GenServer.call(user, :total)

    @impl true
    def init(opts) do
      rng = :rand.seed_s(:exsss, Keyword.fetch!(opts, :seed))

      {gains, rng} =
        Enum.map_reduce(1..Keyword.fetch!(opts, :subbands), rng, fn _, r -> draw(0.5, r) end)

      {:ok,
       %{
         mean_snr: :math.pow(10, Keyword.fetch!(opts, :snr_db) / 10),
         correlation: Keyword.get(opts, :correlation, 0.95),
         window: Keyword.get(opts, :window, 100),
         bits: Keyword.fetch!(opts, :bits),
         subband: Keyword.fetch!(opts, :subband),
         gains: gains,
         rng: rng,
         average: 1.0,
         total: 0.0
       }}
    end

    defp draw(variance, rng) do
      {re, rng} = :rand.normal_s(0.0, variance, rng)
      {im, rng} = :rand.normal_s(0.0, variance, rng)
      {{re, im}, rng}
    end

    @impl true
    def handle_call(:report, _from, state) do
      rho = state.correlation

      {gains, rng} =
        Enum.map_reduce(state.gains, state.rng, fn {re, im}, rng ->
          {{wr, wi}, rng} = draw(0.5 * (1 - rho * rho), rng)
          {{rho * re + wr, rho * im + wi}, rng}
        end)

      blocks =
        Enum.flat_map(gains, fn {re, im} ->
          List.duplicate(state.bits.(state.mean_snr * (re * re + im * im)), state.subband)
        end)

      {:reply, {blocks, state.average}, %{state | gains: gains, rng: rng}}
    end

    def handle_call({:serve, bits}, _from, state) do
      average = state.average + (bits / 0.001 - state.average) / state.window
      {:reply, :ok, %{state | average: average, total: state.total + bits}}
    end

    def handle_call(:total, _from, state), do: {:reply, state.total, state}
  end

  def resource_blocks, do: @resource_blocks

  @doc "Bits one resource block carries in one subframe at a linear SNR."
  def block_bits(snr),
    do: @elements_per_block * min(@max_efficiency, :math.log2(1 + snr / @gap))

  @doc "The owner (user index) of every resource block in one subframe."
  def allocate(:round_robin, reports, tti) do
    n = length(reports)
    for block <- 0..(@resource_blocks - 1), do: rem(div(block, @subband) + tti, n)
  end

  def allocate(policy, reports, _tti) when policy in [:max_rate, :proportional_fair] do
    weighted =
      Enum.map(reports, fn {blocks, average} ->
        weight = if policy == :max_rate, do: 1.0, else: 1.0 / max(average, 1.0)
        Enum.map(blocks, &(&1 * weight))
      end)

    weighted
    |> Enum.zip_with(fn metrics ->
      metrics |> Enum.with_index() |> Enum.max_by(&elem(&1, 0)) |> elem(1)
    end)
  end

  def jain(values) do
    squares = values |> Enum.map(&(&1 * &1)) |> Enum.sum()
    if squares == 0, do: 0.0, else: Enum.sum(values) ** 2 / (length(values) * squares)
  end

  @doc """
  Simulate one cell. Options: :subframes, :window, :correlation and :seed.
  The result includes :grid, the block owners of the last 20 subframes.
  """
  def run(policy, snrs_db, opts \\ []) do
    subframes = Keyword.get(opts, :subframes, 1000)
    seed = Keyword.get(opts, :seed, 1)

    if snrs_db == [], do: raise(ArgumentError, "at least one user is needed")
    if subframes < 1, do: raise(ArgumentError, ":subframes must be at least 1")

    users =
      for {snr_db, i} <- Enum.with_index(snrs_db) do
        {:ok, user} =
          User.start_link(
            [
              snr_db: snr_db,
              seed: seed * 1000 + i,
              bits: &block_bits/1,
              subband: @subband,
              subbands: div(@resource_blocks, @subband)
            ] ++ Keyword.take(opts, [:window, :correlation])
          )

        user
      end

    grid =
      Enum.reduce(0..(subframes - 1), [], fn tti, grid ->
        reports = User.report_all(users)
        owners = allocate(policy, reports, tti)

        for {{user, {blocks, _average}}, i} <- users |> Enum.zip(reports) |> Enum.with_index() do
          bits =
            Enum.zip_reduce(blocks, owners, 0.0, fn b, owner, sum ->
              if owner == i, do: sum + b, else: sum
            end)

          User.serve(user, bits)
        end

        Enum.take([owners | grid], 20)
      end)

    throughput = Enum.map(users, &(User.total_bits(&1) / (subframes * 0.001)))
    Enum.each(users, &GenServer.stop/1)

    %{
      throughput_bps: throughput,
      cell_bps: Enum.sum(throughput),
      fairness: jain(throughput),
      grid: Enum.reverse(grid)
    }
  end

  @doc "The grid as text: one row per resource block, one column per subframe."
  def draw(grid) do
    grid
    |> Enum.zip_with(fn owners -> Enum.map_join(owners, " ", &Integer.to_string/1) end)
    |> Enum.with_index()
    |> Enum.map_join("\n", fn {row, rb} -> String.pad_leading("#{rb}", 3) <> " | " <> row end)
  end
end
