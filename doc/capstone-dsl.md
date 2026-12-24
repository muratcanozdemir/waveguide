# Capstone: a DSL modem

A telephone line was built to carry 3.4 kHz of speech. DSL sends megabits a second down the
same pair of wires, by splitting a couple of megahertz into hundreds of narrow tones, finding
out what each can carry, and putting the bits where the line is good. This capstone is such a
modem, on a model of the copper, its crosstalk and its noise.

## Try it

Lengthen the line and watch the high tones die. Cut the cyclic prefix without the shortening
filter, or let a broadcast station come on after the modems have trained, with the receive
window and without. Python is downloaded
when you first touch the demo, so the first run takes a while.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="dsl">
<form>
<label>Line length <input type="range" name="km" min="0.3" max="6" step="0.1" value="2"> <output></output> km</label>
<label>Unused branch half way <input type="range" name="tap_m" min="0" max="300" step="10" value="0"> <output></output> m</label>
<label>Other DSL lines in the cable <input type="range" name="disturbers" min="0" max="49" value="10"> <output></output></label>
<label>Band <select name="band"><option value="ADSL">ADSL, to 1.1 MHz</option><option value="ADSL2+" selected>ADSL2+, to 2.2 MHz</option></select></label>
<label><input type="checkbox" name="teq" checked> Shortening filter (TEQ)</label>
<label>Cyclic prefix <input type="range" name="prefix" min="0" max="128" step="8" value="64"> <output></output> samples</label>
<label><input type="checkbox" name="window" checked> Receive window</label>
<label>Noise margin <input type="range" name="margin_db" min="0" max="12" value="6"> <output></output> dB</label>
<label><input type="checkbox" name="station"> A station comes on the air after training</label>
<label>Noise number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
<span class="demo-presets">Try:
<button type="button" data-preset='{"km": 4}'>Far from the exchange</button>
<button type="button" data-preset='{"teq": false, "prefix": 16}'>Echo past the prefix</button>
<button type="button" data-preset='{"station": true}'>A station comes on</button>
</span>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
 bits ─▶ QAM on each tone ─▶ inverse FFT ─▶ cyclic prefix ─▶ copper ─▶ + crosstalk, noise
                 ▲                                                              │
            bit table ◀── SNR of each tone ◀── FFT ◀── window ◀────── TEQ ◀────┘
                                                 │
                                     one complex gain per tone ─▶ bits
```

| Part | Role | Background |
|---|---|---|
| `dsl.line` | the copper pair, bridged taps and the noise | [LTI systems](04-lti-systems.md) |
| `dsl.modem` | tones, prefix, constellations and the shortening filter | [Filtering](05-filtering.md), [Digital modulation](11-digital-modulation.md) |
| `dsl.loading` | which tone carries how many bits | [Information theory](13-information-theory.md) |
| `dsl.session` | training, data and repair | |

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m dsl
```

The tables below are its output.

## The line

A pair's resistance rises with frequency, as the current crowds into the wires' skin. The
values per kilometre of 0.4 mm wire are tabulated [1]:

```python
{{#include ../capstone/dsl/line.py:primary}}
```

From them follows a **chain matrix** for any length, and pieces are joined by multiplying.
A **bridged tap**, a branch left over from an earlier subscriber, is one more matrix, and it
cuts notches where its length is a quarter of a wavelength:

```python
{{#include ../capstone/dsl/line.py:chain}}
```

Other lines in the same cable leak into this one, more at high frequencies (far-end
crosstalk) [1]:

```python
{{#include ../capstone/dsl/line.py:noise}}
```

## Tones

**Discrete multitone** is OFDM on a wire [2]: 4.3125 kHz a tone, 4000 symbols a second that
carry data. ADSL2+ uses tones 33 to 511 downstream [3]. Unlike a radio, a wire holds still,
so each tone can have its own constellation:

```python
{{#include ../capstone/dsl/modem.py:qam}}
```

## Loading

A tone with signal-to-noise ratio SNR can carry $\log_2(1 + \text{SNR}/\Gamma)$ bits, where
the **gap** $\Gamma$ is what uncoded QAM needs over Shannon [4]. The modem adds 6 dB of margin
and takes off 3 dB for coding gain. Bits are then given out one at a time, each to the tone
where it costs the least power, until the power runs out (Levin and Campello) [5]:

```python
{{#include ../capstone/dsl/loading.py:greedy}}
```

The modems learn each tone's gain and SNR by sending known symbols:

```python
{{#include ../capstone/dsl/session.py:train}}
```

## Echo

The line's impulse response is far longer than the cyclic prefix, and what spills into the
next symbol is noise. A **time-domain equaliser** (TEQ) is a short filter in the receiver that
gathers the echo into the prefix's length [6]:

```python
{{#include ../capstone/dsl/modem.py:teq}}
```

## Interference from outside

Cutting a symbol out of the received samples with square edges is kind to the modem's own tones,
which repeat in the prefix, and unkind to anything else: a radio station's carrier does not fit
the symbol, so its FFT spreads it, falling off only as one over the distance in tones. A
**receive window** fades the edges [7]. It takes some samples from the end of the prefix, fades
them in and the symbol's last samples out, and adds the two, which gives back the modem's own
signal exactly:

```python
{{#include ../capstone/dsl/modem.py:window}}
```

Those samples have to be free of echo, so the shortening filter has that much less prefix to
work with: 32 samples of the 64 here, and never more than half.

## When the noise changes

The table made at training is only right while the line stays as it was. When a tone goes bad,
**bit swapping** moves its bits to tones with room:

```python
{{#include ../capstone/dsl/loading.py:swap}}
```

