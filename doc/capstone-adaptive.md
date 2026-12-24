# Capstone: an adaptive link

A link that changes how fast it sends as the channel changes, and repairs failures by sending
more. LTE and NR work this way. It joins the constellations of Stage 11 and the coding of Stage 14 to the
capacity of Stage 13.

One fixed scheme is always wrong on a fading channel: too slow when the signal is strong, and
lost when it is weak.

## Try it

Set the average signal strength and watch the sender follow the channel through its fades.
Compare it with a fixed scheme, or give it a wrong channel report. Python is downloaded when you first
touch the demo, so the first run takes a while. Each run simulates 100 blocks.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="adaptive">
<form>
<label>Average signal to noise <input type="range" name="snr_db" min="0" max="30" value="15"> <output></output> dB</label>
<label>Channel changes <select name="doppler"><option value="0.001">very slowly</option><option value="0.01" selected>slowly</option><option value="0.05">quickly</option><option value="0.2">very quickly</option></select></label>
<label>Scheme <select name="scheme"><option value="-1" selected>adaptive</option><option value="1">always QPSK 1/2</option><option value="3">always 16-QAM 1/2</option><option value="5">always 64-QAM 2/3</option></select></label>
<label>Code <select name="code"><option value="ldpc" selected>LDPC</option><option value="conv">convolutional</option></select></label>
<label>Retransmission <select name="harq"><option value="incremental" selected>incremental redundancy</option><option value="chase">Chase combining</option><option value="none">nothing combined</option></select></label>
<label>Report is wrong by <input type="range" name="report_error_db" min="-6" max="6" value="0"> <output></output> dB</label>
<label><input type="checkbox" name="outer_loop" checked> Outer loop</label>
<label>Channel number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
          SNR report (late, maybe wrong)
     ┌───────────────────────────────────────────┐
     ▼                                           │
 choose scheme ◀─ outer loop ◀─ ACK / NACK ◀───┐ │
     │                                         │ │
     ▼                                         │ │
 block ─▶ code ─▶ select bits ─▶ QAM ─▶ fading + noise ─▶ soft bits ─▶ add up ─▶ Viterbi
                      ▲                                                              │
                      └──────────────── retransmit while it fails ◀──────────────────┘
```

| Package | Role | Background |
|---|---|---|
| `adaptive` | the schemes, rate matching, HARQ, the choice of scheme, the simulation | [Information theory](13-information-theory.md), [Digital modulation](11-digital-modulation.md) |
| `ofdm` | turns received symbols into soft bits | [the OFDM modem](capstone-ofdm.md) |

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m adaptive
```

The tables below came from `--blocks 2000`, which takes several minutes.

## Schemes

Every transmission is a slot of 120 symbols. A scheme decides how many bits go into it: more
points in the constellation or less coding carry more, and need a cleaner signal.

| Modulation | Code rate | Bits per symbol | SNR for 1 failure in 10 |
|---|---|---|---|
| BPSK | 1/2 | 0.48 | −0.1 dB |
| QPSK | 1/2 | 0.98 | 3.2 dB |
| QPSK | 3/4 | 1.48 | 6.3 dB |
| 16-QAM | 1/2 | 1.98 | 9.8 dB |
| 16-QAM | 3/4 | 2.98 | 12.9 dB |
| 64-QAM | 2/3 | 3.98 | 18.2 dB |
| 64-QAM | 3/4 | 4.48 | 19.1 dB |
| 64-QAM | 5/6 | 4.98 | 20.3 dB |

## One code, many rates

Only the rate 1/2 code of Stage 14 is used. Higher rates come from leaving coded bits out
(**puncturing**). The bits sit in a ring, those to send first at the front [1]:

```python
{{#include ../capstone/adaptive/coding.py:ring}}
```

## Hybrid ARQ

A receiver that cannot decode a block keeps what it heard and asks for more. It adds the
likelihood ratios of the transmissions before decoding [2]:

- **Chase combining** sends the same bits again, which adds up their signal [3].
- **Incremental redundancy** carries on round the ring, sending the bits that were left out,
  so the code itself gets stronger.

## Choosing a scheme

The sender picks the fastest scheme that the reported SNR is enough for:

```python
{{#include ../capstone/adaptive/link.py:choose}}
```

The report is late and may be wrong. An **outer loop** corrects for this using only whether
blocks got through: it takes an offset down a step after a failure, and up a ninth of a step
after a success. It settles where one first transmission in ten fails [4].

```python
{{#include ../capstone/adaptive/link.py:simulate}}
```

## What it does

In Rayleigh fading, in information bits per symbol, retransmissions included:

