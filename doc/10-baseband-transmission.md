# Stage 10 — Baseband transmission

**Goal:** Turn bits into a waveform that survives a band-limited, noisy line.

**Topics:** line codes, spectrum of a digital signal, pulse shaping, Nyquist criterion, intersymbol interference, raised cosine, matched filter, eye diagram.

**Depends on:** Stages 3, 5, 6 and 8.

## Checklist

- [ ] Draw the common line codes and say what each is good for
- [ ] Find the bandwidth that a pulse-shaped signal needs
- [ ] Explain the matched filter and the SNR it reaches
- [ ] Read an eye diagram

## Line codes

A **line code** gives each bit a voltage pattern [1].

| Code | A 1 is | A 0 is | Point |
|---|---|---|---|
| NRZ | $+1$ for the whole bit | $-1$ | narrowest, but long runs carry no timing |
| RZ | $+1$ then 0 | $-1$ then 0 | timing in every bit, twice the bandwidth |
| Manchester | low then high | high then low | a transition in every bit, no DC; 10 Mbit/s Ethernet |
| AMI | $\pm 1$, alternating | 0 | no DC, and a broken alternation reveals an error |

No DC matters when the line passes through a transformer or a capacitor. Faster links keep NRZ's bandwidth and get transitions from **scrambling** or from a **block code** such as 8b/10b, which sends each byte as a 10-bit word, chosen so that ones and zeros stay balanced over time.

## Pulses and intersymbol interference

A linear modulation sends $s(t) = \sum_k a_k\, g(t - kT)$: one pulse $g$ per symbol. A rectangular $g$ has a sinc spectrum that decays slowly and spills into the neighbours' bands. A band-limited pulse instead lasts longer than $T$, so pulses overlap. They do no harm if the received pulse $p(t)$ is zero at every *other* sampling instant: $p(0) = 1$ and $p(kT) = 0$. That is the **Nyquist criterion**: in frequency, the shifted copies of $P(f)$ add to a constant [2]. Otherwise each sample contains some of its neighbours, which is **intersymbol interference** (ISI).

The narrowest such pulse is a sinc of bandwidth $1/2T$. Its tails decay so slowly that a small timing error adds up to large ISI. The **raised-cosine** pulse trades bandwidth for short tails: with roll-off $0 \le \beta \le 1$ it occupies $(1 + \beta)/2T$ at baseband, and $(1 + \beta)/T$ once moved onto a carrier [1].

## The matched filter

The receiver wants the largest signal-to-noise ratio at the instant it samples. For white noise of two-sided density $N_0/2$, the best linear filter is the pulse reversed in time, $h(t) = g(T_0 - t)$ [3]. At the sample time it correlates the received signal with $g$ and reaches

$$\text{SNR} = \frac{2E}{N_0}$$

where $E$ is the pulse energy. Only the energy counts, not the shape.

A raised cosine is therefore split in two: the transmitter sends a **root-raised-cosine** and the receiver filters with the same. The pair is matched to the pulse and free of ISI together.

## The eye diagram

Draw the received waveform in pieces two symbols long, one on top of another. The result looks like an eye [1]:

| Feature | Tells you |
|---|---|
| height of the opening | margin against noise |
| width of the opening | margin against timing error |
| thickness of the traces at the sample time | ISI and noise |
| slope at the crossings | sensitivity to timing |

A small $\beta$ narrows the eye; a channel with echoes can close it, and then an equaliser is needed, as in the [single-carrier receiver](capstone-receiver.md).

## Worked example

Send 2 Mbit/s with two bits to a symbol and root-raised-cosine pulses, $\beta = 0.35$.

1. Symbol rate: $2/2 = 1$ Msymbol/s, so $T = 1$ µs.
2. Bandwidth on a carrier: $(1 + \beta)/T = 1.35$ MHz. The narrowest possible, with sinc pulses, is 1 MHz.

And the matched filter on a single bit, $\pm g(t)$ with $E/N_0 = 5$: at the sampling instant the SNR is $2E/N_0 = 10$. The decision is wrong when noise outweighs the signal, with probability $Q(\sqrt{10}) \approx 8 \cdot 10^{-4}$, whatever the shape of $g$.

## Exercises

One for each item on the checklist. Try it before opening the solution.

**1.** Write the bits 1011 in AMI and in Manchester code.

<details>
<summary>Solution</summary>

AMI: $+1, 0, -1, +1$. Manchester, in half-bits: low high, high low, low high, low high.

</details>

**2.** A link sends 1 Msymbol/s with root-raised-cosine pulses, $\beta = 0.25$, on a carrier. What bandwidth does it occupy?

<details>
<summary>Solution</summary>

$(1 + \beta)/T = 1.25 \times 10^6$ Hz, or 1.25 MHz.

</details>

**3.** A pulse has $E/N_0 = 10$. What SNR does the matched filter give at the sample time, in dB?

<details>
<summary>Solution</summary>

$2E/N_0 = 20$, or 13 dB.

</details>

**4.** An eye is wide open in height but very narrow in width. What goes wrong first?

<details>
<summary>Solution</summary>

Timing. Noise has plenty of margin, but a small error in the sample instant lands where the eye is closed. A small roll-off does this.

</details>

## Interactive demo

Open the [Stage 10 demo](demos/lab/index.html?path=stage10_baseband/demo.ipynb) to compare line codes and their spectra, and to close an eye with noise and roll-off.

## Implementation

The functions below are in `implementations/stage10_baseband/signals.py`, and the tests are in `tests/test_stage10_baseband.py`.

```python
{{#include ../implementations/stage10_baseband/signals.py}}
```

## References

1. J. G. Proakis and M. Salehi, *Digital Communications*, 5th ed., McGraw-Hill, 2008.
2. H. Nyquist, "Certain topics in telegraph transmission theory", *Transactions of the AIEE*, vol. 47, pp. 617–644, 1928. [doi:10.1109/T-AIEE.1928.5055024](https://doi.org/10.1109/T-AIEE.1928.5055024)
3. D. O. North, "An analysis of the factors which determine signal/noise discrimination in pulsed-carrier systems", *Proceedings of the IEEE*, vol. 51, pp. 1016–1027, 1963 (first issued in 1943). [doi:10.1109/PROC.1963.2383](https://doi.org/10.1109/PROC.1963.2383)
