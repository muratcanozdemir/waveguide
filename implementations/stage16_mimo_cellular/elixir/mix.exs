defmodule Waveguide.MixProject do
  use Mix.Project

  # No dependencies: the schedulers are plain Elixir. The Livebooks add Kino for their controls.
  def project do
    [app: :waveguide_scheduling, version: "0.1.0", elixir: "~> 1.18", deps: []]
  end
end
