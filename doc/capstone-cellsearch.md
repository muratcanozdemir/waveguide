# Capstone: finding a 5G cell

A phone that is switched on knows nothing: not when a cell's frames begin, not its frequency
to better than its own cheap clock, not even whether there is a cell. This capstone does what
the phone does in that first second. It finds the synchronisation signals in noise, reads the
cell's number and its first broadcast message, and asks to be let in.

## Try it

Turn the signal down until the cells vanish, slide a weak neighbour's block under the cell's,
or move the phone away and watch the timing advance grow. Python is downloaded when you first touch the demo, so the first run takes a
while.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="cellsearch">
<form>
<label>Cell identity <input type="number" name="identity" min="0" max="1007" value="17" style="width: 6em"></label>
<label>SNR per subcarrier <input type="range" name="snr_db" min="-12" max="20" value="3"> <output></output> dB</label>
<label>Phone's carrier is off by <input type="range" name="offset_khz" min="-17" max="17" value="7"> <output></output> kHz</label>
<label><input type="checkbox" name="neighbour" checked> A weaker neighbouring cell</label>
<label>Its block starts later by <input type="range" name="later" min="0" max="16" step="0.5" value="12"> <output></output> symbols (under 4 they overlap)</label>
<label>It is weaker by <input type="range" name="weaker_db" min="0" max="15" value="4"> <output></output> dB</label>
<label><input type="checkbox" name="cancel" checked> Cancel each cell found, and look again</label>
<label><input type="checkbox" name="echoes"> Echoes</label>
<label>Distance to the cell <input type="range" name="distance_km" min="0" max="16" step="0.5" value="5"> <output></output> km</label>
<label>Noise number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
<span class="demo-presets">Try:
<button type="button" data-preset='{"snr_db": -5}'>Cell edge</button>
<button type="button" data-preset='{"snr_db": -12}'>Too far gone</button>
<button type="button" data-preset='{"echoes": true, "distance_km": 15}'>Far, with echoes</button>
<button type="button" data-preset='{"later": 1, "weaker_db": 10, "snr_db": 10}'>A neighbour underneath</button>
</span>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
 cell:   PSS ─ PBCH ─ SSS ─ PBCH, every 20 ms
 phone:  PSS search ─▶ carrier ─▶ SSS ─▶ pilots ─▶ message ─▶ preamble
          ▲ and again, with the cell that was read taken out ◀┘
          timing        CP        identity   channel    polar        │
 cell:                                          timing advance ◀─ correlate
```

| Part | Role | Background |
|---|---|---|
| `cellsearch.sequences` | the standard's synchronisation and scrambling sequences | [Random processes](08-probability-and-random-processes.md) |
| `cellsearch.block` | the synchronisation signal block and its OFDM | [OFDM modem](capstone-ofdm.md) |
| `cellsearch.message` | the master information block, CRC and polar code | [Codes](capstone-codes.md) |
| `cellsearch.search` | the receiver | |
| `cellsearch.access` | random access preambles and timing advance | [Random access](16-random-access.md) |

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m cellsearch
```

The tables below are its output.

## What a cell sends

Every 20 ms a cell sends a block of four OFDM symbols: the **primary** synchronisation signal,
the **broadcast channel**, the **secondary** signal, and the channel again [1]:

```python
{{#include ../capstone/cellsearch/block.py:layout}}
```

## The primary signal

There are only three of them, one m-sequence started at three places, so a phone can afford to
slide all three along everything it hears, at several guesses of its own clock's error:

```python
{{#include ../capstone/cellsearch/sequences.py:pss}}
```

```python
{{#include ../capstone/cellsearch/search.py:primary}}
```

This gives the time, a third of the cell's identity and the carrier to within half a
subcarrier. The cyclic prefixes then give the rest [2]:

```python
{{#include ../capstone/cellsearch/search.py:fraction}}
```

## The secondary signal

It names one of 336 groups, making $3 \times 336 = 1008$ cell identities. The primary signal
just found serves to measure the channel, so the comparison can keep the phase:

```python
{{#include ../capstone/cellsearch/sequences.py:sss}}
```

```python
{{#include ../capstone/cellsearch/search.py:secondary}}
```

## The broadcast channel

Its pilots sit at positions that depend on the cell, and carry a sequence that depends on
which of up to eight blocks, one to a beam, this is. So finding which sequence fits also finds
the block's index. The 24 bits of the **master information block**, chiefly the frame number
and where to look next [3], travel with 8 more from the physical layer, a 24-bit CRC and a
polar code [4]:

```python
{{#include ../capstone/cellsearch/message.py:code}}
```

```python
{{#include ../capstone/cellsearch/search.py:broadcast}}
```

A message that passes its CRC is what separates a cell from a chance peak.

## A cell under a cell

Neighbours' blocks can land on top of one another, and the stronger one then drowns the other.
But a cell whose message has been read is wholly known: its number, its block's index and its
bits give back every sample it sent. So the phone fits what the air did to them, a gain at each
of a few delays and a finer value of the carrier's error, subtracts the result and looks again
(**successive cancellation**):

