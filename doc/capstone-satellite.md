# Capstone: a satellite pass

A satellite in low orbit crosses the sky in a few minutes. While it does, its distance changes
threefold, its motion shifts the carrier by hundreds of kilohertz and sweeps that shift through
zero, and a shower may cross the path. This capstone follows one pass of a downlink at
11.7 GHz from a satellite 550 km up: the geometry, the link budget, the carrier and the data.

## Try it

Turn carrier tracking off, or bring on a shower and let the satellite learn of it late.
Python is downloaded when you first touch the demo, so the first run takes a while.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="satellite">
<form>
<label>Orbit height <input type="range" name="altitude_km" min="300" max="2000" step="50" value="550"> <output></output> km</label>
<label>Highest elevation <input type="range" name="highest_deg" min="15" max="90" step="5" value="80"> <output></output>°</label>
<label>Shower, extra loss at its worst <input type="range" name="rain_db" min="0" max="15" value="0"> <output></output> dB</label>
<label>Coding <select name="mode"><option value="adaptive" selected>follows the link</option><option value="constant">fixed for the worst</option></select></label>
<label>Margin <input type="range" name="margin_db" min="0" max="4" step="0.5" value="1"> <output></output> dB</label>
<label>Age of the SNR report <input type="range" name="delay" min="0" max="30" value="1"> <output></output> s</label>
<label>Carrier tracking <select name="tracking"><option value="second order" selected>second order</option><option value="first order">first order</option><option value="none">none</option></select></label>
<label>Noise number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
<span class="demo-presets">Try:
<button type="button" data-preset='{"mode": "constant"}'>Fixed coding</button>
<button type="button" data-preset='{"tracking": "none"}'>No tracking</button>
<button type="button" data-preset='{"rain_db": 10, "delay": 20}'>A shower, reported late</button>
</span>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
 orbit ─▶ distance, elevation, Doppler ─▶ link budget ─▶ Es/N0 over the pass
                                                              │ report, a little late
 bits ─▶ code and modulation chosen ─▶ frame with pilots ─▶ channel ─▶ track ─▶ decode
```

| Part | Role | Background |
|---|---|---|
| `satellite.orbit` | the pass's geometry and Doppler shift | [Propagation](09-wireless-propagation.md) |
| `satellite.budget` | gains, losses and rain | [Propagation](09-wireless-propagation.md) |
| `satellite.modcod` | the constellations and LDPC codes to choose from | [Codes of 5G and Wi-Fi](capstone-codes.md) |
| `satellite.receiver` | carrier acquisition, tracking and frames | [Digital modulation](11-digital-modulation.md) |
| `satellite.session` | the pass, with adaptive coding and modulation | [Adaptive link](capstone-adaptive.md) |

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m satellite
```

The tables below are its output.

## The pass

Distance and elevation come from the triangle of station, satellite and the Earth's centre,
and the Doppler shift from how fast the distance closes [1]:

```python
{{#include ../capstone/satellite/orbit.py:geometry}}
```

## The budget

In decibels the link is a sum: what is sent, what spreading over the distance takes, what the
air and rain take, and what the dish and its noise make of the rest [2]:

```python
{{#include ../capstone/satellite/budget.py:budget}}
```

| Time from closest, s | -238 | -159 | -79 | 0 | 79 | 159 | 238 |
|---|---|---|---|---|---|---|---|
| Elevation, degrees | 10 | 20 | 41 | 80 | 41 | 20 | 10 |
| Distance, km | 1815 | 1281 | 803 | 558 | 803 | 1281 | 1815 |
| Doppler shift, kHz | 268 | 255 | 204 | 0 | -204 | -255 | -268 |
| Es/N0, dB | 4.7 | 8.3 | 12.6 | 15.9 | 12.6 | 8.3 | 4.7 |

## The carrier

To the Doppler shift is added the error of the dish's cheap down-converter, here 150 kHz. A
known preamble, with what was sent divided out, leaves a single tone:

```python
{{#include ../capstone/satellite/receiver.py:acquire}}
```

After that the receiver follows it. The shift changes by up to 3.7 kHz a second, and a filter
that only remembers the frequency always trails behind, while one that also remembers the rate
keeps up [3]:

```python
{{#include ../capstone/satellite/receiver.py:track}}
```

