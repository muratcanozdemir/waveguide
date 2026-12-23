# Stage 9 — Wireless propagation

**Goal:** Model fading and multipath.

**Topics:** electromagnetic and free-space propagation, large-scale path loss, log-distance models, shadowing, multipath, small-scale fading, statistical channel models, Rayleigh and Rician fading, delay spread, Doppler spread, coherence time and bandwidth, flat and frequency-selective fading.

**Depends on:** Stages 3, 4 and 8.

## Checklist

- [ ] Compute free-space path loss and log-distance path loss
- [ ] Explain shadowing and model it as a log-normal random variable
- [ ] Relate delay spread to coherence bandwidth
- [ ] Relate Doppler spread to coherence time
- [ ] Classify a channel as flat or frequency-selective, and as slow or fast fading
- [ ] Describe Rayleigh and Rician fading and when each applies

## Three scales

Received power varies on three scales [1, 2]:

| Effect | Distance over which it changes | Cause |
|---|---|---|
| Path loss | hundreds of metres | spreading of the wave, ground and clutter |
| Shadowing | tens to hundreds of metres | buildings and hills blocking the path |
| Small-scale fading | about half a wavelength | copies of the signal adding with different phases |

## Path loss

In free space the power spreads over a sphere. The **Friis** equation is [3]

$$P_r = P_t G_t G_r \left(\frac{\lambda}{4\pi d}\right)^2, \quad \lambda = c/f$$

so with isotropic antennas the loss is $20 \log_{10}(4\pi d/\lambda)$ dB. It grows by 6 dB when the distance or the frequency doubles. At 2.4 GHz and 1 km it is 100 dB.

Near the ground, reflections and obstacles make power fall faster. The **log-distance** model keeps free space up to a reference distance $d_0$ and then uses a **path-loss exponent** $n$:

$$PL(d) = PL(d_0) + 10 n \log_{10}(d/d_0) \ \text{dB}$$

$n$ is 2 in free space, about 2.7 to 3.5 in urban macrocells and higher through walls [2]. Empirical models such as Hata's fit such curves to measurements by frequency, antenna height and environment [4].

## Shadowing

Two places at the same distance see different obstacles. Measurements show that the deviation in dB is close to Gaussian, so the power ratio is **log-normal** [1]:

$$PL = PL(d) + X_\sigma, \quad X_\sigma \sim N(0, \sigma^2) \text{ in dB}$$ with $\sigma$ typically 4 to 12 dB.

The **outage probability** is the chance that the received power falls below what the receiver needs:

$$P_\text{out} = P(P_r < P_\text{min}) = Q\left(\frac{\bar P_r - P_\text{min}}{\sigma}\right)$$

The difference $\bar P_r - P_\text{min}$ is the **fade margin**. Shadowing is correlated in space; Gudmundson's model uses $e^{-\Delta d/d_c}$ [5].

## Multipath and delay spread

The signal arrives by many paths with delays $\tau_i$ and complex gains $g_i$. The channel is an LTI filter (Stage 4) as long as nothing moves:

$$h(\tau) = \sum_i g_i\, \delta(\tau - \tau_i), \qquad H(f) = \sum_i g_i\, e^{-j2\pi f \tau_i}$$

The **rms delay spread** $\sigma_\tau$ is the power-weighted standard deviation of the delays. Frequencies closer than the **coherence bandwidth** $B_c$ see nearly the same gain [1]:

$$B_c \approx \frac{1}{5\sigma_\tau} \quad \text{(correlation about 0.5)}$$

The factor depends on the correlation level chosen and on the channel, so treat it as an order of magnitude.

## Doppler spread and coherence time

A receiver moving at speed $v$ shifts each path by $f_D \cos\theta$, where $\theta$ is its angle of arrival and $f_D = v f_c/c$. Paths from different angles get different shifts, which spreads a tone over $2f_D$ and makes the channel vary in time. It stays roughly constant for the **coherence time** [1]:

$$T_c \approx \frac{0.423}{f_D}$$

At 30 m/s and 2 GHz, $f_D \approx 200$ Hz and $T_c \approx 2$ ms.

## Classifying a channel

| Compare | Condition | Name | Consequence |
|---|---|---|---|
| signal bandwidth $B$ | $B \ll B_c$ | flat | one complex gain for the whole signal |
| | $B > B_c$ | frequency-selective | inter-symbol interference; needs an equaliser or OFDM |
| symbol time $T_s$ | $T_s \ll T_c$ | slow | channel fixed over many symbols, can be estimated |
| | $T_s > T_c$ | fast | channel changes within a symbol |

The two are independent: delay spread is about frequency, Doppler about time.

## Rayleigh and Rician fading

With many scattered paths and no dominant one, the central limit theorem makes the flat channel gain a complex Gaussian. Its envelope is **Rayleigh** and its power exponential [2]. Deep fades are common: the power is 10 dB below its mean about 10 % of the time, and 20 dB below about 1 % of the time.

With a line-of-sight path, the envelope is **Rician** with factor $K$ = (line-of-sight power)/(scattered power). $K = 0$ is Rayleigh; large $K$ approaches a steady channel. Use Rayleigh for a dense city with the base station out of sight, and Rician for open areas, small cells and satellite links.

