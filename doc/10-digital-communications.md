# Stage 10 — Digital communications

**Goal:** Calculate BER and transmission performance.

**Source topics (TE 412 / EE 413):** digital modulation, modulation over fading channels, signal detection, receiver performance, BER, SER, SNR, performance evaluation, channel coding, coding gain, coding under fading.

**Depends on:** Stages 7, 8 and 9.

## Checklist

- [ ] Compute symbol error rate for a basic digital modulation over AWGN
- [ ] Convert between SNR, $E_b/N_0$ and BER for that modulation
- [ ] Explain how fading changes BER compared with AWGN
- [ ] Describe maximum-likelihood detection at a high level
- [ ] Explain coding gain and why coding helps more under fading

## Digital modulation

Bits are grouped, $k = \log_2 M$ at a time, into one of $M$ **symbols**. Each symbol is a point of a **constellation** in the plane of the two carriers cos and sin (in-phase $I$ and quadrature $Q$), written as one complex number [1].

| Scheme | Points | Information in |
|---|---|---|
| BPSK | $\pm 1$ | sign |
| M-PSK | $M$ points on a circle | phase |
| M-QAM | a square grid | amplitude and phase |

**Gray labelling** gives neighbouring points labels that differ in one bit, so the most likely symbol error costs one bit: $\text{BER} \approx \text{SER}/k$.

## Detection

The matched-filter receiver reduces each symbol to one complex number $r = s + n$, with $n$ circular Gaussian of variance $N_0$. The **maximum-likelihood** detector picks the point that makes $r$ most probable. With Gaussian noise that is simply the **nearest** point [1, 2]. In fading, $r = hs + n$: divide by $h$ first (coherent detection with a known channel).

## Error rates over AWGN

With $Q(x)$ the Gaussian tail from Stage 8 [2, 3]:

| Scheme | Symbol error rate |
|---|---|
| BPSK | $Q\big(\sqrt{2E_b/N_0}\big)$ |
| QPSK | $2q - q^2$, $q = Q\big(\sqrt{E_s/N_0}\big)$ |
| M-PSK, $M > 4$ | $\approx 2Q\big(\sqrt{2E_s/N_0} \sin(\pi/M)\big)$ |
| square M-QAM | $1 - (1 - p)^2$, $p = 2(1 - 1/\sqrt{M})\, Q\big(\sqrt{3E_s/((M - 1)N_0)}\big)$ |

## SNR, Es/N0 and Eb/N0

- $E_s$ = energy per symbol, $E_b = E_s/k$ = energy per information bit
- received power $P = E_s/T_s$, noise power $N = N_0 B$
- $\text{SNR} = P/N = (E_s/N_0)/(T_s B) = (E_b/N_0)(R_b/B)$, with $R_b$ the bit rate

With Nyquist pulses $B = 1/T_s$, so $\text{SNR} = E_s/N_0 = k E_b/N_0$. With a rate-$R$ code, $E_s/N_0 = R k E_b/N_0$. Compare schemes at equal $E_b/N_0$, which charges each for the energy per delivered bit.

Worked example: BPSK needs $E_b/N_0 \approx 9.6$ dB for BER $10^{-5}$. QPSK needs the same $E_b/N_0$ and carries twice the rate, so its SNR is 3 dB higher. 16-QAM needs about 4 dB more $E_b/N_0$ for twice the rate again.

## Fading

Over flat Rayleigh fading the instantaneous SNR is random, and errors are dominated by the deep fades. Averaging $Q(\sqrt{2\gamma})$ over an exponential $\gamma$ with mean $\bar\gamma$ gives [2]

$$\text{BER} = \frac12 \left(1 - \sqrt{\frac{\bar\gamma}{1 + \bar\gamma}}\right) \approx \frac{1}{4\bar\gamma}$$

The BER falls only as 1/SNR instead of exponentially. BER $10^{-3}$ needs about 7 dB over AWGN but 24 dB over Rayleigh fading. Stage 12 recovers much of this with diversity.

## Channel coding

A code adds redundancy so that errors can be corrected. **Coding gain** is the reduction in the $E_b/N_0$ needed for a target BER, after paying for the extra bits.

- **Hamming (7,4)** [4]: 4 data bits become 7. The minimum distance is 3, so it corrects any one error per word. The **syndrome** $Hr$ names the wrong position.
- **Convolutional code** with **Viterbi** decoding [5]: each output depends on the last few input bits. The Viterbi algorithm finds the most likely path through the trellis. Using **soft** values rather than hard bit decisions is worth about 2 dB.

