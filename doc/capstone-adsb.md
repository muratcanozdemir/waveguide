# Capstone: an aircraft tracker

Airliners broadcast who and where they are about once or twice a second, unasked and
unencrypted, on 1090 MHz. This is **ADS-B**, and decoding it is a favourite first use of a
software-defined radio. It joins the on-off modulation of Stage 7 to the detection of Stage 11
and the error checking that goes with it. The aircraft here are made up, so no radio is needed.

## Try it

Crowd the sky or weaken the signal, and watch messages collide and aircraft lose their
positions. Python is downloaded when you first touch the demo, so the first run takes a while.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="adsb">
<form>
<label>Aircraft <input type="range" name="count" min="1" max="20" value="8"> <output></output></label>
<label>Signal to noise <input type="range" name="snr_db" min="0" max="30" value="15"> <output></output> dB</label>
<label>Time listened <select name="milliseconds"><option value="100" selected>100 ms (quiet)</option><option value="20">20 ms (busy)</option><option value="8">8 ms (crowded)</option></select></label>
<label><input type="checkbox" name="correct" checked> Repair single bits</label>
<label>Sky number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
<span class="demo-presets">Try:
<button type="button" data-preset='{"snr_db": 9}'>Weak</button>
<button type="button" data-preset='{"snr_db": 9, "correct": false}'>Weak, no repair</button>
<button type="button" data-preset='{"count": 20, "milliseconds": 8}'>Crowded</button>
</span>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
 samples ─▶ magnitude ─▶ find preambles ─▶ slice bits ─▶ check, repair ─▶ read ─▶ track ─▶ map
```

| Package | Role | Background |
|---|---|---|
| `adsb` | the messages, the pulses, the receiver and the tracker | [Analog modulation](07-modulation.md), [Digital modulation](11-digital-modulation.md) |
| `channel` | adds the noise | [Probability and random processes](08-probability-and-random-processes.md) |

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m adsb
```

The tables below are its output.

## Pulses

A message is a preamble of four pulses and 112 bits, one a microsecond. A 1 is a pulse in the
first half of its microsecond and a 0 a pulse in the second, so every bit has exactly one pulse
and there is no threshold to set [1], [2]:

```python
{{#include ../capstone/adsb/radio.py:pulses}}
```

## Finding and reading messages

The receiver looks only at the magnitude, so each transponder's frequency and phase do not
matter. Where four pulses stand above the gaps of a preamble, it compares the two halves of
each following microsecond:

```python
{{#include ../capstone/adsb/radio.py:receive}}
```

## Checking and repairing

The last 24 bits make the whole message divisible by a fixed polynomial. Noise almost never
keeps it so. When one bit is wrong, the remainder says which, so it can be put back:

```python
{{#include ../capstone/adsb/message.py:check}}
```

## Where the aircraft is

A position is sent in only 17 bits each way, as the place within a zone [1]. Two kinds of
report, even and odd, cut the globe into 60 and 59 latitude zones. The small difference between
where the two put the aircraft says which zone it is in. This is **compact position
reporting**:

```python
{{#include ../capstone/adsb/message.py:cpr}}
```

The tracker keeps what each aircraft has said, under its 24-bit address:

```python
{{#include ../capstone/adsb/tracker.py:track}}
```

## What it does

Fraction of messages decoded, with ten aircraft and few overlaps, against the power of a pulse
over the noise:

| SNR | As heard | One bit repaired |
|---|---|---|
| 6 dB | 0.02 | 0.08 |
| 8 dB | 0.32 | 0.53 |
| 10 dB | 0.72 | 0.88 |
| 12 dB | 0.92 | 0.95 |
| 15 dB | 0.95 | 0.95 |

The few lost at 15 dB overlapped. Aircraft do not take turns, so a busier sky loses more. Forty
messages at 20 dB, in less and less time:

| Time | Decoded | Wrong messages accepted |
|---|---|---|
| 100 ms | 0.91 | 0 |
| 20 ms | 0.69 | 0 |
| 10 ms | 0.47 | 0 |
| 6 ms | 0.26 | 0 |

A real aircraft repeats itself, so one lost message only delays what it said.

## In real systems

Range is set by line of sight: an antenna high up, a filter at 1090 MHz and an amplifier close to
the antenna do most. Better decoders repair damaged bits, pull apart some overlapping messages, and
networks of receivers cover each other's gaps.

## Testing

The tests in `capstone/adsb/` decode published messages heard off the air [2] and get their
known callsign, position, altitude and velocity. They also check that positions all over the
globe survive the compact form, that every message is heard when none overlap, that repair
recovers more in noise, and that noise alone gives nothing.

## Assumptions and choices

- Four samples a microsecond. Messages may start between samples.
- Only downlink format 17 is read: identification, airborne position with altitude in steps of
  25 ft, and ground velocity.
- A position always takes an even and an odd report.
- The aircraft do not move during the fraction of a second listened.

## Not implemented

- Surface positions, airspeed and the other message types.
- Pulling two overlapped messages apart.
- Samples straight from a radio. A [recording](capstone-recordings.md) of a real aircraft is decoded.

## References

1. ICAO, *Annex 10 to the Convention on International Civil Aviation, Volume IV: Surveillance and Collision Avoidance Systems*.
2. J. Sun, *The 1090 Megahertz Riddle: A Guide to Decoding Mode S and ADS-B Signals*, 2nd ed., TU Delft OPEN Publishing, 2021. [doi:10.34641/mg.11](https://doi.org/10.34641/mg.11)
