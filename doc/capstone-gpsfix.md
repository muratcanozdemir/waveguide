# Capstone: a GPS position fix

[GPS acquisition](capstone-gps.md) finds which satellites are there. This goes the rest of the
way to a place on the map: it stays locked on to each satellite, reads the time from what it
sends, turns the times into distances and solves for where the antenna is. The satellites and
their signals are made up, with the real codes and framing, so no antenna is needed.

## Try it

Use only a few satellites, add the delay of the ionosphere, or move somewhere else. Python is
downloaded when you first touch the demo, and each run processes 2.4 seconds of samples, so it
takes a while.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="gpsfix">
<form>
<label>Latitude <input type="range" name="latitude" min="-80" max="80" value="41"> <output></output>°</label>
<label>Longitude <input type="range" name="longitude" min="-180" max="180" value="29"> <output></output>°</label>
<label>Hour <input type="range" name="hour" min="0" max="23" value="12"> <output></output></label>
<label>Signal strength <input type="range" name="cn0" min="35" max="52" value="45"> <output></output> dB-Hz</label>
<label>Satellites used, at most <input type="range" name="count" min="3" max="12" value="12"> <output></output></label>
<label><input type="checkbox" name="ionosphere"> Ionosphere, uncorrected</label>
<label>Noise number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
<span class="demo-presets">Try:
<button type="button" data-preset='{"count": 4}'>Four satellites</button>
<button type="button" data-preset='{"count": 3}'>Three</button>
<button type="button" data-preset='{"ionosphere": true}'>Ionosphere</button>
<button type="button" data-preset='{"cn0": 38}'>Weak signals</button>
</span>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
 samples ─▶ search ─▶ track ─▶ bits ─▶ time ─▶ distances ─▶ solve ─▶ position
                        ▲                                      ▲
              carrier and code loops              orbits, given to the receiver
```

| Package | Role | Background |
|---|---|---|
| `gpsfix` | the sky, the signal, the loops, the message and the solution | [Sampling](06-sampling.md), [Analog modulation](07-modulation.md), [Probability and random processes](08-probability-and-random-processes.md) |
| `gps` | the codes and the search | [GPS acquisition](capstone-gps.md) |

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m gpsfix
```

The tables below are its output.

## What arrives

Each satellite's signal is delayed by its flight, some 70 ms, which changes as it moves. That
one delay sets the phase of its code, of its carrier and of its bits, so the Doppler shift
needs no separate model:

```python
{{#include ../capstone/gpsfix/radio.py:flight}}
```

## Staying locked

The search gives the code's start to within half a chip, 150 m, and the Doppler shift to
within 250 Hz. Two feedback loops take it from there [2]. A **Costas loop** turns a local
carrier to follow the received one, whatever sign the data puts on it. A **delay-locked
loop** compares copies of the code a little early and a little late, and moves towards the
stronger:

```python
{{#include ../capstone/gpsfix/tracking.py:loop}}
```

## Reading the time

The bits last twenty codes each. A subframe opens with a fixed preamble, and its second word
holds the time of week; six parity bits guard each word [1]:

```python
{{#include ../capstone/gpsfix/message.py:parity}}
```

From then on the receiver only counts: so many whole codes since the subframe began, and so
much of the next. That is the satellite's clock at the instant a sample arrived, to a few
billionths of a second:

```python
{{#include ../capstone/gpsfix/receiver.py:time}}
```

## Solving for the place

The speed of light times the difference between the receiver's clock and the satellite's is
almost a distance. It is wrong by the same amount for every satellite, because the receiver's
clock is wrong, so it is called a **pseudorange**. With the position that makes four unknowns,
and four satellites or more settle them:

```python
{{#include ../capstone/gpsfix/solve.py:solve}}
```

## What it does

RMS error of the average of a recording's fixes, over 12 recordings at different hours:

| C/N0 | Recordings fixed | Across | Height |
|---|---|---|---|
| 37 dB-Hz | 0.92 | 2.6 m | 2.4 m |
| 39 dB-Hz | 1.00 | 1.7 m | 2.3 m |
| 41 dB-Hz | 1.00 | 1.2 m | 1.7 m |
| 45 dB-Hz | 1.00 | 0.8 m | 1.0 m |
| 50 dB-Hz | 1.00 | 0.4 m | 0.6 m |

| Satellites used, the highest first | Recordings fixed | Across | Height |
|---|---|---|---|
| 4 | 0.92 | 2.5 m | 6.5 m |
| 5 | 1.00 | 0.8 m | 1.3 m |
| 8 | 1.00 | 0.8 m | 1.0 m |

The **dilution of precision** says how many times an error in the distances grows in the
position. It depends only on where in the sky the satellites are, and four high ones close
together do badly.

The ionosphere slows the signal, most for low satellites. A receiver with one frequency has to
model it, and this one does not:

| Extra path overhead | Across | Height |
|---|---|---|
| 0 m | 0.8 m | 1.0 m |
| 5 m | 3.3 m | 20.0 m |
| 15 m | 12.5 m | 58.8 m |

These are better than a real receiver does, which also has errors in the orbits and clocks it
is told, and reflections off the ground and buildings.

## In real systems

Most of the error in a real fix comes from the air, the satellites' clocks and reflections off
buildings. A second frequency or corrections from a reference station remove much of it, tracking
the carrier's phase reaches centimetres, and a Kalman filter with motion sensors bridges gaps.

## Testing

The tests in `capstone/gpsfix/` check that each word survives and that any wrong bit is
noticed, that the time is found whichever way up the bits are, that exact distances give the
exact place and clock, that a whole recording is placed within metres, and that three
satellites give no fix.

## Assumptions and choices

- The receiver already has the orbits, as a phone gets them from the network. Collecting them
  from the satellites takes 30 seconds of signal.
- Only the first two words of a subframe are as the standard has them. The rest of the
  message is random bits.
- The constellation is made up: 24 circular orbits in six planes. The satellites' clocks are
  perfect.
- The recording is switched on half a second before a subframe begins.

## Not implemented

- Reading the orbits from the message.
- Corrections for the atmosphere and the satellites' clocks.
- Smoothing over time with a Kalman filter.
- Samples from a real receiver.

## References

1. Global Positioning Systems Directorate, *IS-GPS-200: NAVSTAR GPS Space Segment/Navigation User Interfaces*.
2. K. Borre, D. M. Akos, N. Bertelsen, P. Rinder and S. H. Jensen, *A Software-Defined GPS and Galileo Receiver: A Single-Frequency Approach*, Birkhäuser, 2007. [doi:10.1007/978-0-8176-4540-3](https://doi.org/10.1007/978-0-8176-4540-3)