Clarke's model adds scattered waves arriving uniformly from all angles [6]. The gain's autocorrelation is then $J_0(2\pi f_D \tau)$, which `fading_process` reproduces.

## Worked example

Budget a 2.4 GHz link over 100 m indoors: 20 dBm sent, unity-gain antennas, exponent $n = 3$, shadowing $\sigma = 8$ dB, receiver needs −90 dBm.

1. Free space to $d_0 = 1$ m: $20\log_{10}(4\pi \cdot 1/0.125) \approx 40$ dB.
2. Log-distance beyond it: $10 \cdot 3 \cdot \log_{10} 100 = 60$ dB, for 100 dB in all.
3. Mean received power: $20 - 100 = -80$ dBm, a fade margin of 10 dB.
4. Outage from shadowing: $Q(10/8) \approx 0.11$. About one place in nine at this distance is not served.

Now the multipath. Two paths of equal power, 200 ns apart, have $\sigma_\tau = 100$ ns and so $B_c \approx 2$ MHz. A 20 MHz Wi-Fi signal is frequency-selective on this channel, which is why Wi-Fi uses [OFDM](capstone-ofdm.md).

## Exercises

One for each item on the checklist. Try it before opening the solution.

**1.** At 900 MHz, find the free-space path loss at 100 m, and the log-distance loss with $n = 3.5$ and $d_0 = 1$ m.

<details>
<summary>Solution</summary>

Free space: $20 \log_{10}(4\pi d f/c) \approx 71.5$ dB. Log-distance: the loss at 1 m is 31.5 dB, plus $10 \cdot 3.5 \cdot \log_{10} 100 = 70$ dB, about 101.5 dB.

</details>

**2.** Shadowing has $\sigma = 8$ dB and the fade margin is 8 dB. What is the outage probability?

<details>
<summary>Solution</summary>

$P_\text{out} = Q(8/8) = Q(1) \approx 0.16$. In dB the received power is Gaussian, so the power ratio is log-normal.

</details>

**3.** A channel has two paths of equal power, 1 µs apart. Find the rms delay spread and the coherence bandwidth.

<details>
<summary>Solution</summary>

The delays are 0.5 µs either side of their mean, so $\sigma_\tau = 0.5$ µs and $B_c \approx 1/(5 \sigma_\tau) = 400$ kHz.

</details>

**4.** Find the maximum Doppler shift and coherence time for 100 km/h at 2 GHz.

<details>
<summary>Solution</summary>

$v = 27.8$ m/s, so $f_D = v f_c/c \approx 185$ Hz and $T_c \approx 0.423/f_D \approx 2.3$ ms.

</details>

**5.** For the channel of the last two exercises, classify a signal with 20 kHz bandwidth and 50 µs symbols, and one with 5 MHz bandwidth and 0.2 µs symbols.

<details>
<summary>Solution</summary>

20 kHz is below the 400 kHz coherence bandwidth and 50 µs is far below 2.3 ms: **flat, slow**. 5 MHz is well above the coherence bandwidth: **frequency-selective, slow**.

</details>

**6.** With Rayleigh fading, how often is the power more than 10 dB below its mean? Which model suits a satellite link in clear view?

<details>
<summary>Solution</summary>

The power is exponential, so the probability is $1 - e^{-0.1} \approx 9.5\,\%$. A clear satellite link has a strong line-of-sight path, so use **Rician** with a large $K$.

</details>

## Interactive demo

Open the [Stage 9 demo](demos/lab/index.html?path=stage09_propagation/demo.ipynb) for a link budget along a drive, a two-path frequency response and a fading trace.

## Implementation

The functions below are in `implementations/stage09_propagation/signals.py`, and the tests are in `tests/test_stage09_propagation.py`.

```python
{{#include ../implementations/stage09_propagation/signals.py}}
```

## References

1. T. S. Rappaport, *Wireless Communications: Principles and Practice*, 2nd ed., Prentice Hall, 2002. Chapters 4 and 5.
2. A. Goldsmith, *Wireless Communications*, Cambridge University Press, 2005. Chapters 2 and 3. [doi:10.1017/CBO9780511841224](https://doi.org/10.1017/CBO9780511841224)
3. H. T. Friis, "A note on a simple transmission formula", *Proceedings of the IRE*, vol. 34, pp. 254–256, 1946. [doi:10.1109/JRPROC.1946.234568](https://doi.org/10.1109/JRPROC.1946.234568)
4. M. Hata, "Empirical formula for propagation loss in land mobile radio services", *IEEE Transactions on Vehicular Technology*, vol. 29, pp. 317–325, 1980. [doi:10.1109/T-VT.1980.23859](https://doi.org/10.1109/T-VT.1980.23859)
5. M. Gudmundson, "Correlation model for shadow fading in mobile radio systems", *Electronics Letters*, vol. 27, pp. 2145–2146, 1991. [doi:10.1049/el:19911328](https://doi.org/10.1049/el:19911328)
6. R. H. Clarke, "A statistical theory of mobile-radio reception", *Bell System Technical Journal*, vol. 47, pp. 957–1000, 1968. [doi:10.1002/j.1538-7305.1968.tb00069.x](https://doi.org/10.1002/j.1538-7305.1968.tb00069.x)
