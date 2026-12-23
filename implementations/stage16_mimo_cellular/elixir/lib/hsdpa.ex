defmodule Hsdpa do
  @moduledoc """
  A 3G HSDPA Node-B packet scheduler. Every 2 ms TTI one user gets the whole shared channel.
  Each user is a process holding its own channel state and average throughput.
  """

  @tti_s 0.002
  @chip_rate 3.84e6
  @peak_bps 14.4e6
  # SNR gap of practical coding and modulation from Shannon capacity (linear).
  @gap 3.0

  defmodule User do
    use GenServer

    def start_link(opts), do: GenServer.start_link(__MODULE__, opts)

    @doc "Advance the channel one TTI and return {achievable rate, average throughput}."
    def report(user), do: GenServer.call(user, :report)

    @doc "Tell the user how many bits it received in this TTI (0 if not scheduled)."
    def serve(user, bits), do: GenServer.call(user, {:serve, bits})

    def total_bits(user), do: GenServer.call(user, :total)

    @impl true
    def init(opts) do
      rng = :rand.seed_s(:exsss, Keyword.fetch!(opts, :seed))
      {re, rng} = :rand.normal_s(0.0, 0.5, rng)
      {im, rng} = :rand.normal_s(0.0, 0.5, rng)

      {:ok,
       %{
         mean_snr: :math.pow(10, Keyword.fetch!(opts, :snr_db) / 10),
         correlation: Keyword.get(opts, :correlation, 0.95),
         window: Keyword.get(opts, :window, 100),
         rate: Keyword.fetch!(opts, :rate),
         h: {re, im},
         rng: rng,
         average: 1.0,
         total: 0.0
       }}
    end

    @impl true
    def handle_call(:report, _from, state) do
      # First-order Gauss-Markov Rayleigh fading: unit mean power, correlated in time.
      rho = state.correlation
      spread = 0.5 * (1 - rho * rho)
      {wr, rng} = :rand.normal_s(0.0, spread, state.rng)
      {wi, rng} = :rand.normal_s(0.0, spread, rng)
      {re, im} = state.h
      h = {rho * re + wr, rho * im + wi}
      snr = state.mean_snr * (elem(h, 0) ** 2 + elem(h, 1) ** 2)
      {:reply, {state.rate.(snr), state.average}, %{state | h: h, rng: rng}}
    end

    def handle_call({:serve, bits}, _from, state) do
      # Exponentially weighted average throughput in bit/s.
      average = state.average + (bits / 0.002 - state.average) / state.window
      {:reply, :ok, %{state | average: average, total: state.total + bits}}
    end

    def handle_call(:total, _from, state), do: {:reply, state.total, state}
  end

  @doc "Achievable rate in bit/s at a linear SNR, limited by the peak rate."
  def rate(snr), do: min(@peak_bps, @chip_rate * :math.log2(1 + snr / @gap))

  @doc "Index of the user to serve. reports is a list of {rate, average}."
  def pick(:round_robin, reports, tti), do: rem(tti, length(reports))
  def pick(:max_rate, reports, _tti), do: best(reports, fn {rate, _average} -> rate end)

  def pick(:proportional_fair, reports, _tti),
    do: best(reports, fn {rate, average} -> rate / max(average, 1.0) end)

  defp best(reports, metric) do
    reports |> Enum.map(metric) |> Enum.with_index() |> Enum.max_by(&elem(&1, 0)) |> elem(1)
  end

  @doc "Jain's fairness index: 1 when all equal, 1/n when one user gets everything."
  def jain(values) do
    squares = values |> Enum.map(&(&1 * &1)) |> Enum.sum()
    if squares == 0, do: 0.0, else: Enum.sum(values) ** 2 / (length(values) * squares)
  end

  @doc """
  Simulate one cell. snrs_db has the mean SNR of each user. Options: :ttis, :window (PF averaging
  length in TTIs), :correlation (of the fading from one TTI to the next) and :seed.
  """
  def run(policy, snrs_db, opts \\ []) do
    ttis = Keyword.get(opts, :ttis, 2000)
    seed = Keyword.get(opts, :seed, 1)

    users =
      for {snr_db, i} <- Enum.with_index(snrs_db) do
        {:ok, user} =
          User.start_link(
            [snr_db: snr_db, seed: seed * 1000 + i, rate: &rate/1] ++
              Keyword.take(opts, [:window, :correlation])
          )

        user
      end

    served =
      Enum.reduce(0..(ttis - 1), List.duplicate(0, length(users)), fn tti, counts ->
        reports = Enum.map(users, &User.report/1)
        chosen = pick(policy, reports, tti)
        {rate, _average} = Enum.at(reports, chosen)

        for {user, i} <- Enum.with_index(users) do
          User.serve(user, if(i == chosen, do: rate * @tti_s, else: 0.0))
        end

        List.update_at(counts, chosen, &(&1 + 1))
      end)

    throughput = Enum.map(users, &(User.total_bits(&1) / (ttis * @tti_s)))
    Enum.each(users, &GenServer.stop/1)

    %{
      throughput_bps: throughput,
      cell_bps: Enum.sum(throughput),
      fairness: jain(throughput),
      ttis_served: served
    }
  end
end
