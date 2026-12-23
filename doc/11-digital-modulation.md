# Stage 11 — Digital modulation and detection

**Goal:** Calculate BER and transmission performance.

**Topics:** digital modulation, constellations, signal detection, receiver performance, BER, SER, SNR, fading, differential and noncoherent detection, FSK and MSK.

**Depends on:** Stages 7 to 10.

## Checklist

- [ ] Compute symbol error rate for a basic digital modulation over AWGN
- [ ] Convert between SNR, $E_b/N_0$ and BER for that modulation
- [ ] Explain how fading changes BER compared with AWGN
- [ ] Describe maximum-likelihood detection at a high level
- [ ] Choose between coherent, differential and noncoherent detection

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

The BER falls only as 1/SNR instead of exponentially. BER $10^{-3}$ needs about 7 dB over AWGN but 24 dB over Rayleigh fading. Stage 17 recovers much of this with diversity.

## Without a carrier phase

Coherent detection needs the carrier's phase. Two ways avoid estimating it [1]:

- **Differential PSK** puts each bit in the *change* of phase from one symbol to the next. The receiver compares neighbours.
- **Frequency-shift keying (FSK)** sends one of two tones. A noncoherent receiver measures the energy at each and takes the larger.

| Binary scheme | BER over AWGN |
|---|---|
| coherent PSK | $Q\big(\sqrt{2E_b/N_0}\big)$ |
| differential PSK | $\tfrac12 e^{-E_b/N_0}$ |
| coherent FSK | $Q\big(\sqrt{E_b/N_0}\big)$ |
| noncoherent FSK | $\tfrac12 e^{-E_b/2N_0}$ |

Differential PSK loses under 1 dB at low error rates. Orthogonal FSK is 3 dB behind PSK, but with more tones it becomes very energy-efficient at the cost of bandwidth, as the [chirp](capstone-chirp.md) and [weak-signal](capstone-weaksignal.md) capstones exploit.

## Constant envelope: MSK

An efficient power amplifier distorts a signal whose amplitude varies. FSK with **continuous phase** keeps the amplitude constant and the spectrum compact. **Minimum-shift keying (MSK)** uses the closest tone spacing that stays orthogonal, $1/2T$: the phase advances or retreats a quarter turn per bit, and coherent detection performs like BPSK [4]. GSM's **GMSK** first smooths the bit pulses with a Gaussian filter to narrow the spectrum further.

## Coding

Redundancy lowers the $E_b/N_0$ needed for a given error rate. Stage 14 covers the codes, and why they help most under fading.

## Worked example

Find the bit error rate of Gray-labelled 16-QAM at $E_b/N_0 = 10$ dB.

1. In linear units $E_b/N_0 = 10$.
2. A symbol carries 4 bits, so $E_s/N_0 = 40$.
3. $p = 2(1 - \frac14)\,Q\big(\sqrt{3 \cdot 40/15}\big) = 1.5\, Q(2.83) \approx 0.0035$. This is the error rate along one of the two axes.
4. A symbol is right only if both axes are: $\text{SER} = 1 - (1 - p)^2 \approx 0.0070$.
5. With Gray labels nearly every symbol error costs one bit of four: $\text{BER} \approx 0.0018$.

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

**5.** At $E_b/N_0 = 10$ dB, compare differential PSK with noncoherent FSK.

<details>
<summary>Solution</summary>

$\tfrac12 e^{-10} \approx 2.3 \times 10^{-5}$ for differential PSK, and $\tfrac12 e^{-5} \approx 3.4 \times 10^{-3}$ for FSK. Neither needs the carrier phase.

</details>

## Interactive demo

Open the [Stage 11 demo](demos/lab/index.html?path=stage11_digital_modulation/demo.ipynb) to see noisy constellations, BER curves with and without fading, and constant-envelope waveforms.

## Implementation

The functions below are in `implementations/stage11_digital_modulation/signals.py`, and the tests are in `tests/test_stage11_digital_modulation.py`.

```python
{{#include ../implementations/stage11_digital_modulation/signals.py}}
```

## References

1. J. G. Proakis and M. Salehi, *Digital Communications*, 5th ed., McGraw-Hill, 2008.
2. A. Goldsmith, *Wireless Communications*, Cambridge University Press, 2005. Chapters 5, 6 and 8. [doi:10.1017/CBO9780511841224](https://doi.org/10.1017/CBO9780511841224)
3. D. Tse and P. Viswanath, *Fundamentals of Wireless Communication*, Cambridge University Press, 2005. Chapter 3. [doi:10.1017/CBO9780511807213](https://doi.org/10.1017/CBO9780511807213)
4. S. Pasupathy, "Minimum shift keying: a spectrally efficient modulation", *IEEE Communications Magazine*, vol. 17, no. 4, pp. 14–22, 1979. [doi:10.1109/MCOM.1979.1089999](https://doi.org/10.1109/MCOM.1979.1089999)