## What it does

Megabits a second downstream, 0.4 mm line, 10 other DSL lines in the cable:

| km | 0.5 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| ADSL, to 1.1 MHz | 13.1 | 12.6 | 11.6 | 8.1 | 3.8 | 1.6 |
| ADSL2+, to 2.2 MHz | 23.7 | 22.0 | 16.7 | 8.2 | 3.8 | 1.6 |

Doubling the band only helps a short line: beyond 3 km nothing above 1.1 MHz arrives.

The prefix costs no rate here, since a data symbol is counted at 4000 a second either way. In
a real modem every prefix sample is time not used for data, which is what the TEQ saves. The
window, half the prefix at these lengths, also softens echo that spills past it:

| km | Prefix 0 | with TEQ | Prefix 16 | with TEQ | Prefix 64 | with TEQ |
|---|---|---|---|---|---|---|
| 1 | 4.7 | 16.2 | 18.9 | 21.8 | 21.6 | 22.0 |
| 2 | 2.3 | 12.0 | 12.7 | 16.4 | 16.3 | 16.7 |
| 4 | 0.7 | 2.1 | 1.7 | 3.4 | 3.7 | 3.8 |

At 2 km, 49 other lines take the rate from 18.9 Mbit/s, with none, to 15.3. A bridged tap of
50 to 300 m takes 16.7 down to about 14.4.

The same power, shared out three ways, at 3 km:

| Loading | Greedy | 2 bits on each tone | 4 bits | 8 bits, the best single size |
|---|---|---|---|---|
| Mbit/s | 8.2 | 1.9 | 3.2 | 4.5 |

The gap is a good guide. Loaded for a given gap with no margin or code, at 2 km:

| Gap | 3 dB | 6 dB | 8 dB | 9.8 dB |
|---|---|---|---|---|
| Mbit/s | 22.5 | 20.8 | 19.6 | 18.5 |
| Bits wrong | $4.1 \times 10^{-3}$ | $2.7 \times 10^{-4}$ | $1.3 \times 10^{-5}$ | $1.1 \times 10^{-6}$ |

A broadcast station at 810 kHz, 10 kHz wide, comes on after training. It is two or three tones
wide, but the FFT spreads it much further, and how far depends on the window:

| Window, samples | 0 | 8 | 16 | 32 |
|---|---|---|---|---|
| Tones spoilt at 2 km | 170 | 55 | 48 | 44 |
| Mbit/s after swapping | 12.8 | 14.6 | 14.9 | 15.1 |
| Tones spoilt at 3 km | 98 | 133 | 73 | 36 |
| Mbit/s after swapping | 6.4 | 5.7 | 6.6 | 7.5 |

With the old table $4.4 \times 10^{-3}$ of the bits are wrong at 2 km with a window of 32. After
swapping none are, but there is not power enough to move them all, and the rate falls from 16.7
to 15.1 Mbit/s. A very short window is no sure gain: at 3 km, one of 8 samples does worse than
none.

## In real systems

The biggest gain is less copper: fibre to a street cabinet leaves a few hundred metres of it.
Then come **vectoring**, which cancels the crosstalk between a cable's lines, error correction with
retransmission against bursts of noise, and removing bridged taps.

## Testing

The tests in `capstone/dsl/` check the line's loss and the notch of a bridged tap, that two
lengths of line make the whole, that every constellation is read back, that loading keeps
within its power and beats any single size, that the measured error rate is what the gap
predicts, that the TEQ saves a short prefix, that the window leaves the signal whole and keeps a station
to fewer tones, and that swapping repairs what a station spoils.

## Assumptions and choices

- Downstream only, with the other direction on separate frequencies, so no near-end crosstalk.
- Both modems present 100 Ω, and a fourth order high-pass at 100 kHz stands for the splitter.
- The modems' symbol and sample clocks agree.
- Crosstalk is noise of the standard model's level, not other modems' actual signals.
- The margin is all that protects against errors: no code is run.

## Not implemented

- Reed–Solomon and trellis coding, interleaving and framing.
- Cancelling a station with a reference from a pair's common mode, or shaping the transmitted
  symbols' edges.
- Vectoring, which cancels crosstalk, and VDSL2's wider bands.

## References

1. T. Starr, J. M. Cioffi and P. Silverman, *Understanding Digital Subscriber Line Technology*, Prentice Hall, 1999.
2. J. A. C. Bingham, "Multicarrier modulation for data transmission: an idea whose time has come", *IEEE Communications Magazine*, vol. 28, no. 5, pp. 5–14, 1990. [doi:10.1109/35.54342](https://doi.org/10.1109/35.54342)
3. ITU-T Recommendation G.992.5, *Asymmetric digital subscriber line transceivers – Extended bandwidth ADSL2 (ADSL2plus)*.
4. J. M. Cioffi, "A multicarrier primer", ANSI T1E1.4/91-157, 1991.
5. J. Campello, "Practical bit loading for DMT", *IEEE International Conference on Communications*, 1999. [doi:10.1109/ICC.1999.765384](https://doi.org/10.1109/ICC.1999.765384)
6. N. Al-Dhahir and J. M. Cioffi, "Optimum finite-length equalization for multicarrier transceivers", *IEEE Transactions on Communications*, vol. 44, pp. 56–64, 1996. [doi:10.1109/26.476097](https://doi.org/10.1109/26.476097)
7. S. Kapoor and S. Nedic, "Interference suppression in DMT receivers using windowing", *IEEE
   International Conference on Communications*, pp. 778–782, 2000.
   [doi:10.1109/ICC.2000.853605](https://doi.org/10.1109/ICC.2000.853605)
