defmodule Network.MixProject do
  use Mix.Project

  # The LTE scheduler is the stage 17 one, used from where it is.
  def project do
    [
      app: :network,
      version: "0.1.0",
      elixir: "~> 1.20",
      deps: [{:waveguide_scheduling, path: "../../../implementations/stage17_mimo_cellular/elixir"}]
    ]
  end
end
