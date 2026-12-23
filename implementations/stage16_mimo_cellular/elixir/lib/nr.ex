defmodule Nr do
  @moduledoc """
  5G NR resource allocation on a 20 MHz carrier with a choice of numerology, serving two kinds of
  user in the same cell: full-buffer broadband (eMBB) and periodic small packets that must arrive
  quickly (URLLC).
  """

  # numerology => {subcarrier spacing in kHz, slot length in ms, resource blocks in 20 MHz}
  @numerologies %{0 => {15, 1.0, 106}, 1 => {30, 0.5, 51}, 2 => {60, 0.25, 24}}
  @elements_per_block 168
  @max_efficiency 7.4
  @gap 3.0
  @group 4

  defmodule User do
    use GenServer

    def start_link(opts), do: GenServer.start_link(__MODULE__, opts)

    @doc "Start a slot at time now (ms): move the channel and queue any packets that arrived."
    def report(user, now), do: GenServer.call(user, {:report, now})

    @doc "report/2 for every user at once: all are asked before any reply is awaited."
    def report_all(users, now) do
      users
      |> Enum.map(&:gen_server.send_request(&1, {:report, now}))
      |> Enum.map(fn request ->
        {:reply, report} = :gen_server.receive_response(request, :infinity)
        report
      end)
    end

    @doc "Deliver up to bits in the slot that ends at time finish (ms)."
    def serve(user, bits, finish), do: GenServer.call(user, {:serve, bits, finish})

    def stats(user), do: GenServer.call(user, :stats)

    @impl true
    def init(opts) do
      rng = :rand.seed_s(:exsss, Keyword.fetch!(opts, :seed))
      {re, rng} = :rand.normal_s(0.0, 0.5, rng)
      {im, rng} = :rand.normal_s(0.0, 0.5, rng)
      period = Keyword.get(opts, :period_ms, 5.0)
      # Packets do not arrive on slot boundaries, so start at a random offset.
      {offset, rng} = :rand.uniform_s(rng)

      {:ok,
       %{
         kind: Keyword.fetch!(opts, :kind),
         mean_snr: :math.pow(10, Keyword.fetch!(opts, :snr_db) / 10),
         bits_per_block: Keyword.fetch!(opts, :bits),
         correlation: Keyword.fetch!(opts, :correlation),
         packet_bits: Keyword.get(opts, :packet_bits, 256),
         period: period,
         next_arrival: offset * period,
         queue: [],
         latencies: [],
         h: {re, im},
         rng: rng,
         average: 1.0,
         total: 0.0,
         slot_ms: Keyword.fetch!(opts, :slot_ms),
         window_ms: Keyword.fetch!(opts, :window_ms)
       }}
    end

    @impl true
    def handle_call({:report, now}, _from, state) do
      rho = state.correlation
      spread = 0.5 * (1 - rho * rho)
      {wr, rng} = :rand.normal_s(0.0, spread, state.rng)
      {wi, rng} = :rand.normal_s(0.0, spread, rng)
      {re, im} = state.h
      h = {rho * re + wr, rho * im + wi}
      per_block = state.bits_per_block.(state.mean_snr * (elem(h, 0) ** 2 + elem(h, 1) ** 2))
      state = arrivals(%{state | h: h, rng: rng}, now)
      queued = state.queue |> Enum.map(&elem(&1, 1)) |> Enum.sum()
      {:reply, {state.kind, per_block, state.average, queued}, state}
    end

    def handle_call({:serve, bits, finish}, _from, state) do
      {queue, latencies, used} = drain(state.queue, bits, finish, state.latencies, 0.0)
      delivered = if state.kind == :embb, do: bits, else: used
      rate = delivered / (state.slot_ms / 1000)
      average = state.average + (rate - state.average) * state.slot_ms / state.window_ms

      {:reply, :ok,
       %{
         state
         | queue: queue,
           latencies: latencies,
           average: average,
           total: state.total + delivered
       }}
    end

    def handle_call(:stats, _from, state),
      do: {:reply, Map.take(state, [:kind, :total, :latencies, :queue]), state}

    defp arrivals(%{kind: :urllc, next_arrival: at} = state, now) when at <= now do
      queue = state.queue ++ [{at, state.packet_bits}]
      arrivals(%{state | queue: queue, next_arrival: at + state.period}, now)
    end

    defp arrivals(state, _now), do: state

    # Deliver queued packets in order. A packet's latency ends with the slot that completes it.
    defp drain([{at, left} | rest], bits, finish, done, used) when bits >= left,
      do: drain(rest, bits - left, finish, [finish - at | done], used + left)

    defp drain([{at, left} | rest], bits, _finish, done, used) when bits > 0,
      do: {[{at, left - bits} | rest], done, used + bits}

    defp drain(queue, _bits, _finish, done, used), do: {queue, done, used}
  end

  def numerology(mu), do: Map.fetch!(@numerologies, mu)

  def block_bits(snr),
    do: @elements_per_block * min(@max_efficiency, :math.log2(1 + snr / @gap))

  @doc """
  Blocks per user for one slot. reports are {kind, bits per block, average, queued bits}.
  Queued URLLC data is served first; the rest goes to eMBB users in groups of #{@group} blocks,
  each group to the best proportional-fair metric, discounting blocks already given in this slot.
  """
  def allocate(reports, blocks) do
    indexed = Enum.with_index(reports)

    {grants, free} =
      Enum.reduce(indexed, {%{}, blocks}, fn
        {{:urllc, per_block, _average, queued}, i}, {grants, free} when queued > 0 ->
          need = if per_block > 0, do: ceil(queued / per_block), else: free
          given = min(need, free)
          {Map.put(grants, i, given), free - given}

        _other, acc ->
          acc
      end)

    embb = for {{:embb, per_block, average, _}, i} <- indexed, do: {i, per_block, average}
    share(grants, free, embb)
  end

  defp share(grants, 0, _embb), do: grants
  defp share(grants, _free, []), do: grants

  defp share(grants, free, embb) do
    size = min(@group, free)

    {winner, _, _} =
      Enum.max_by(embb, fn {i, per_block, average} ->
        per_block / (max(average, 1.0) * (1 + Map.get(grants, i, 0)))
      end)

    share(Map.update(grants, winner, size, &(&1 + size)), free - size, embb)
  end

  @doc """
  Simulate. users is a list of keyword lists with :kind (:embb or :urllc) and :snr_db, and for
  URLLC optionally :packet_bits and :period_ms. Options: :numerology (0, 1, 2), :duration_ms,
  :window_ms (the proportional-fair averaging time, the same for every numerology) and :seed.
  The URLLC latencies cover delivered packets only. Packets still queued at the end are counted in
  :urllc_undelivered, and :urllc_oldest_wait_ms is how long the oldest of them has waited.
  """
  def run(users, opts \\ []) do
    mu = Keyword.get(opts, :numerology, 1)
    {_scs, slot_ms, blocks} = numerology(mu)
    duration = Keyword.get(opts, :duration_ms, 500)
    seed = Keyword.get(opts, :seed, 1)
    slots = round(duration / slot_ms)
    window_ms = Keyword.get(opts, :window_ms, 100)

    if slots < 1, do: raise(ArgumentError, ":duration_ms must cover at least one slot")
    if window_ms < slot_ms, do: raise(ArgumentError, ":window_ms must be at least one slot")

    pids =
      for {spec, i} <- Enum.with_index(users) do
        {:ok, pid} =
          User.start_link(
            spec ++
              [
                seed: seed * 1000 + i,
                bits: &block_bits/1,
                slot_ms: slot_ms,
                window_ms: window_ms,
                # The same fading speed in real time, whatever the slot length.
                correlation: :math.pow(0.95, slot_ms)
              ]
          )

        pid
      end

    for slot <- 0..(slots - 1) do
      now = slot * slot_ms
      reports = User.report_all(pids, now)
      grants = allocate(reports, blocks)

      for {{pid, {_kind, per_block, _, _}}, i} <- pids |> Enum.zip(reports) |> Enum.with_index() do
        User.serve(pid, Map.get(grants, i, 0) * per_block, now + slot_ms)
      end
    end

    stats = Enum.map(pids, &User.stats/1)
    Enum.each(pids, &GenServer.stop/1)

    latencies = Enum.flat_map(stats, & &1.latencies)
    end_ms = slots * slot_ms
    waits = for %{queue: queue} <- stats, {at, _bits} <- queue, do: end_ms - at
    embb_bits = for %{kind: :embb, total: bits} <- stats, reduce: 0.0, do: (sum -> sum + bits)

    %{
      embb_bps: embb_bits / (slots * slot_ms / 1000),
      urllc_packets: length(latencies),
      urllc_mean_ms: if(latencies == [], do: nil, else: Enum.sum(latencies) / length(latencies)),
      urllc_max_ms: Enum.max(latencies, fn -> nil end),
      urllc_undelivered: length(waits),
      urllc_oldest_wait_ms: Enum.max(waits, fn -> nil end),
      per_user_bits: Enum.map(stats, & &1.total)
    }
  end
end
