# Capstone: the codes of 5G and Wi-Fi

Shannon showed (Stage 13) that below a certain noise level a long enough code can make errors
as rare as you like, and said nothing about how to decode one. The convolutional code of the
[OFDM modem](capstone-ofdm.md) falls well short. Three families come close and can be decoded
fast: **turbo** codes, which carry the data of 3G and 4G, **LDPC** codes, which carry that of
Wi-Fi and 5G, and **polar** codes, which carry 5G's control messages.

## Try it

Send a picture through noise, bare and under each code. Lower Eb/N0 until the codes break, and
watch how differently they do it. Python is downloaded when you first touch the demo, so the
first run takes a while.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="codes">
<form>
<label>Eb/N0 <input type="range" name="ebn0_db" min="0" max="6" step="0.25" value="2"> <output></output> dB</label>
<label>Polar list <select name="size"><option value="8" selected>8 paths</option><option value="2">2 paths</option><option value="1">1 path</option></select></label>
<label>LDPC iterations, at most <select name="iterations"><option value="30" selected>30</option><option value="10">10</option><option value="3">3</option></select></label>
<label>Turbo rounds, at most <select name="rounds"><option value="8" selected>8</option><option value="2">2</option><option value="1">1</option></select></label>
<label>Noise number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
<span class="demo-presets">Try:
<button type="button" data-preset='{"ebn0_db": 1.25}'>On the edge</button>
<button type="button" data-preset='{"ebn0_db": 0}'>Past it</button>
<button type="button" data-preset='{"ebn0_db": 1.5, "size": 1}'>One path only</button>
<button type="button" data-preset='{"iterations": 3, "rounds": 1}'>Stopped early</button>
</span>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
 bits ─▶ encode ─▶ -1 / +1 ─▶ noise ─▶ likelihoods ─▶ decode ─▶ bits
```

| Package | Role | Background |
|---|---|---|
| `codes` | the turbo, LDPC and polar codes and the comparison | [Error control coding](14-error-control-coding.md), [Information theory](13-information-theory.md) |

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m codes
```

The tables below are its output.

## What arrives

Every code here has rate one half: 512 bits become about 1024. Each decoder is given not the
bits as sliced but how likely each is, the **log likelihood ratio**:

```python
{{#include ../capstone/codes/link.py:channel}}
```

## LDPC: many weak checks

A **low-density parity-check** code is a long list of parity checks, each on a few bits, and
each bit in a few checks [1]. The checks are laid out in squares of 64, every square empty or a
shifted identity, which keeps the description small and lets 64 checks be worked at once [3]:

```python
{{#include ../capstone/codes/ldpc.py:matrix}}
```

The staircase on the parity side lets the encoder solve for the parity bits one block after
another. The `code` argument takes another shape, which the
[satellite pass](capstone-satellite.md) uses for other rates and a longer block:

```python
{{#include ../capstone/codes/ldpc.py:encode}}
```

The decoder passes messages. Each check tells each of its bits what the other bits imply about
it, and the next check starts from the improved estimate. This is **belief propagation**, here
in its min-sum form [2]:

```python
{{#include ../capstone/codes/ldpc.py:decode}}
```

## Turbo: two codes that correct each other

A **turbo** code is two small convolutional codes over the same bits, the second taking them in
a scrambled order [7]. Each encoder feeds its own output back, so that a single 1 keeps
changing the parity long after:

```python
{{#include ../capstone/codes/turbo.py:trellis}}
```

The word sent is the bits themselves, then the parity of the two encoders taken in turn, which
makes the rate one half. The order of the second is LTE's for 512 bits [8]:

```python
{{#include ../capstone/codes/turbo.py:encode}}
```

Each code on its own is weak, and its decoder can work out exactly how likely each bit is from
the whole block: the **BCJR** algorithm, here keeping only the best path [9]:

```python
{{#include ../capstone/codes/turbo.py:bcjr}}
```

The trick is in going round. One decoder's opinion becomes the other's starting point, less
what the other had told it, so that no opinion is counted twice [7]:

```python
{{#include ../capstone/codes/turbo.py:decode}}
```

## Polar: make good channels and bad ones

Combine two bits as $(u_1 \oplus u_2,\ u_2)$ and decode them in order: the first has become
harder to get right than a bare bit, the second easier. Do that ten times over and the 1024
positions split into nearly perfect ones and nearly useless ones [4]. The data go in the good
ones and the rest are **frozen** at 0:

```python
{{#include ../capstone/codes/polar.py:construct}}
```

**Successive cancellation** decides the bits one at a time, each given those before. One wrong
decision cannot be undone. A **list** decoder keeps the few likeliest beginnings instead, and
a short CRC picks the right one at the end [5]:

```python
{{#include ../capstone/codes/polar.py:decode}}
```

## What they do

Fraction of blocks wrong, over 1000 blocks each. No code of rate one half can work below
Eb/N0 = 0.19 dB with these two levels:

