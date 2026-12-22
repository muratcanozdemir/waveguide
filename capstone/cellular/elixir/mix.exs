defmodule Network.MixProject do
  use Mix.Project

  # The LTE scheduler is the stage 12 one, used from where it is.
  def project do
    [
      app: :network,
      version: "0.1.0",
      elixir: "~> 1.18",
      deps: [{:waveguide_scheduling, path: "../../../implementations/stage12_mimo_cellular/elixir"}]
    ]
  end
end