Under fading, errors come in bursts while the channel is deep. An **interleaver** spreads the bits of each codeword across different fades. A code of minimum distance $d$ then has to suffer about $d$ bad fades to fail (soft decisions), so BER falls like $1/\bar\gamma^d$ instead of $1/\bar\gamma$: coding provides **diversity**, and its gain is much larger than on AWGN [2].

## Exercises

One for each item on the checklist. Try it before opening the solution.

**1.** Find the symbol error rate of QPSK over AWGN at $E_s/N_0 = 10$ dB.

<details>
<summary>Solution</summary>

$E_s/N_0 = 10$, so $q = Q(\sqrt{10}) \approx 7.8 \times 10^{-4}$ and the SER is $2q - q^2 \approx 1.6 \times 10^{-3}$.

</details>

**2.** 16-QAM with a rate-1/2 code runs at $E_b/N_0 = 10$ dB. Find $E_s/N_0$. With Gray labels, how does BER relate to SER?

<details>
<summary>Solution</summary>

$E_s/N_0 = R k\, E_b/N_0 = 0.5 \cdot 4 \cdot 10 = 20$, or 13 dB. A symbol error usually costs one of the $k = 4$ bits, so BER is about SER/4.

</details>

**3.** Compare BPSK at a mean $E_b/N_0$ of 20 dB over Rayleigh fading with its approximation.

<details>
<summary>Solution</summary>

Exactly, $\tfrac12 (1 - \sqrt{100/101}) \approx 2.5 \times 10^{-3}$, and $1/(4 \bar\gamma) = 2.5 \times 10^{-3}$. Over AWGN the BER at 20 dB would be negligible: deep fades dominate.

</details>

**4.** A QPSK receiver with points $(\pm 1 \pm j)/\sqrt2$ gets $r = 0.3 - 0.9j$. Which point does it choose when $h = 1$, and when $h = j$?

<details>
<summary>Solution</summary>

With $h = 1$ the nearest point is $(1 - j)/\sqrt2$. With $h = j$, first divide: $r/h = -0.9 - 0.3j$, whose nearest point is $(-1 - j)/\sqrt2$.

</details>

**5.** What does the rate of the Hamming (7,4) code cost in $E_b/N_0$ per channel bit, and why can the code still help much more under fading?

<details>
<summary>Solution</summary>

Each data bit's energy is spread over 7/4 channel bits, a cost of $10 \log_{10}(7/4) \approx 2.4$ dB, which error correction has to earn back. With interleaving over independent fades, a codeword fails only if several of its bits fade together, so BER falls with a higher power of $1/\bar\gamma$.

</details>

## Interactive demo

Open the [Stage 10 demo](demos/lab/index.html?path=stage10_digital_comms/demo.ipynb) to see noisy constellations, BER curves with and without fading, and coding gain.

## Implementation

The functions below are in `implementations/stage10_digital_comms/signals.py`, and the tests are in `tests/test_stage10_digital_comms.py`.

```python
{{#include ../implementations/stage10_digital_comms/signals.py}}
```

## References

1. J. G. Proakis and M. Salehi, *Digital Communications*, 5th ed., McGraw-Hill, 2008.
2. A. Goldsmith, *Wireless Communications*, Cambridge University Press, 2005. Chapters 5, 6 and 8. [doi:10.1017/CBO9780511841224](https://doi.org/10.1017/CBO9780511841224)
3. D. Tse and P. Viswanath, *Fundamentals of Wireless Communication*, Cambridge University Press, 2005. Chapter 3. [doi:10.1017/CBO9780511807213](https://doi.org/10.1017/CBO9780511807213)
4. R. W. Hamming, "Error detecting and error correcting codes", *Bell System Technical Journal*, vol. 29, pp. 147–160, 1950. [doi:10.1002/j.1538-7305.1950.tb00463.x](https://doi.org/10.1002/j.1538-7305.1950.tb00463.x)
5. A. J. Viterbi, "Error bounds for convolutional codes and an asymptotically optimum decoding algorithm", *IEEE Transactions on Information Theory*, vol. 13, pp. 260–269, 1967. [doi:10.1109/TIT.1967.1054010](https://doi.org/10.1109/TIT.1967.1054010)
