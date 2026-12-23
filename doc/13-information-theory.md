# Stage 13 — Information theory

**Goal:** Calculate channel capacity.

**Topics:** channel models, mutual information, Shannon channel capacity, capacity of wireless channels, capacity under fading, spectral efficiency, bandwidth and power constraints, channel performance.

**Depends on:** Stages 8, 9, 11 and 12.

## Checklist

- [ ] Compute Shannon capacity of an AWGN channel from bandwidth and SNR
- [ ] Explain spectral efficiency (bits/s/Hz) and the bandwidth–power trade-off
- [ ] Describe how capacity changes under fading (ergodic vs. outage view)
- [ ] Compare capacity with the BER performance from Stage 11
- [ ] Find the capacity of the binary symmetric and erasure channels

## Channels and mutual information

A channel is described by the probability of each output given each input. Two simple ones carry much of coding theory [3]:

- **Binary symmetric channel (BSC):** each bit is flipped with probability $p$. A receiver that decides each bit, then decodes, sees this.
- **Binary erasure channel (BEC):** each bit is lost, and known to be lost, with probability $\varepsilon$. Lost packets look like this.

The **mutual information** $I(X;Y) = H(Y) - H(Y \mid X)$ is how much the output $Y$ tells about the input $X$, with $H$ the entropy of Stage 12. **Capacity** is its largest value over all ways of choosing the input [1, 3]:

$$C_\text{BSC} = 1 - H(p), \qquad C_\text{BEC} = 1 - \varepsilon \quad \text{bits per use}$$

where $H(p) = -p \log_2 p - (1 - p) \log_2 (1 - p)$. A bit known to be missing does less harm than one that is silently wrong. The same definition, applied to a channel with Gaussian noise, gives what follows.

## Capacity of the AWGN channel

The **capacity** $C$ is the highest rate at which information can be sent with an error probability as small as we like, using long enough codes. Above $C$ it cannot be done. For a band-limited Gaussian channel, Shannon showed [1, 2]

$$C = B \log_2\left(1 + \frac{P}{N_0 B}\right) \ \text{bit/s}$$

where $P$ is the received signal power, $N_0$ the noise density and $B$ the bandwidth. Example: $B = 1$ MHz and SNR = 15 (11.8 dB) give $C = 1 \text{ MHz} \times \log_2 16 = 4$ Mbit/s.

## Spectral efficiency and the bandwidth–power trade-off

The **spectral efficiency** $\eta = R/B$ is the rate per hertz. Its limit is $\log_2(1 + \text{SNR})$.

- **Power grows:** $C$ grows only logarithmically. At high SNR, each extra 3 dB buys about 1 bit/s/Hz.
- **Bandwidth grows:** $C$ grows but saturates at $P/(N_0 \ln 2)$, because the noise grows with $B$.

| Regime | SNR | $C$ depends | Scarce resource |
|---|---|---|---|
| power-limited | $\ll 1$ | almost linearly on $P$ | power |
| bandwidth-limited | $\gg 1$ | almost linearly on $B$ | bandwidth |

Writing $P = E_b R$ and $R = \eta B$ gives the smallest usable energy per bit [3]:

$$\frac{E_b}{N_0} \ge \frac{2^\eta - 1}{\eta}$$

As $\eta \to 0$ this tends to $\ln 2$, or **−1.59 dB**: the Shannon limit. No system can communicate reliably below it.

## Capacity under fading

The SNR is now $\gamma = \bar\gamma\, \lvert h \rvert^2$, which varies. What "capacity" means depends on how fast it varies compared with a codeword [4, 5].

**Ergodic capacity (fast fading).** A codeword sees many fading states, so the rate is the average:

$$C = E[B \log_2(1 + \gamma)]$$

By Jensen's inequality this is below the capacity of an AWGN channel with the same average SNR. For Rayleigh fading $C/B = e^{1/\bar\gamma} E_1(1/\bar\gamma)/\ln 2$.

**Outage capacity (slow fading).** A codeword sees one fading state. If the channel is too weak for the chosen rate, the codeword is lost. The **$\varepsilon$-outage capacity** is the rate that fails with probability $\varepsilon$:

$$C_\varepsilon = B \log_2\big(1 + \bar\gamma\, (-\ln(1 - \varepsilon))\big)$$

At $\bar\gamma = 10$ (10 dB), the ergodic capacity is about 2.9 bit/s/Hz, but the 10 % outage capacity is only about 1.0.

**Channel knowledge at the transmitter.** If the transmitter also knows $\gamma$, it can spend more power in good states. The optimum is **water-filling** in time [6]:

$$\frac{P(\gamma)}{\bar P} = \begin{cases} 1/\gamma_0 - 1/\gamma & \gamma \ge \gamma_0 \\ 0 & \text{otherwise} \end{cases}$$

where the cutoff $\gamma_0$ is set by the average power. It helps most at low SNR, where waiting for good states pays, and hardly at all at high SNR. The same formula allocates power over frequencies or over MIMO modes (Stage 17).

## Capacity against Stage 11

