# Capstone: a ship tracker

Ships say who and where they are on two VHF channels, 161.975 and 162.025 MHz, so that they can
avoid one another. This is **AIS**. It is the [aircraft tracker](capstone-adsb.md)'s sister at
sea, with a harder signal to read: smooth frequency modulation where the aircraft send pulses.

## Try it

Made-up ships off a harbour each report a position and a name. Python is downloaded when you
first touch the demo, so the first run takes a while.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="ais">
<form>
<label>Ships <input type="range" name="count" min="1" max="8" value="5"> <output></output></label>
<label>Signal to noise <input type="range" name="snr_db" min="0" max="30" value="14"> <output></output> dB</label>
<label>Harbour number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
<span class="demo-presets">Try:
<button type="button" data-preset='{"snr_db": 7}'>Over the horizon</button>
<button type="button" data-preset='{"snr_db": 3}'>Lost</button>
</span>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
 samples ─▶ channel filter ─▶ find bursts ─▶ match bits ─▶ NRZI, flags, unstuff ─▶ check ─▶ read
```

| Package | Role | Background |
|---|---|---|
| `ais` | the messages, the modulation and the receiver | [Digital modulation](11-digital-modulation.md), [Detection and retransmission](15-error-detection-and-retransmission.md) |

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m ais
```

## The signal

Bits are sent at 9600 a second as **GMSK**: the carrier moves 2400 Hz up or down, and a Gaussian
filter rounds off each move so the signal stays in its 25 kHz channel. A 0 changes the direction
and a 1 keeps it. Time is divided into slots of 26.7 ms, which ships reserve among themselves [1],
a cousin of the schemes of [random access](16-random-access.md).

Each message is wrapped as in HDLC: a training pattern, a flag, the data with its 16-bit check,
and a flag again. A 0 is slipped in after any five 1s, so the data cannot imitate a flag:

```python
{{#include ../capstone/ais/message.py:frame}}
```

## Finding and reading

The ships are silent most of the time, so anything well above the quiet level is a burst:

```python
{{#include ../capstone/ais/radio.py:bursts}}
```

The simplest receiver looks at which way the frequency went, one sample at a time, and weak
signals soon fool it. Better is to know what five bits in a row can look like, try each, and keep
the middle bit of the best [2]:

```python
{{#include ../capstone/ais/radio.py:templates}}
```

```python
{{#include ../capstone/ais/radio.py:demodulate}}
```

```python
{{#include ../capstone/ais/radio.py:receive}}
```

## Reading a message

The first six bits give the type, the next fields the ship's nine-digit number, and the rest
depends on the type. Positions are in ten-thousandths of a minute, and names use a six-bit
alphabet:

```python
{{#include ../capstone/ais/message.py:parse}}
```

## What it does

Fraction of simulated position reports read, against the signal to noise inside the channel, with
each ship's carrier up to 800 Hz off:

| 4 dB | 6 dB | 8 dB | 10 dB | 12 dB | 14 dB |
|---|---|---|---|---|---|
| 0.01 | 0.30 | 0.83 | 0.95 | 0.97 | 0.99 |

## On a real recording

Two recordings by Gary Schafer (CC BY 4.0) [3], one of each channel, made near Annapolis in
Maryland, under two minutes each:

| Channel | Messages read | Stations | Named |
|---|---|---|---|
| 161.975 MHz | 162 | 30 | 17 |
| 162.025 MHz | 179 | 26 | 10 |

Among the names are *Ever Mast*, *Carried Away* and *Eric McAllister*. Nobody published what
was on the air, so the receiver is judged by itself: every message passes its check, and the
positions cluster around the place of the recording.

The simple and the matching demodulator each read messages that the other misses, so the receiver
uses both. Messages that collide or run into one another are the hard case; bursts that last too
long for one message are read again in short pieces.
[Real recordings](capstone-recordings.md) says how to fetch these.

## In real systems

A masthead antenna and a narrow filter set the range. Good receivers listen to both channels at
once, track each ship's frequency, and use the slot timetable to know when to listen.

## Testing

The tests in `capstone/ais/` read a widely published message, check the check against its
standard value, send frames with the carrier off and weak, and confirm that noise gives nothing.
The tests in `capstone/recordings/` run the receiver on the recordings above.

## Assumptions and choices

- One channel at a time, already centred.
- Message types 1–5, 18, 19, 21 and 24 give names or positions; others only their sender.
- A message that spans several slots is read if its burst is found whole.

## Not implemented

- Sending: the transmitter here only feeds the tests and the demo.
- Separating two messages that arrive on top of each other.
- The channel access scheme itself.

## References

1. International Telecommunication Union, *Recommendation ITU-R M.1371*, "Technical characteristics for an automatic identification system".
2. D. Divsalar and M. K. Simon, "Multiple-symbol differential detection of MPSK", *IEEE Transactions on Communications*, vol. 38, no. 3, 1990.
3. IQEngine, "AIS-Collection-Fort-Smallwood". [iqengine.org](https://iqengine.org/)