| Eb/N0 | Uncoded | Convolutional | LDPC | Turbo | Polar, one path | Polar, list of 8 |
|---|---|---|---|---|---|---|
| 1.0 dB | 1.00 | 1.00 | 0.51 | 0.34 | 0.80 | 0.27 |
| 1.5 dB | 1.00 | 0.99 | 0.090 | 0.033 | 0.42 | 0.038 |
| 2.0 dB | 1.00 | 0.95 | 0.004 | 0.001 | 0.12 | 0.001 |
| 2.5 dB | 1.00 | 0.79 | 0.001 | 0 | 0.022 | 0 |
| 3.0 dB | 1.00 | 0.56 | 0 | 0 | 0.004 | 0 |
| 4.0 dB | 1.00 | 0.17 | 0 | 0 | 0 | 0 |

Bit error rate:

| Eb/N0 | Uncoded | Convolutional | LDPC | Turbo | Polar, one path | Polar, list of 8 |
|---|---|---|---|---|---|---|
| 1.0 dB | 0.057 | 0.042 | 0.037 | 0.028 | 0.28 | 0.079 |
| 2.0 dB | 0.038 | 0.015 | 0.00018 | 0.000002 | 0.026 | 0.00028 |
| 3.0 dB | 0.023 | 0.0038 | 0 | 0 | 0.00046 | 0 |

At this length the turbo code and the list of 8 are about level, and the LDPC code, whose shifts
were chosen here, is a little behind.

A polar block that fails is wrong in many bits, because each wrong decision misleads the ones
after it: at 1 dB it leaves more wrong bits than no code at all, though fewer wrong blocks.

The convolutional code here has only four states. Stronger ones, as used in real systems, do
better, at a cost that doubles with every bit of memory.

## In real systems

Longer blocks come closer to the limit, at the price of delay. Real systems also match the code's
rate to the channel, keep failed blocks and combine them with repeats, and use decoders in
hardware that trade a fraction of a decibel for speed and power.

## Testing

The tests in `capstone/codes/` check that LDPC words satisfy every check and that no two checks
share two bits, that the polar transform undoes itself, that every code returns what was sent
without noise, that the modern codes beat the convolutional one, that a list beats one path,
and that nothing works below Shannon's limit.

## Assumptions and choices

- One block length, 512 bits, and one rate. Longer blocks come closer to the limit.
- Two-level signalling over added Gaussian noise.
- The LDPC matrix has the shape of the standard ones, with shifts chosen here to close no
  cycle of four. It is not the Wi-Fi or 5G matrix.
- The polar positions are ranked by the Gaussian approximation at 2 dB, not by the table in
  the 5G standard. The CRC is 5G's 11-bit one [6].

## Not implemented

- Other rates and lengths, by puncturing and shortening.
- LTE's other block lengths and its rate matching.
- Joining the turbo code to a modem. The LDPC code is used by the
  [adaptive link](capstone-adaptive.md), the [receiver](capstone-receiver.md), the
  [voice call](capstone-voice.md), the [optical link](capstone-optical.md) and the
  [satellite link](capstone-satellite.md), and the polar code by
  [5G cell search](capstone-cellsearch.md).

## References

1. R. G. Gallager, "Low-density parity-check codes", *IRE Transactions on Information Theory*, vol. 8, no. 1, pp. 21–28, 1962. [doi:10.1109/TIT.1962.1057683](https://doi.org/10.1109/TIT.1962.1057683)
2. J. Chen, A. Dholakia, E. Eleftheriou, M. P. C. Fossorier and X.-Y. Hu, "Reduced-complexity decoding of LDPC codes", *IEEE Transactions on Communications*, vol. 53, no. 8, pp. 1288–1299, 2005. [doi:10.1109/TCOMM.2005.852852](https://doi.org/10.1109/TCOMM.2005.852852)
3. M. P. C. Fossorier, "Quasi-cyclic low-density parity-check codes from circulant permutation matrices", *IEEE Transactions on Information Theory*, vol. 50, no. 8, pp. 1788–1793, 2004. [doi:10.1109/TIT.2004.831841](https://doi.org/10.1109/TIT.2004.831841)
4. E. Arıkan, "Channel polarization: a method for constructing capacity-achieving codes for symmetric binary-input memoryless channels", *IEEE Transactions on Information Theory*, vol. 55, no. 7, pp. 3051–3073, 2009. [doi:10.1109/TIT.2009.2021379](https://doi.org/10.1109/TIT.2009.2021379)
5. I. Tal and A. Vardy, "List decoding of polar codes", *IEEE Transactions on Information Theory*, vol. 61, no. 5, pp. 2213–2226, 2015. [doi:10.1109/TIT.2015.2410251](https://doi.org/10.1109/TIT.2015.2410251)
6. 3GPP TS 38.212, *NR; Multiplexing and channel coding*.
7. C. Berrou, A. Glavieux and P. Thitimajshima, "Near Shannon limit error-correcting coding and decoding: turbo-codes", *Proceedings of ICC*, pp. 1064–1070, 1993. [doi:10.1109/ICC.1993.397441](https://doi.org/10.1109/ICC.1993.397441)
8. 3GPP TS 36.212, *E-UTRA; Multiplexing and channel coding*.
9. L. R. Bahl, J. Cocke, F. Jelinek and J. Raviv, "Optimal decoding of linear codes for minimizing symbol error rate", *IEEE Transactions on Information Theory*, vol. 20, pp. 284–287, 1974. [doi:10.1109/TIT.1974.1055186](https://doi.org/10.1109/TIT.1974.1055186)