```python
{{#include ../capstone/cellsearch/search.py:cancel}}
```

```python
{{#include ../capstone/cellsearch/search.py:search}}
```

## Asking to be let in

The phone now sends one of 64 **preambles**, cyclic shifts of Zadoff–Chu sequences [5]. It
arrives a round trip late, which in the frequency domain is a phase that turns with frequency:

```python
{{#include ../capstone/cellsearch/access.py:send}}
```

The cell correlates, finds which shift's window holds the peak and how far into it, and sends
back a **timing advance**, so that phones near and far arrive together:

```python
{{#include ../capstone/cellsearch/access.py:detect}}
```

## What it does

One block, one antenna, the carrier anywhere within ±17 kHz, 200 trials. Each of the first
three columns is that step alone, given the right answers to the ones before:

| SNR | Primary | Secondary | Message | All together | Carrier error |
|---|---|---|---|---|---|
| 3 dB | 100 % | 100 % | 100 % | 100 % | 207 Hz |
| 0 dB | 100 % | 100 % | 100 % | 100 % | 335 Hz |
| -3 dB | 100 % | 100 % | 100 % | 94 % | 509 Hz |
| -6 dB | 94 % | 100 % | 86 % | 52 % | 550 Hz |
| -8 dB | 48 % | 95 % | 12 % | 2 % | 1058 Hz |
| -10 dB | 8 % | 73 % | 0 % | 0 % | — |

A real phone goes further down by adding up several 20 ms periods and using more antennas.

A second cell whose block overlaps the first's, by any amount, in 200 trials. The SNR is the
stronger cell's, and no trial reported a cell that was not there:

| SNR | The second is weaker by | 0 dB | 3 dB | 6 dB | 10 dB | 15 dB |
|---|---|---|---|---|---|---|
| 10 dB | found in one look | 78 % | 78 % | 65 % | 14 % | 1 % |
| 10 dB | found by cancelling | 100 % | 100 % | 100 % | 100 % | 75 % |
| 3 dB | found in one look | 78 % | 72 % | 40 % | 2 % | 0 |
| 3 dB | found by cancelling | 100 % | 100 % | 91 % | 18 % | 0 |

What is left to limit it is the noise: at 3 dB a cell 10 dB weaker is at -7 dB, where one
block is hardly enough even alone.

Random access, one phone up to 15 km away, with the SNR taken over the preamble's 1.05 MHz:

| SNR | -12 dB | -15 dB | -18 dB | -21 dB |
|---|---|---|---|---|
| Heard at the right distance | 100 % | 98.8 % | 47.8 % | 7.5 % |
| False preambles per occasion | 0.018 | 0.020 | 0.020 | 0.018 |
| Distance error | 11 m | 12 m | 15 m | 18 m |

Two phones that pick the same preamble at the same moment collide. The chance for a given one
is 1.6 % with one other phone, 13 % with nine and 37 % with twenty-nine, and they try again
after random waits, as in [random access](16-random-access.md).

## In real systems

Real cells send the block in one beam after another, and phones add up several periods and
use more than one antenna, so they reach further down than this one. A phone also remembers where
it last found cells, and one whose preamble goes unanswered tries again with more power.

## Testing

The tests in `capstone/cellsearch/` check the sequences' correlations, that the 1008
identities differ, the block's layout, that the message survives its code and another cell's
scrambling does not, that cells are found at any time and carrier, that cancelling a cell
leaves little but noise and uncovers a weaker one, that noise holds none, and that every preamble is told apart and placed.

## Assumptions and choices

- 15 kHz subcarriers, a 256-point FFT and a single antenna.
- The cell's clock is right, and only the phone's is off.
- The channel does not move during a block, and echoes are a few samples at most.
- The polar code's positions are chosen as in the [codes capstone](capstone-codes.md), with no
  interleaving, and the broadcast channel is not scrambled a second time over its payload. The
  sequences and the block's layout are the standard's, but **a real phone could not read this
  message**, nor this receiver a real cell's.
- The preambles use one cyclic shift spacing, for cells up to about 17 km.

## Not implemented

- Beam sweeping, and the system information that follows.
- The rest of random access: the response, and the two messages that settle collisions.

## References

1. 3GPP TS 38.211, *NR; Physical channels and modulation*.
2. J.-J. van de Beek, M. Sandell and P. O. Börjesson, "ML estimation of time and frequency offset in OFDM systems", *IEEE Transactions on Signal Processing*, vol. 45, pp. 1800–1805, 1997. [doi:10.1109/78.599949](https://doi.org/10.1109/78.599949)
3. 3GPP TS 38.331, *NR; Radio Resource Control (RRC) protocol specification*.
4. 3GPP TS 38.212, *NR; Multiplexing and channel coding*.
5. D. Chu, "Polyphase codes with good periodic correlation properties", *IEEE Transactions on Information Theory*, vol. 18, pp. 531–532, 1972. [doi:10.1109/TIT.1972.1054840](https://doi.org/10.1109/TIT.1972.1054840)