Looking twice a second, the first is off by 2.7 kHz (root mean square) and the second by
100 Hz.

## Adaptive coding and modulation

The same link varies by 11 dB over the pass. A scheme fixed for the bottom of it wastes the
top. So the satellite chooses, as in DVB-S2 [4], from what the receiver last reported:

```python
{{#include ../capstone/satellite/session.py:adapt}}
```

The choice is from twelve schemes: an LDPC code of the [codes capstone](capstone-codes.md)'s
kind, 1536 bits long at one of four rates, on a constellation of 1, 2, 4 or 6 bits a symbol.
Each is listed with the SNR it needs, measured here in noise alone:

```python
{{#include ../capstone/satellite/modcod.py:table}}
```

The frames are real: coded, modulated, put through noise and the leftover carrier, and
decoded, with pilots at each end of a codeword to settle phase and gain:

```python
{{#include ../capstone/satellite/receiver.py:frame}}
```

## What it does

30 million symbols a second, 476 s above 10 degrees. Shannon's limit for the pass is 6.50 GB.

| Coding | Delivered | Frames lost |
|---|---|---|
| fixed for the worst | 2.28 GB | 0 |
| adaptive, no margin | 4.39 GB | 0.5 % |
| adaptive, 1 dB | 4.07 GB | 0 |
| adaptive, 2 dB | 3.70 GB | 0 |
| adaptive, 1 dB, no carrier tracking | 0.40 GB | 92.6 % |

A first order tracker delivers as much as a second order one here: a few kilohertz are nothing
to frames of 10 to 50 µs with pilots at both ends. It would matter to a narrower link.

A shower that is worst a minute after the highest point, with a 1 dB margin:

| Extra loss | Fixed | Report 0.02 s old | 5 s | 20 s |
|---|---|---|---|---|
| 3 dB | 2.28 GB, 0 lost | 3.77 GB, 0 | 3.77 GB, 0 | 3.61 GB, 3.2 % |
| 6 dB | 2.28 GB, 0 lost | 3.59 GB, 0 | 3.59 GB, 0 | 3.21 GB, 8.7 % |
| 10 dB | 2.07 GB, 9.4 % lost | 3.34 GB, 0 | 3.31 GB, 0.9 % | 2.93 GB, 10.9 % |

With the short convolutional codes that the [adaptive link](capstone-adaptive.md) also offers, the same pass
carried 2.56 GB at a 1 dB margin, against 4.07 GB here. What still separates that from
Shannon's limit is the codes' own shortfall at this length, the margin, the steps between one
scheme and the next, square constellations and the pilots.

## In real systems

Real stations predict the Doppler shift and the signal's strength from the satellite's
published orbit, and only track what is left. DVB-S2's LDPC codes, tens of times longer than
these, come closer to Shannon's limit, and a second station some kilometres away can sidestep a shower.

## Testing

The tests in `capstone/satellite/` check the geometry against the orbit's period and the mask,
the Doppler shift against the change of distance, the budget, that the carrier is found and
that only the second order tracker keeps up, that every code's words pass their checks and every
scheme's frames are read, that the pass delivers more than half of Shannon's limit, and that old
reports lose frames in a shower.

## Assumptions and choices

- A circular orbit and an Earth that does not turn, so no real satellite's pass is reproduced.
- The satellite's power, the dish and the air are round numbers for a link of this kind.
- The dish points at the satellite, and the symbol clock is known.
- A few frames every 5 s stand for all the frames in them.
- The rain only weakens the signal; it adds no noise of its own.
- The report is exact, only old.

## Not implemented

- DVB-S2's LDPC codes, APSK constellations and frame format.
- Timing recovery under Doppler, the dish's tracking, and handover to the next satellite.
- Predicting the carrier and the SNR from the orbit, which a real station knows.

## References

1. G. Maral, M. Bousquet and Z. Sun, *Satellite Communications Systems*, 6th ed., Wiley, 2020.
2. L. J. Ippolito, *Satellite Communications Systems Engineering*, 2nd ed., Wiley, 2017.
3. Y. Bar-Shalom, X. R. Li and T. Kirubarajan, *Estimation with Applications to Tracking and Navigation*, Wiley, 2001.
4. ETSI EN 302 307-1, *Digital Video Broadcasting (DVB); Second generation framing structure, channel coding and modulation systems (DVB-S2)*.
