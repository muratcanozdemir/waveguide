# Usage: python -m cellular users --reuse N | mix run schedule.exs N
[reuse] = System.argv()
reuse = String.to_integer(reuse)
cells = :stdio |> IO.read(:eof) |> Network.parse()

IO.puts("#{length(cells)} cells, #{length(Enum.concat(cells))} users, reuse #{reuse}: Mbit/s")
IO.puts("policy             cell  median user  worst 5%  fairness")

for policy <- [:round_robin, :max_rate, :proportional_fair] do
  r = Network.schedule(policy, cells, reuse)

  :io.format("~-17s ~5.1f ~12.2f ~9.3f ~9.2f~n", [
    Atom.to_string(policy),
    r.cell_bps / 1.0e6,
    r.median_user_bps / 1.0e6,
    r.edge_user_bps / 1.0e6,
    r.fairness
  ])
end
