defmodule LivebookHarness do
  @moduledoc """
  Stands in for `Kino.listen/2` outside Livebook. It submits a form with its defaults, with every
  option of every select, and with each text or number field left blank. An error in the callback
  stops the script.
  """

  def listen(%{attrs: %{fields: fields}}, callback) do
    defaults = Map.new(fields, fn {name, input} -> {name, input.attrs.default} end)

    changed =
      Enum.flat_map(fields, fn {name, input} ->
        Enum.map(values(input.attrs), &Map.put(defaults, name, &1))
      end)

    submissions = [defaults | changed]
    Enum.each(submissions, &callback.(%{data: &1}))
    IO.puts("form submitted #{length(submissions)} times")
  end

  defp values(%{type: :select, options: options}), do: Enum.map(options, &elem(&1, 0))
  defp values(%{type: :number}), do: [nil]
  defp values(%{type: :text}), do: [""]
end