| Mean SNR | Shannon | Adaptive | QPSK 1/2 | 16-QAM 1/2 | 64-QAM 2/3 | First fails | Lost |
|---|---|---|---|---|---|---|---|
| 0 dB | 0.86 | 0.37 | 0.36 | 0.10 | 0.02 | 0.41 | 0.069 |
| 5 dB | 1.72 | 0.81 | 0.69 | 0.54 | 0.28 | 0.20 | 0.023 |
| 10 dB | 2.91 | 1.56 | 0.87 | 1.20 | 0.95 | 0.13 | 0.006 |
| 15 dB | 4.33 | 2.47 | 0.94 | 1.65 | 1.84 | 0.11 | 0.001 |
| 20 dB | 5.88 | 3.61 | 0.97 | 1.87 | 2.93 | 0.06 | none |
| 25 dB | 7.50 | 4.39 | 0.98 | 1.95 | 3.62 | 0.03 | 0.001 |

Shannon is the ergodic capacity of Stage 13. The link reaches about half of it: its code is
short and weak, and each transmission sees a single fade instead of averaging over many. At the ends of the table the failure target cannot be met, for lack of a slower or a
faster scheme.

What HARQ is for shows with a scheme that is too fast and no adaptation. 16-QAM 3/4 is made for
12.9 dB; the figures are bits per symbol, with the fraction of blocks lost after four attempts:

| SNR | No combining | Chase | Incremental |
|---|---|---|---|
| 6 dB | 0 (all) | 0.49 (0.37) | 0.94 (0.02) |
| 9 dB | 0 (all) | 1.26 | 1.37 |
| 11 dB | 0.81 (0.28) | 1.72 | 1.72 |
| 13 dB | 2.67 | 2.72 | 2.72 |

When the link adapts well, few blocks need a second attempt, and the two kinds of HARQ give
almost the same throughput.

The outer loop, at 15 dB with a report that is wrong (throughput, and first transmissions that
fail):

| Report error | Without it | With it |
|---|---|---|
| 4 dB too low | 1.75 (0.01) | 2.50 (0.10) |
| none | 2.49 (0.04) | 2.47 (0.11) |
| 4 dB too high | 2.14 (0.51) | 2.52 (0.10) |

With a correct report it gains nothing: a 10% target is a convention, not the best choice for
every channel.

Adaptation needs a channel that holds still between the report and the transmission. At 15 dB:

| Doppler, cycles per slot | 0.001 | 0.01 | 0.05 | 0.2 |
|---|---|---|---|---|
| Bits per symbol | 2.75 | 2.47 | 2.37 | 1.44 |

## In real systems

Real links keep several HARQ processes going so as not to wait for each answer, and use turbo or
LDPC codes. Reports of the channel arrive late and are imperfect, so an outer loop nudges the
choice of scheme until the measured block error rate is on target.

## Testing

The tests in `capstone/adaptive/` check that each scheme fills a slot, that every extra bit is
the sum it says it is, that about one block in ten fails at each threshold, that HARQ rescues a
fast scheme and incremental redundancy does better than Chase, that adapting beats each fixed
scheme tried and stays below capacity, that the LDPC codes carry more than the convolutional
one, and that the outer loop brings failures back to the target.

## Assumptions and choices

- Each slot sees one gain (flat block fading), which the receiver knows, as it does the noise.
- The receiver knows whether a block decoded correctly: a perfect checksum, at no cost.
- The sender hears ACK or NACK before the next slot, one block at a time.
- A block is at most four transmissions.

## Not implemented

- Several HARQ processes at once, so that the link does not wait for each answer.
- Turbo or LDPC codes.
- A new scheme for a retransmission.
- Running over the OFDM modem: symbols go straight to a flat channel.

## References

1. 3GPP TS 36.212, *Evolved Universal Terrestrial Radio Access (E-UTRA); Multiplexing and channel coding*.
2. S. Lin, D. J. Costello and M. J. Miller, "Automatic-repeat-request error-control schemes", *IEEE Communications Magazine*, vol. 22, pp. 5–17, 1984. [doi:10.1109/MCOM.1984.1091865](https://doi.org/10.1109/MCOM.1984.1091865)
3. D. Chase, "Code combining — a maximum-likelihood decoding approach for combining an arbitrary number of noisy packets", *IEEE Transactions on Communications*, vol. 33, pp. 385–393, 1985. [doi:10.1109/TCOM.1985.1096314](https://doi.org/10.1109/TCOM.1985.1096314)
4. A. Sampath, P. S. Kumar and J. M. Holtzman, "On setting reverse link target SIR in a CDMA system", *IEEE VTC*, pp. 929–933, 1997. [doi:10.1109/VETEC.1997.600465](https://doi.org/10.1109/VETEC.1997.600465)