Uncoded QPSK carries $\eta = 2$ and needs $E_b/N_0 = 9.6$ dB for BER $10^{-5}$. Capacity says 1.76 dB would do for $\eta = 2$. The **gap** of almost 8 dB is what channel coding is for. The short codes of Stage 14 close part of it; modern long codes with iterative decoding come within about a decibel [4].

In Rayleigh fading the gap is far larger still, about 40 dB for uncoded transmission at that BER, while the ergodic capacity is only a little below the AWGN one. Coding with interleaving and diversity recover much of the difference.

## Worked example

**A telephone line** passes about 3.1 kHz with a 30 dB SNR. In linear units the SNR is 1000, so $C = 3100 \log_2 1001 \approx 30.9$ kbit/s. Voice-band modems stopped at about this rate for that reason.

**Water-filling** over three channels with power gains 10, 1 and 0.1 (noise power 1) and 3 units of power. Each channel gets $\mu - 1/g$, if that is positive, where $\mu$ is the "water level".

1. Try all three: $\mu = (3 + 0.1 + 1 + 10)/3 = 4.7$. That is below the third floor, $1/0.1 = 10$, so the third gets nothing.
2. Try two: $\mu = (3 + 0.1 + 1)/2 = 2.05$, giving powers 1.95 and 1.05.
3. The rate is $\log_2(1 + 10 \cdot 1.95) + \log_2(1 + 1.05) \approx 5.39$ bits.

## Exercises

One for each item on the checklist. Try it before opening the solution.

**1.** Find the capacity of a 200 kHz channel at 20 dB SNR.

<details>
<summary>Solution</summary>

$C = 2 \times 10^5 \cdot \log_2(101) \approx 1.33$ Mbit/s.

</details>

**2.** Find the smallest $E_b/N_0$ for 4 bit/s/Hz, and for 1 bit/s/Hz.

<details>
<summary>Solution</summary>

$(2^4 - 1)/4 = 3.75$, or 5.7 dB. For $\eta = 1$ it is $(2 - 1)/1 = 1$, or 0 dB. Higher spectral efficiency costs more energy per bit.

</details>

**3.** For Rayleigh fading with a mean SNR of 20 dB, compare the AWGN, ergodic and 1 % outage spectral efficiencies.

<details>
<summary>Solution</summary>

AWGN: $\log_2 101 \approx 6.66$. Ergodic: $e^{0.01} E_1(0.01)/\ln 2 \approx 5.88$. 1 % outage: $\log_2(1 + 100 \cdot (-\ln 0.99)) \approx 1.00$ bit/s/Hz.

</details>

**4.** Uncoded BPSK carries 1 bit/s/Hz and needs 9.6 dB for BER $10^{-5}$. How far is it from capacity?

<details>
<summary>Solution</summary>

Capacity allows $\eta = 1$ at 0 dB, so the gap is about 9.6 dB, which is what coding can aim to recover.

</details>

**5.** Find the capacity of a BSC with $p = 0.11$, and of a BEC with $\varepsilon = 0.11$.

<details>
<summary>Solution</summary>

$H(0.11) \approx 0.50$, so the BSC carries 0.50 bit per use. The BEC carries 0.89.

</details>

## Interactive demo

Open the [Stage 13 demo](demos/lab/index.html?path=stage13_information_theory/demo.ipynb) to trade bandwidth against power, compare fading capacities and see water-filling.

## Implementation

The functions below are in `implementations/stage13_information_theory/signals.py`, and the tests are in `tests/test_stage13_information_theory.py`.

```python
{{#include ../implementations/stage13_information_theory/signals.py}}
```

## References

1. C. E. Shannon, "A mathematical theory of communication", *Bell System Technical Journal*, vol. 27, pp. 379–423, 1948. [doi:10.1002/j.1538-7305.1948.tb01338.x](https://doi.org/10.1002/j.1538-7305.1948.tb01338.x)
2. C. E. Shannon, "Communication in the presence of noise", *Proceedings of the IRE*, vol. 37, pp. 10–21, 1949. [doi:10.1109/JRPROC.1949.232969](https://doi.org/10.1109/JRPROC.1949.232969)
3. T. M. Cover and J. A. Thomas, *Elements of Information Theory*, 2nd ed., Wiley, 2006. Chapter 9. [doi:10.1002/047174882X](https://doi.org/10.1002/047174882X)
4. D. Tse and P. Viswanath, *Fundamentals of Wireless Communication*, Cambridge University Press, 2005. Chapter 5. [doi:10.1017/CBO9780511807213](https://doi.org/10.1017/CBO9780511807213)
5. A. Goldsmith, *Wireless Communications*, Cambridge University Press, 2005. Chapter 4. [doi:10.1017/CBO9780511841224](https://doi.org/10.1017/CBO9780511841224)
6. A. J. Goldsmith and P. P. Varaiya, "Capacity of fading channels with channel side information", *IEEE Transactions on Information Theory*, vol. 43, pp. 1986–1992, 1997. [doi:10.1109/18.641562](https://doi.org/10.1109/18.641562)
