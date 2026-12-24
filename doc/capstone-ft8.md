# Capstone: reading real FT8

The [weak-signal link](capstone-weaksignal.md) is built like FT8 but speaks a language of its
own. This one speaks FT8: it reads recordings of the amateur bands, where stations across a
continent exchange callsigns in fifteen-second turns, and what it sends a standard receiver
is meant to read.

## Try it

Put your own message into a slot with other stations, then weaken it until it is lost. Python
is downloaded when you first touch the demo, and each run takes a while: a browser searches
the whole slot for every station.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="ft8">
<form>
<label>Your message <input type="text" name="text" maxlength="22" value="CQ Q1ABC JO21"></label>
<label>Your strength, SNR in 2500 Hz <input type="range" name="snr_db" min="-24" max="0" value="-15"> <output></output> dB</label>
<label>Stations on the band <input type="range" name="stations" min="1" max="12" value="6"> <output></output></label>
<label>Passes <select name="passes"><option value="1">1</option><option value="2" selected>2</option><option value="3">3</option></select></label>
<label>Places that do not check <select name="look"><option value="one">are left</option><option value="second" selected>get a second look</option><option value="ordered">and ordered statistics</option></select></label>
<label>Noise number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
<span class="demo-presets">Try:
<button type="button" data-preset='{"snr_db": -19}'>On the edge</button>
<button type="button" data-preset='{"stations": 12, "passes": 1}'>Crowded, one pass</button>
<button type="button" data-preset='{"text": "HELLO WORLD"}'>Free text</button>
</span>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
 audio ─▶ spectrogram ─▶ find markers ─▶ tone strengths ─▶ LDPC ─▶ CRC ─▶ text
   ▲                                        did not check? │                  │
   │                     refine, and judge symbols together ┘                 │
   └─────────────────── subtract what was read, and look again ───────────────┘
