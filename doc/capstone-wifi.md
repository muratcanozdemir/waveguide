# Capstone: reading Wi-Fi

The Wi-Fi of 1999 to 2003, **802.11a and g**, is an [OFDM modem](capstone-ofdm.md) with every
number written down by a standard. Follow the numbers and the receiver reads frames that real
equipment sent. Access points still use these rates for the frames every device must understand.

## Try it

Made-up access points announce themselves through echoes, noise and a frequency error. Python is
downloaded when you first touch the demo, so the first run takes a while.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="wifi">
<form>
<label>Networks <input type="range" name="count" min="1" max="8" value="4"> <output></output></label>
<label>Rate <select name="mbps"><option value="6">6</option><option value="9">9</option><option value="12">12</option><option value="18">18</option><option value="24" selected>24</option><option value="36">36</option><option value="48">48</option><option value="54">54</option></select> Mbit/s</label>
<label>Signal to noise <input type="range" name="snr_db" min="0" max="35" value="22"> <output></output> dB</label>
<label>Echoes <input type="range" name="echo" min="0" max="1" step="0.1" value="0.4"> <output></output></label>
<label>Frequency error <input type="range" name="offset_khz" min="-300" max="300" value="60"> <output></output> kHz</label>
<label>Room number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
<span class="demo-presets">Try:
<button type="button" data-preset='{"mbps": 54, "snr_db": 20}'>Too fast for the signal</button>
<button type="button" data-preset='{"mbps": 6, "snr_db": 8}'>Slow and far away</button>
<button type="button" data-preset='{"echo": 1}'>Strong echoes</button>
</span>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
 samples ─▶ detect ─▶ frequency, timing ─▶ channel ─▶ SIGNAL ─▶ demap ─▶ Viterbi ─▶ descramble ─▶ check
```

| Package | Role | Background |
|---|---|---|
| `wifi` | the transmitter, the receiver and as much of the MAC as names a frame | [Digital modulation](11-digital-modulation.md), [Error control](14-error-control-coding.md) |

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m wifi
```

## Finding a frame

Every frame opens with a short symbol of 16 samples, sent ten times. Echoes change what it looks
like but not that it repeats, so the receiver looks for samples that agree with those 16 earlier.
The angle between them is how far the carrier's error turned it in that time [1]:

```python
{{#include ../capstone/wifi/receiver.py:detect}}
```

Two copies of a known long symbol follow. They fix the timing to the sample, sharpen the
frequency, and show what the channel did to each of the 52 subcarriers:

```python
{{#include ../capstone/wifi/receiver.py:align}}
```

## Reading it

The first symbol after the training, SIGNAL, is always sent at the slowest rate. It says how fast
and how long the rest is. Four subcarriers of every symbol are pilots, and remove what turning and
clock drift the channel estimate has not. Then the steps of the sender are undone in turn:

```python
{{#include ../capstone/wifi/receiver.py:read}}
```

The bits are interleaved within each symbol, so that a faded stretch of the band does not destroy
neighbours in the code:

```python
{{#include ../capstone/wifi/phy.py:interleave}}
```

One convolutional code serves every rate. Faster rates leave some of its bits out, and the decoder
treats those as unknown:

```python
{{#include ../capstone/wifi/phy.py:code}}
```

The data was scrambled to keep long runs out of the signal. The sender picks where the scrambler
starts, and the receiver finds it from seven bits that were zero:

```python
{{#include ../capstone/wifi/phy.py:scrambler}}
```

The frame ends with a 32-bit check of everything before it [3]. It holds or it does not: no judgement
is needed to say whether the receiver worked.

## On real captures

The test captures of OpenOFDM [2] hold frames from a real access point and adapter. None of this
code made them.

| Capture | Frames found | Pass their check |
|---|---|---|
| Over a cable, 6 to 48 Mbit/s, seven files | 130 | 130 |
| Over the air, four files of 802.11n traffic | 89 | 60 |

The author also saved what a second adapter heard over the air. Of the 60 frames passed, 59 are in
those captures byte for byte. The frames that fail are 802.11n's own, which open like an 802.11a
frame and then change to a format this receiver does not read. Two frames off the cable are an
access point's answers to a probe, and name its network.

The carrier's error in these captures is about 35 kHz, and the simulations allow 200 kHz.
[Real recordings](capstone-recordings.md) says how to fetch them.

## What it does

Fraction of frames of 200 bytes read, against the signal to noise, with echoes:

| Mbit/s | 4 dB | 8 dB | 12 dB | 16 dB | 20 dB | 24 dB | 28 dB |
|---|---|---|---|---|---|---|---|
| 6 | 0.13 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| 12 | 0.01 | 0.89 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| 24 | 0.00 | 0.01 | 0.81 | 1.00 | 1.00 | 1.00 | 1.00 |
| 36 | 0.00 | 0.00 | 0.03 | 0.87 | 1.00 | 1.00 | 1.00 |
| 54 | 0.00 | 0.00 | 0.00 | 0.00 | 0.61 | 0.99 | 1.00 |

Each step up in rate needs a few decibels more, which is why a distant device falls back to a slow one.

## In real systems

A chip does this in microseconds, since it must answer a frame 16 µs after it ends. It also sets
its gain during the short symbols, combines antennas, and from 802.11n on uses more subcarriers,
several streams and stronger codes.

## Testing

The tests in `capstone/wifi/` send a frame at every rate through echoes and a frequency error and
get it back, and check that noise, silence and a frame cut short give nothing. The tests in
`capstone/recordings/` run the receiver on the captures above.

## Assumptions and choices

- Samples at 20 MHz, centred on the channel.
- The receiver reads a whole recording at once, not a stream.
- A frame whose SIGNAL field cannot be read is not reported.

## Not implemented

- 802.11n and later, and the older 802.11b rates.
- Encryption: the contents of protected frames stay as they are.
- Listening with a radio of your own.

## References

1. T. M. Schmidl and D. C. Cox, "Robust frequency and timing synchronization for OFDM", *IEEE Transactions on Communications*, vol. 45, no. 12, 1997.
2. J. Shi, *OpenOFDM*. [github.com/open-sdr/openofdm](https://github.com/open-sdr/openofdm)
3. IEEE, *Standard 802.11*, clause "Orthogonal frequency division multiplexing (OFDM) PHY specification".
