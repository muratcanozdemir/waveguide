# Capstone: passive radar

A radar usually sends a signal and waits for the echo. A **passive** radar sends nothing: it
listens to a transmitter that is there anyway, such as a television mast, and finds things by the
echoes they return of it. It needs two receivers, one pointed at the mast and one at the targets,
and a lot of arithmetic.

## Try it

Two made-up ships among the hills. Weaken their echoes, or leave the direct signal in. Python is
downloaded when you first touch the demo, so the first run takes a while.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="passive">
<form>
<label>Ship speed <input type="range" name="speed" min="2" max="15" value="8"> <output></output> m/s of path</label>
<label>Echo <input type="range" name="echo_db" min="-60" max="-20" value="-35"> <output></output> dB</label>
<label>Listen for <select name="seconds"><option value="1">1 s</option><option value="4" selected>4 s</option></select></label>
<label><input type="checkbox" name="cancel" checked> Remove what stands still</label>
<label>Sea number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
<span class="demo-presets">Try:
<button type="button" data-preset='{"echo_db": -52}'>Faint</button>
<button type="button" data-preset='{"echo_db": -52, "seconds": 1}'>Faint, listening briefly</button>
<button type="button" data-preset='{"echo_db": -45, "cancel": false}'>Nothing removed</button>
</span>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
 reference ────┬─▶ line up ─▶ cancel what stands still ─▶ delay and Doppler map ─▶ detect ─▶ track
 surveillance ─┘
```

| Package | Role | Background |
|---|---|---|
| `passive` | alignment, cancelling, the map, detection, tracking, and a made-up scene | [Fourier transform](03-fourier-transform.md), [Filtering](05-filtering.md) |

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m passive
PYTHONPATH=implementations:capstone uv run python -m passive surveillance.ci8 reference.ci8
```

## The problem

The surveillance antenna hears the mast directly, and its reflections from buildings and hills,
tens of thousands of times more strongly than a ship's echo. Everything wanted is under
everything unwanted. Three steps pull it out [1].

First, the two receivers must be lined up, sample for sample:

```python
{{#include ../capstone/passive/radar.py:align}}
```

Second, whatever is a copy of the reference that does not change is subtracted:

```python
{{#include ../capstone/passive/radar.py:cancel}}
```

Third, each remaining echo is found by its delay and its **Doppler shift** together. A digital
television signal looks like noise, so it matches itself only at exactly the right delay [2].
Adding up seconds of it gains some 70 dB:

```python
{{#include ../capstone/passive/radar.py:map}}
```

## Telling echoes from noise

A peak counts if it stands well above what is usual at its delay:

```python
{{#include ../capstone/passive/radar.py:detect}}
```

and if it is still there a moment later:

```python
{{#include ../capstone/passive/radar.py:track}}
```

## On a real recording

Jean-Michel Friedt recorded two such channels in Sendai, Japan, one antenna towards the digital
television mast and one towards ships entering the port, at 509 MHz (CC BY 4.0) [3]. The second
stream starts 8946 samples after the first. Four seconds of it give this map. Delay runs to the
right, up to 17.6 km of extra path, and Doppler from -40 Hz at the bottom to 40 Hz at the top. The
line across the middle is what stands still, and the dot above it moves:

![Range and Doppler map with one echo standing out](passive-sendai.png)

Over two minutes that echo is there in all 29 stretches of four seconds, some 47 dB above the
background, its extra path falling from 12.3 to 11.3 km. There is a check that needs no outside
knowledge. The Doppler shift says the path shortens at 8.0 m/s, and the change in delay says
8.7 m/s. A sample of delay is 146 m, so they agree about as well as the delay can be read.

Nobody recorded where the ships were, so this shows that something moved as a ship would, not
which ship it was. The tracker also reports a weak peak at 1.5 km for six frames, whose delay
grows while its Doppler says it shrinks. It is not a real target.

## What it does

Fraction of simulated trials in which a ship is found, against the strength of its echo below the
direct signal:

| Listening | -60 dB | -55 dB | -50 dB | -45 dB | -40 dB |
|---|---|---|---|---|---|
| 0.5 s | 0.00 | 0.05 | 0.55 | 1.00 | 1.00 |
| 2 s | 0.00 | 0.95 | 1.00 | 1.00 | 1.00 |
| 4 s | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 |

Listening longer helps as long as the target holds its speed. One that changes speed smears
across several Doppler cells, and more time then adds little.

## In real systems

Antennas matter most: the reference must see the mast cleanly, and the surveillance antenna
should see as little of it as possible. Several transmitters or several receivers turn delays into
positions on a map, and antenna arrays add bearings, as in [direction finding](capstone-doa.md).

## Testing

The tests in `capstone/passive/` line up shifted streams, cancel a still scene, find an echo
40 dB under the direct signal at its delay and speed, find nothing where nothing moves, and check
the tracker. The tests in `capstone/recordings/` follow the ship through the first 24 seconds, too short a time to measure the change of delay well.

## Assumptions and choices

- The reference antenna's signal is taken as what was sent.
- The canceller covers 36 samples of delay, about 5 km of extra path.
- Echoes slower than 3 Hz of Doppler, under 2 m/s of path, are not reported.

## Not implemented

- Positions on a map, which need more than one delay.
- FM radio as the transmitter: no public recording of it was found that could be fetched.
- Cancelling that follows a changing scene within a stretch.

## References

1. F. Colone, D. W. O'Hagan, P. Lombardo and C. J. Baker, "A multistage processing algorithm for disturbance removal and target detection in passive bistatic radar", *IEEE Transactions on Aerospace and Electronic Systems*, vol. 45, no. 2, 2009.
2. H. D. Griffiths and C. J. Baker, *An Introduction to Passive Radar*, Artech House, 2017.
3. J.-M. Friedt, passive radar recordings of ships, on [iqengine.org](https://iqengine.org/); see [github.com/jmfriedt/passive_radar](https://github.com/jmfriedt/passive_radar).