```

| Part | Role | Background |
|---|---|---|
| `ft8.message` | callsigns, grid squares and reports in 77 bits | [Source coding](12-source-coding.md) |
| `ft8.code` | the check and the (174, 91) code | [Error control coding](14-error-control-coding.md) |
| `ft8.radio` | tones and their smoothing | [Digital modulation](11-digital-modulation.md) |
| `ft8.decoder` | search, soft bits, subtraction | [Fourier transform](03-fourier-transform.md) |
| `ft8.deep` | the second look, and ordered statistics | [Error control coding](14-error-control-coding.md) |

## Run it

From the repository root, with a 12 kHz, 16-bit, mono recording of a slot, or to make one:

```sh
PYTHONPATH=implementations:capstone uv run python -m ft8 recording.wav
PYTHONPATH=implementations:capstone uv run python -m ft8 out.wav --send "CQ Q1ABC JO21"
PYTHONPATH=implementations:capstone uv run python -m ft8
```

The last measures the decoder. To try the recordings used here,
`uv run python -m recordings` fetches and reads them.

## The signal

A transmission is 79 tones of 0.16 s, eight choices 6.25 Hz apart [1]. Three groups of seven
are fixed markers, and the other 58 carry three bits each:

```python
{{#include ../capstone/ft8/radio.py:tones}}
```

The 174 bits are 77 of message, a 14-bit check and 83 of parity. The parity tables are part of
the protocol, taken here from ft8_lib [2]:

```python
{{#include ../capstone/ft8/code.py:crc}}
```

## Callsigns in 28 bits

A callsign has a shape: a prefix, a digit and up to three letters. Counting through the shapes
needs far fewer bits than spelling them, so two calls and a place fit in 77 bits [1]:

```python
{{#include ../capstone/ft8/message.py:call}}
```

```python
{{#include ../capstone/ft8/message.py:standard}}
```

A call that does not have the shape is sent in full once, and after that as a hash of it, which
a receiver can only name if it heard the call before.

## Finding and reading

Nothing says where a station is in the 3 kHz, or exactly when it began. The markers do: every
start and frequency is scored by how far the marker tones stand above the other seven.

```python
{{#include ../capstone/ft8/decoder.py:search}}
```

For each place found, the strength of each tone gives a likelihood for each bit, and belief
propagation [3] mends what it can, for all the places at once:

```python
{{#include ../capstone/ft8/decoder.py:likelihoods}}
```

```python
{{#include ../capstone/ft8/code.py:decode}}
```

A word is believed only if it satisfies the parity checks and its check sequence.

## A second look

The first reading is quick and coarse: frequencies half a tone apart, starts a quarter of a
symbol apart, one symbol at a time. Where the markers are clear but the word does not check,
the signal is brought down to 200 samples a second, and its frequency and start are measured
again from the markers, to half a hertz and 5 ms.

The tones join without a jump in phase, as long as the channel holds still. So the decoder can
also judge two or three symbols at once, adding their correlations before taking the size [1]:

```python
{{#include ../capstone/ft8/deep.py:together}}
```

Each of the three ways is tried, and the first word that checks is kept.

## Ordered statistics

Belief propagation gives up on some words that are still within reach. The other way is to
trust the 91 surest bits that fix a word, and try the words near them [4]:

```python
{{#include ../capstone/ft8/deep.py:ordered}}
```

This tries thousands of words for every place, and a 14-bit check lets one wrong word in
16,384 through. It is therefore off unless asked for, with `--ordered 2`.

## Peeling the band

A strong station buries a weak one on nearly the same frequency. But once the strong one is
read, its signal is known exactly, so it can be subtracted and the search run again:

```python
{{#include ../capstone/ft8/decoder.py:subtract}}
```

## What it does

Against WSJT-X, the program most stations use, on the 60 recordings and reference decodes that
ship with ft8_lib [2], which list 1289 messages:

| Decoder | Of those listed, read | Also read, not listed | Time for a busy slot |
|---|---|---|---|
| One look | 87.8 % | 96 | 7 s |
| Second look | 93.4 % | 126 | 13 s |
| And ordered statistics, 1 bit turned | 95.7 % | 181 | 20 s |
| And ordered statistics, 2 bits turned | 96.3 % | 181 | |

A message that WSJT-X did not list may be real or invented. A prototype of this decoder was
checked by asking whether each names a callsign that WSJT-X read somewhere in the set. Most
from the first and second looks did. Ordered statistics also produced a few that are plainly
invented, such as `D82J N/R L65DJJ/R R RQ67`: read those with care.

One station in noise, fraction of slots read in one pass:

| SNR in 2500 Hz | One look | Second look | And ordered statistics |
|---|---|---|---|
| −16 dB | 1.00 | 1.00 | 1.00 |
| −18 dB | 0.84 | 1.00 | 1.00 |
| −19 dB | 0.53 | 0.95 | 0.98 |
| −20 dB | 0.10 | 0.61 | 0.78 |
| −21 dB | 0.00 | 0.12 | 0.25 |
| −22 dB | 0.00 | 0.00 | 0.04 |

WSJT-X is usually quoted at about −21 dB [1], where this decoder now reads 1 slot in 4.

**One surprise.** The protocol has a code of its own for `RR73`, but stations on the air send it
as the grid square it also spells. Packing it the "right" way gave bits that no recording
contained.

## In real systems

What real decoders add: more passes, subtraction of better fitted signals, and using the calls
already heard, in this slot and earlier ones, to guess the rest and to reject inventions. On the radio side, a clock within a fraction of a second and a
receiver that strong neighbours cannot overload matter most.

## Testing

The tests in `capstone/ft8/` check the parity tables against the generator, that messages pack
and unpack, that several stations are read where they are, that subtraction uncovers a
hidden one, that judging symbols together makes fewer wrong bits, and that the second look
reads weaker stations. With the recordings fetched, the tests in `capstone/recordings/` read three of them,
and check that each ordinary message read packs back into the very bits its sender sent.

No signal made here has been fed to WSJT-X itself.

## Not implemented

- Receiving from a radio in step with the clock, and transmitting.
- FT4, contest and DXpedition message types, and packing calls with `/R`, `/P` or hashes.
- Using what has been heard before, as WSJT-X does.

## References

1. S. Franke, B. Somerville and J. Taylor, "The FT4 and FT8 communication protocols", *QEX*, July/August 2020, pp. 7–17.
2. K. Goba, *ft8_lib*. [github.com/kgoba/ft8_lib](https://github.com/kgoba/ft8_lib)
3. R. G. Gallager, "Low-density parity-check codes", *IRE Transactions on Information Theory*, vol. 8, no. 1, pp. 21–28, 1962. [doi:10.1109/TIT.1962.1057683](https://doi.org/10.1109/TIT.1962.1057683)
4. M. P. C. Fossorier and S. Lin, "Soft-decision decoding of linear block codes based on ordered statistics", *IEEE Transactions on Information Theory*, vol. 41, no. 5, pp. 1379–1396, 1995. [doi:10.1109/18.412683](https://doi.org/10.1109/18.412683)
