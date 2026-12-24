# Capstone: a single-carrier receiver

What a software-defined radio (SDR) does with raw samples: find the symbols when the sender's
clock, carrier and channel are all unknown. It joins the pulses and filters of Stages 5 and 6
to the carriers of Stage 7 and the constellations of Stage 11. Everything here is simulated, so
no radio is needed.

The [OFDM modem](capstone-ofdm.md) avoids most of these problems with long symbols and a cyclic
prefix. Satellite, telemetry and many low-rate links send one short pulse after another, and have
to solve them.

## Try it

Type a message and break the link in different ways. Turn off a part of the receiver to see what
it was doing. Python is downloaded when you first touch the demo, so the first run takes a while.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="receiver">
<form>
<label>Message <input type="text" name="message" maxlength="200" value="Hello from a software-defined radio!"></label>
<label>Modulation <select name="bits_per_symbol"><option value="2" selected>QPSK</option><option value="4">16-QAM</option></select></label>
<label>Error correction <select name="code"><option value="none">none</option><option value="1/2" selected>rate 1/2</option><option value="3/4">rate 3/4</option></select></label>
<label>Es/N0 <input type="range" name="esn0_db" min="0" max="35" value="20"> <output></output> dB</label>
<label>Carrier offset <input type="range" name="cfo_percent" min="-20" max="20" value="2"> <output></output> % of symbol rate</label>
<label>Clock error <input type="range" name="clock_ppm" min="-1000" max="1000" step="50" value="50"> <output></output> ppm</label>
<label>Sampling is late by <input type="range" name="delay" min="0" max="0.95" step="0.05" value="0.4"> <output></output> symbols</label>
<label>Echo <input type="range" name="echo" min="0" max="0.7" step="0.1" value="0"> <output></output></label>
<label><input type="checkbox" name="timing" checked> Timing loop</label>
<label><input type="checkbox" name="carrier" checked> Carrier recovery</label>
<label><input type="checkbox" name="equaliser" checked> Equaliser</label>
<label>Noise number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
<span class="demo-presets">Try:
<button type="button" data-preset='{"echo": 0.5}'>Echo</button>
<button type="button" data-preset='{"echo": 0.5, "equaliser": false}'>Echo, no equaliser</button>
<button type="button" data-preset='{"clock_ppm": 1000, "timing": false}'>Drifting clock, no timing loop</button>
<button type="button" data-preset='{"carrier": false}'>No carrier recovery</button>
<button type="button" data-preset='{"bits_per_symbol": 4, "esn0_db": 26}'>16-QAM</button>
<button type="button" data-preset='{"esn0_db": 8, "code": "none"}'>Weak signal, no code</button>
</span>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
 bytes ─▶ checksum ─▶ scramble ─▶ code ─▶ symbols ─▶ pulse shaping ─▶ echo, clock, carrier, noise
                                                                          │
 bytes ◀─ descramble ◀─ decode ◀─ decide ◀─ carrier loop ◀─ equaliser ◀─ frame ◀─ timing ◀─ matched ◀─ coarse
                                                               sync      loop     filter     carrier
```

| Package | Role | Background |
|---|---|---|
| `receiver` | the transmitter, the impairments and the receiver | [Filtering](05-filtering.md), [Sampling](06-sampling.md), [Analog modulation](07-modulation.md), [Digital modulation](11-digital-modulation.md) |
| `codes` | the low-density parity-check code and its decoder | [Error control coding](14-error-control-coding.md) |
| `channel` | adds the noise | [Probability and random processes](08-probability-and-random-processes.md) |

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m receiver
```

The tables below are its output.

## The frame

A frame is 200 symbols of run-in for the loops to settle on, a preamble of 64 known symbols, the
data with a CRC-32 checksum, and a short tail. The data bits are XORed with a fixed pseudorandom
sequence, so that a run of zeros still changes symbol often enough for the timing loop.

Each symbol is sent as a **root-raised-cosine** pulse. The receiver filters with the same pulse,
which is the matched filter for white noise. The two together make a raised cosine, which is
zero at every other symbol instant, so symbols do not interfere [1].

```python
{{#include ../capstone/receiver/link.py:transmit}}
```

## Error correction

A frame can be any length, so the code is made to fit: the smallest one of the chosen rate that
holds the bits, with the places left over filled with zeros that are never sent. The receiver
turns each equalised symbol into a likelihood for each of its bits, and the decoder is as in
[the codes capstone](capstone-codes.md):

```python
{{#include ../capstone/receiver/fec.py:shorten}}
```

## The link

The simulated link adds what two separate radios and the air between them would:

```python
{{#include ../capstone/receiver/link.py:impair}}
```

## Coarse carrier offset

Two oscillators never agree, so the constellation turns. Raising the signal to the fourth power
removes most of the data from QPSK and square QAM and leaves a tone at four times the offset [2]:

```python
{{#include ../capstone/receiver/link.py:coarse}}
```

## Symbol timing

The receiver does not know when the sender's symbols peak, and its sample clock drifts against
the sender's. A **Gardner** loop looks at two successive symbols and the sample halfway between
them, and moves its sampling instant until that middle sample averages to zero [3]. A cubic
through four samples gives the value between samples [4].

```python
{{#include ../capstone/receiver/link.py:timing}}
```

The loop starts from the estimate of Oerder and Meyr [5]. Without it, a frame that arrives half a
symbol off can leave the loop stuck for the whole run-in.

## Frame synchronisation

A correlation with the preamble says where the data starts. It is normalised, so that the score
does not depend on how loud the signal is:

```python
{{#include ../capstone/receiver/link.py:frame}}
```

## Equaliser and carrier loop

An echo smears each symbol into the next. A filter across the symbols undoes it: solved by least
squares on the preamble, then adjusted towards each decision with the LMS rule [6]. A second-order
loop removes the phase that the coarse estimate left, again from the decisions, as a Costas loop
does [7]. Both take small steps. In noise many decisions are wrong, and a loop that believes
each one slips to a neighbouring phase.

```python
{{#include ../capstone/receiver/link.py:equalise}}
```

The whole receiver is these steps in order:

```python
{{#include ../capstone/receiver/link.py:receive}}
```

## What it does

Fraction of 200-byte frames lost, with no echo and no error correction:

| Es/N0 | QPSK | 16-QAM |
|---|---|---|
| 10 dB | 0.99 | 1.00 |
| 12 dB | 0.34 | 1.00 |
| 14 dB | 0.01 | 1.00 |
| 18 dB | 0.00 | 0.71 |
| 22 dB | 0.00 | 0.00 |

One wrong bit loses such a frame. With the code, most wrong bits are put right:

| | Es/N0 | No code | Rate 1/2 | Rate 3/4 |
|---|---|---|---|---|
| QPSK | 3 dB | 1.00 | 0.36 | 1.00 |
| QPSK | 4 dB | 1.00 | 0.05 | 1.00 |
| QPSK | 6 dB | 1.00 | 0.00 | 0.02 |
| 16-QAM | 11 dB | 1.00 | 0.05 | 0.91 |
| 16-QAM | 12 dB | 1.00 | 0.00 | 0.14 |
| 16-QAM | 14 dB | 1.00 | 0.00 | 0.00 |

The rate 1/2 code gets QPSK through about 10 dB weaker than no code. Half the symbols then carry
parity, so a frame takes longer. Below 3 dB the limit is no longer the code but the loops: told
the carrier exactly, and with no equaliser to add its own noise, this receiver reads every frame
at 2 dB.

QPSK at 20 dB with one part of the receiver switched off:

| | No echo | Echo of half the amplitude |
|---|---|---|
| Everything on | 0.00 | 0.00 |
| No timing loop | 0.01 | 0.46 |
| No carrier recovery | 1.00 | 1.00 |
| No equaliser | 0.00 | 1.00 |

The timing loop looks almost unnecessary without an echo. That is because the equaliser can make
up for a sampling instant that is off by a fixed amount. It cannot follow one that keeps moving:
with a clock error of 200 parts per million or more and no timing loop, every frame is lost.

## In real systems

A real radio adds its own faults: a constant offset, unequal I and Q branches, clipping and a gain
that must be set. Receivers correct these first and track the loops over a continuous stream. At
low signal they often let the decoder and the loops help each other, decoding and tracking in
turn. A good antenna and filter help more than any of it.

## Testing

The tests in `capstone/receiver/` check that the pulse pair leaves no interference, that the
interpolator is exact for a cubic, that the fourth power finds the carrier offset, that frames
arrive for any sampling instant, carrier phase and a clock error of either sign, that the timing
loop's slope matches the clock error, that each part of the receiver is needed, that any length
can be coded and mended, and that coded frames arrive where uncoded ones are lost.

## Assumptions and choices

- The receiver is told the length of the data, the modulation and the code: there is no header.
- It processes a recorded burst, so the coarse carrier estimate sees the whole frame.
- The echo is one fixed path, and the channel does not change during a frame.
- Four samples per symbol.

## Not implemented

- Decoding and tracking in turn, which would reach the code's own limit.
- Finding where a burst starts in a long stream, or a continuous stream of frames.
- Gain control beyond one scaling of the whole burst.
- A fractionally spaced equaliser.
- Samples from a real radio.

## References

1. H. Nyquist, "Certain topics in telegraph transmission theory", *Transactions of the AIEE*, vol. 47, pp. 617–644, 1928. [doi:10.1109/T-AIEE.1928.5055024](https://doi.org/10.1109/T-AIEE.1928.5055024)
2. A. J. Viterbi and A. M. Viterbi, "Nonlinear estimation of PSK-modulated carrier phase with application to burst digital transmission", *IEEE Transactions on Information Theory*, vol. 29, pp. 543–551, 1983. [doi:10.1109/TIT.1983.1056713](https://doi.org/10.1109/TIT.1983.1056713)
3. F. M. Gardner, "A BPSK/QPSK timing-error detector for sampled receivers", *IEEE Transactions on Communications*, vol. 34, pp. 423–429, 1986. [doi:10.1109/TCOM.1986.1096561](https://doi.org/10.1109/TCOM.1986.1096561)
4. L. Erup, F. M. Gardner and R. A. Harris, "Interpolation in digital modems. II. Implementation and performance", *IEEE Transactions on Communications*, vol. 41, pp. 998–1008, 1993. [doi:10.1109/26.231921](https://doi.org/10.1109/26.231921)
5. M. Oerder and H. Meyr, "Digital filter and square timing recovery", *IEEE Transactions on Communications*, vol. 36, pp. 605–612, 1988. [doi:10.1109/26.1476](https://doi.org/10.1109/26.1476)
6. B. Widrow and M. E. Hoff, "Adaptive switching circuits", *IRE WESCON Convention Record*, part 4, pp. 96–104, 1960.
7. J. P. Costas, "Synchronous communications", *Proceedings of the IRE*, vol. 44, pp. 1713–1718, 1956. [doi:10.1109/JRPROC.1956.275063](https://doi.org/10.1109/JRPROC.1956.275063)
