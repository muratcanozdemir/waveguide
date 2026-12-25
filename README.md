# Waveguide

Interactive, Python-first implementations of the telecommunications stack: signals and
systems, channels, digital transmission, information and coding, reliable links, cellular
systems and packet networks. Each stage has a working implementation, tests, and an interactive Jupyter notebook.

**Read the book:** <https://muratcanozdemir.github.io/waveguide/>

## Capstones

Whole systems built from the stages. A page with a demo runs it in the browser at a click.

| Capstone | What it is |
|---|---|
| [OFDM modem](https://muratcanozdemir.github.io/waveguide/capstone-ofdm.html) | bits to samples and back through multipath, carrier offset and noise |
| [Acoustic modem](https://muratcanozdemir.github.io/waveguide/capstone-acoustic.html) | a file sent as sound, through a WAV file or between two computers |
| [Adaptive link](https://muratcanozdemir.github.io/waveguide/capstone-adaptive.html) | modulation and code rate that follow the channel, with hybrid ARQ |
| [MIMO-OFDM](https://muratcanozdemir.github.io/waveguide/capstone-mimo.html) | several antennas on the OFDM modem, for reliability or rate |
| [Cellular network](https://muratcanozdemir.github.io/waveguide/capstone-cellular.html) | frequency reuse, handoff, call blocking and a scheduler in every cell |
| [Single-carrier receiver](https://muratcanozdemir.github.io/waveguide/capstone-receiver.html) | the loops of a software-defined radio: timing, carrier, frame sync and equaliser |
| [Chirp link](https://muratcanozdemir.github.io/waveguide/capstone-chirp.html) | LoRa-style chirps that decode from below the noise |
| [GPS acquisition](https://muratcanozdemir.github.io/waveguide/capstone-gps.html) | the search that finds satellites far below the noise |
| [FM receiver](https://muratcanozdemir.github.io/waveguide/capstone-fm.html) | stereo sound and the station's name from raw samples |
| [Aircraft tracker](https://muratcanozdemir.github.io/waveguide/capstone-adsb.html) | ADS-B pulses to aircraft on a map |
| [FMCW radar](https://muratcanozdemir.github.io/waveguide/capstone-radar.html) | the distance, speed and direction of targets from the echoes of swept tones |
| [Codes of 5G and Wi-Fi](https://muratcanozdemir.github.io/waveguide/capstone-codes.html) | turbo, LDPC and polar codes, decoded close to Shannon's limit |
| [GPS position fix](https://muratcanozdemir.github.io/waveguide/capstone-gpsfix.html) | tracking the satellites, reading the time and solving for the position |
| [Direction finding](https://muratcanozdemir.github.io/waveguide/capstone-doa.html) | where transmitters are, by beamforming, Capon and MUSIC |
| [Weak-signal link](https://muratcanozdemir.github.io/waveguide/capstone-weaksignal.html) | short messages found and decoded far below the noise, in the manner of FT8 |
| [Real recordings](https://muratcanozdemir.github.io/waveguide/capstone-recordings.html) | the FM, aircraft and GPS receivers on signals recorded off the air |
| [Packet network](https://muratcanozdemir.github.io/waveguide/capstone-network.html) | queues, routing and congestion control across several lossy hops |
| [Voice call](https://muratcanozdemir.github.io/waveguide/capstone-voice.html) | speech coded, sent in packets and played out on time |
| [CDMA and the rake](https://muratcanozdemir.github.io/waveguide/capstone-cdma.html) | many users in one band, a rake receiver and fast power control |
| [Reading real FT8](https://muratcanozdemir.github.io/waveguide/capstone-ft8.html) | every station in a recording of the amateur bands, decoded |
| [Optical fibre link](https://muratcanozdemir.github.io/waveguide/capstone-optical.html) | two polarisations through dispersion and nonlinearity to a coherent receiver |
| [DSL modem](https://muratcanozdemir.github.io/waveguide/capstone-dsl.html) | tones loaded with what a copper line can carry, and moved when noise appears |
| [5G cell search](https://muratcanozdemir.github.io/waveguide/capstone-cellsearch.html) | a cell found in noise, its identity and broadcast message read, and random access |
| [Satellite link](https://muratcanozdemir.github.io/waveguide/capstone-satellite.html) | a low-orbit pass: link budget, Doppler tracking and adaptive coding |
| [Reading Wi-Fi](https://muratcanozdemir.github.io/waveguide/capstone-wifi.html) | 802.11a and g frames, down to the check sequence, from real captures |
| [Ship tracker](https://muratcanozdemir.github.io/waveguide/capstone-ais.html) | AIS messages to ships on a map, from real recordings |
| [Pictures from space](https://muratcanozdemir.github.io/waveguide/capstone-pictures.html) | weather satellite and space station pictures, from real recordings |
| [Passive radar](https://muratcanozdemir.github.io/waveguide/capstone-passive.html) | a ship found by the television signal it reflects, in a real recording |
| [A learned receiver](https://muratcanozdemir.github.io/waveguide/capstone-learned.html) | a small neural network against designed equalisers, and when each wins |
| [The whole stack](https://muratcanozdemir.github.io/waveguide/capstone-stack.html) | a download and a call through every layer at once, from fading to TCP |

## Layout

- `doc/`: the book (mdBook source), one chapter per stage
- `implementations/stageNN_*/`: code (`signals.py`) and Jupyter notebooks (`demo.ipynb`)
- `implementations/stage17_mimo_cellular/`: also the 3G, 4G and 5G scheduler Livebooks, with their Elixir code and tests in `elixir/`
- `capstone/`: the capstone packages, each with its tests beside it
- `doc/demo/`: the script and worker behind the demos on the capstone pages; `capstone/*/demo.py` is what they run
- `scripts/build_web.py`: adds the demos' Python sources and example results to the built book
- `tests/`: pytest suite for the stages and the book
- `scripts/check_demos.py`: runs every capstone demo of the built book in Google Chrome
- `scripts/build_demos.sh`: builds the notebooks into a JupyterLite site under `book/demos/`
- `scripts/sync_demos.py`: copies tested code into the notebooks and Livebooks; run it after editing that code
- `scripts/run_livebooks.sh`: checks that the Livebooks evaluate and that their forms work

## Build

```bash
uv sync --all-groups
uv run ruff check . && uv run ruff format --check .
uv run pytest -n auto
(cd implementations/stage17_mimo_cellular/elixir && mix test)   # Elixir 1.20+
(cd capstone/cellular/elixir && mix test)
scripts/run_livebooks.sh
mdbook build                                                    # needs mdbook-katex (see below)
uv run python scripts/build_web.py                              # after mdbook build
uv run python scripts/check_demos.py                            # needs Google Chrome and the network
scripts/build_demos.sh
```

Equations are written as `$...$` and `$$...$$` and rendered by KaTeX. Install the preprocessor with `cargo install mdbook-katex --version 0.10.0 --locked`.

Run a notebook locally:

```bash
uv run jupyter lab implementations/stage01_signals/demo.ipynb
```

The demos run in the browser on GitHub Pages through JupyterLite, so no local install is needed to use them.

Scheduling-heavy cellular material from 3G onwards is implemented in Elixir (Livebook). Open a `.livemd` file in [Livebook](https://livebook.dev) to run it.

Every chapter ends with its references.

## Contributing and citing

[CONTRIBUTING.md](CONTRIBUTING.md) says how to report a mistake or add material. To cite
Waveguide, use [CITATION.cff](CITATION.cff), or "Cite this repository" on GitHub.

## License

The code is under the [MIT License](LICENSE). The book's text and figures in `doc/` are under
[CC BY 4.0](LICENSE-book), except the code in them, which is under the MIT License too.
