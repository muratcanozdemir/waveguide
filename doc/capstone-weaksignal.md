# Capstone: a weak-signal link

Radio amateurs exchange callsigns across oceans with a few watts, in signals too weak to hear.
The mode that does most of it, **FT8**, sends a very short message very slowly: 77 bits in
13 seconds, in a channel 50 Hz wide [1]. This link is built the same way. It brings together
the error correction of the [codes](capstone-codes.md), the search of
[GPS acquisition](capstone-gps.md) and the filtering of the earlier stages. It does not talk
to real FT8 stations: the code's matrix and the packing of the text are its own. For that, see
[reading real FT8](capstone-ft8.md).

## Try it

Type a message and bury it in noise, or put a louder station right on top of it. Listen to
what the receiver is given. Python is downloaded when you first touch the demo, so the first
run takes a while.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="weaksignal">
<form>
<label>Message <input type="text" name="message" maxlength="13" value="HELLO WORLD" style="width: 12em"></label>
<label>Signal to noise, in 2500 Hz <input type="range" name="snr_db" min="-24" max="0" value="-16"> <output></output> dB</label>
<label>Other stations <input type="range" name="others" min="0" max="3" value="3"> <output></output></label>
<label><input type="checkbox" name="covered"> A louder station on top of yours</label>
<label>Passes <select name="passes"><option value="3" selected>3, taking out what is read</option><option value="1">1</option></select></label>
<label>Noise number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
<span class="demo-presets">Try:
<button type="button" data-preset='{"snr_db": -19}'>At the edge</button>
<button type="button" data-preset='{"snr_db": -23}'>Too weak</button>
<button type="button" data-preset='{"covered": true, "passes": 1, "others": 0}'>Covered, one pass</button>
<button type="button" data-preset='{"covered": true, "others": 0}'>Covered, three passes</button>
</span>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
 text ─▶ 77 bits ─▶ check ─▶ (174,91) code ─▶ 79 tones ─▶ audio

 audio ─▶ search ─▶ refine ─▶ tone strengths ─▶ likelihoods ─▶ decode ─▶ check ─▶ text
   ▲                                                                       │
   └──────────────────────── subtract what was read ◀──────────────────────┘
```

| Package | Role | Background |
|---|---|---|
| `weaksignal` | the message, the code, the tones and the receiver | [Fourier transform](03-fourier-transform.md), [Analog modulation](07-modulation.md), [Information theory](13-information-theory.md) |

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m weaksignal
```

The tables below are its output.

## The message

Thirteen characters from an alphabet of 42 fit in 71 bits, and are carried in a message of 77.
A 14-bit check is added, then a code that nearly doubles the length, and the result is sent
three bits to a tone, eight tones 6.25 Hz apart. Three **Costas arrays**, seven tones in an order that matches itself at no
other shift [2], mark the start, middle and end:

```python
{{#include ../capstone/weaksignal/message.py:tones}}
```

The tones glide into one another, so the signal stays narrow:

```python
{{#include ../capstone/weaksignal/radio.py:modulate}}
```

## Finding the stations

The receiver does not know who is there, at what frequency or when they began. It takes a
spectrum every quarter of a symbol and tries every start and frequency against the three
arrays:

```python
{{#include ../capstone/weaksignal/receiver.py:search}}
```

## Reading one

At each place found it measures the eight tones of every symbol. Their phases are unknown, so
only their sizes count, and from them comes a likelihood for every bit:

```python
{{#include ../capstone/weaksignal/receiver.py:soft}}
```

Belief propagation does the rest, here in its sum-product form [3], which for a code this short
is worth its extra arithmetic:

```python
{{#include ../capstone/weaksignal/code.py:decode}}
```

A wrong word can satisfy the code. The 14-bit check catches it, so noise is not read as
messages.

## Taking it out

Once a message is read, the receiver knows every sample that was sent but the amplitude and
phase, which it measures. It subtracts the station and searches again, and finds what was
underneath:

```python
{{#include ../capstone/weaksignal/receiver.py:subtract}}
```

## What it does

Fraction of slots in which a lone station is read, over 100 slots each:

| SNR | Read | Wrong texts |
|---|---|---|
| -16 dB | 1.00 | 0 |
| -18 dB | 1.00 | 0 |
| -19 dB | 0.74 | 0 |
| -20 dB | 0.14 | 0 |
| -21 dB | 0.00 | 0 |

The signal to noise ratio is against the noise in 2500 Hz, as weak-signal operators count it.
In the 6.25 Hz of one tone the noise is 26 dB less. Real FT8 decoders reach a couple of decibels
further down [1].

A station at -14 dB with a stronger one three tones away:

| Stronger by | One pass | Subtracting |
|---|---|---|
| 6 dB | 0.69 | 1.00 |
| 12 dB | 0.00 | 1.00 |
| 18 dB | 0.00 | 1.00 |

## In real systems

Real weak-signal modes gain from clocks set over the network, decoders that try harder on near
misses, and knowing what a message is likely to say. A quiet site often buys more than any of these,
since local electrical noise is what most stations hear.

## Testing

The tests in `capstone/weaksignal/` check that text survives its packing, that the check
notices any single error, that the code corrects noise and that no two bits share two checks,
that the signal is narrow, that several stations are read with their frequency, time and
strength, that noise alone says nothing, and that subtraction uncovers a station.

## Assumptions and choices

- The sender's clock is within a second or two of the receiver's, as with a slot of 15 s.
- The frequency of a station holds steady over its transmission.
- The check's polynomial and the Costas array are FT8's [1]. The code has FT8's size, with a
  matrix built here. The text is packed simply, with no special forms for callsigns.

## Not implemented

- Talking to real FT8 stations: that is [reading real FT8](capstone-ft8.md).
- Ordered-statistics decoding, which real decoders use for the last decibel or so.
- Fading and drifting frequencies.
- Sound from a real radio.

## References

1. S. Franke, B. Somerville and J. Taylor, "The FT4 and FT8 communication protocols", *QEX*, July/August 2020, pp. 7–17.
2. J. P. Costas, "A study of a class of detection waveforms having nearly ideal range-Doppler ambiguity properties", *Proceedings of the IEEE*, vol. 72, no. 8, pp. 996–1009, 1984. [doi:10.1109/PROC.1984.12967](https://doi.org/10.1109/PROC.1984.12967)
3. F. R. Kschischang, B. J. Frey and H.-A. Loeliger, "Factor graphs and the sum-product algorithm", *IEEE Transactions on Information Theory*, vol. 47, no. 2, pp. 498–519, 2001. [doi:10.1109/18.910572](https://doi.org/10.1109/18.910572)
