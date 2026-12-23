# Stage 17 — Diversity, MIMO and cellular systems

**Goal:** Understand modern wireless architectures.

**Topics:** diversity (time, frequency, spatial), selection combining, maximal ratio combining (MRC), multiple-antenna systems, MIMO, spatial multiplexing, space-time coding, multiple-access techniques (FDMA, TDMA, CDMA), resource allocation, cellular architecture, frequency reuse, channel assignment, handoff, inter-cell interference, system capacity.

**Depends on:** Stages 9, 11 and 13.

## Checklist

- [ ] Compare selection combining and MRC, and state the SNR gain of each
- [ ] Explain how diversity reduces the effect of fading
- [ ] Describe spatial multiplexing and space-time coding at a high level
- [ ] Compare FDMA, TDMA and CDMA
- [ ] Compute frequency-reuse distance and co-channel interference for a simple hexagonal layout
- [ ] Explain handoff and inter-cell interference

## Implementation language

- **Python:** diversity, MRC and selection combining, MIMO and space-time coding, multiple-access capacity, frequency reuse, and interference calculations.
- **Elixir (Livebook):** scheduling demos, by generation:
  - **3G (HSDPA):** a Node-B packet scheduler, comparing round-robin and proportional-fair scheduling.
  - **4G (LTE):** downlink resource-block scheduling over a subframe grid.
  - **5G (NR):** resource allocation with numerology and multi-user scheduling.

  Each demo simulates users as concurrent processes, which all prepare their reports at once, so the scheduler's per-user state and time slots are explicit.

## Diversity

A single Rayleigh channel is often in a deep fade (Stage 9). **Diversity** sends or receives the same data over several branches that fade independently, so that all are rarely bad at once [1, 2]:

| Kind | Branches | Independent when separated by more than |
|---|---|---|
| Time | repetitions or coded bits over time | the coherence time |
| Frequency | subbands | the coherence bandwidth |
| Spatial | antennas | about half a wavelength (rich scattering) |

With $L$ receive branches of SNR $\gamma_i$ [3]:

| Combining | Output SNR | Mean gain in Rayleigh fading | Needs |
|---|---|---|---|
| Selection (SC) | $\max \gamma_i$ | $1 + \tfrac12 + \dots + 1/L$ | the strongest branch |
| Equal gain (EGC) | $\big(\sum \sqrt{\gamma_i}\big)^2/L$ | $1 + (L - 1)\pi/4$ | branch phases |
| Maximal ratio (MRC) | $\sum \gamma_i$ | $L$ | branch phases and amplitudes |

MRC weights each branch by the conjugate of its channel gain and gives the highest possible output SNR. With $L = 4$ its mean gain is 4 (6 dB), against 2.08 (3.2 dB) for selection.

The larger effect is on the **slope**. The outage probability of SC is $(1 - e^{-\gamma_0/\bar\gamma})^L \approx (\gamma_0/\bar\gamma)^L$, and the BER with MRC falls as $1/\bar\gamma^L$. The exponent $L$ is the **diversity order**. Array gain shifts a curve sideways; diversity order makes it steeper.

## MIMO

With $N_t$ transmit and $N_r$ receive antennas the channel is a matrix, $y = Hx + n$. Extra antennas can be used in two ways.

**Space-time coding** spends them on reliability, without the transmitter knowing $H$. **Alamouti's scheme** [4] sends two symbols over two antennas and two symbol times:

| | time 1 | time 2 |
|---|---|---|
| antenna 1 | $s_1$ | $-s_2^*$ |
| antenna 2 | $s_2$ | $s_1^*$ |

The two columns are orthogonal, so simple linear combining separates $s_1$ and $s_2$, each with gain $\lvert h_1 \rvert^2 + \lvert h_2 \rvert^2$. It has the diversity order of two-branch MRC, but 3 dB less SNR because the power is split between the antennas. Orthogonal designs extend it to more antennas, at a rate below one symbol per use [5].

**Spatial multiplexing** spends them on rate: send a different stream on each antenna and separate them at the receiver, for instance by **zero forcing** (the pseudo-inverse of $H$), which amplifies noise when $H$ is nearly singular. With rich scattering the capacity [6, 7]

$$C = \log_2 \det\left(I + \frac{\text{SNR}}{N_t} H H^{H}\right) \ \text{bit/s/Hz}$$

grows about **linearly** in $\min(N_t, N_r)$ at high SNR, without more power or bandwidth. An antenna system cannot have all of the diversity and all of the multiplexing gain at once [8].

## Multiple access

| | Users separated by | Characteristic |
|---|---|---|
| FDMA | frequency band | guard bands; first-generation cellular |
| TDMA | time slot | guard times and synchronisation; GSM |
| CDMA | spreading code | all use the whole band at once; 3G |

**Walsh codes** are orthogonal: correlating the sum of all users with one code removes the others exactly, as long as the users are synchronised and there is no multipath. On a real uplink the codes are not orthogonal on arrival, and each user sees the others as noise. Then **power control** is essential, or a near user drowns a far one (the near–far problem) [1].

For equal users with ideal coding, FDMA or TDMA (each using its full power budget in its share) reaches the sum rate $\log_2(1 + K \cdot \text{SNR})$. CDMA that treats other users as noise saturates near $\log_2 e \approx 1.44$ bit/s/Hz. Joint decoding would recover the difference [2].

**Resource allocation** then decides who gets how much. LTE and NR use **OFDMA**: users share a grid of frequency blocks and time slots, and the scheduler fills it (below).

## Cellular systems

**Frequency reuse.** The area is divided into hexagonal cells, each served by a base station, and the spectrum into $N$ groups, one per cell of a **cluster** [9]. Hexagons tile with cluster sizes

$$N = i^2 + ij + j^2 = 1, 3, 4, 7, 9, 12, \dots$$

and the nearest co-channel cells are a **reuse distance** $D = R\sqrt{3N}$ apart, for cell radius $R$.

**Co-channel interference.** With six first-tier interferers at distance about $D$ and path-loss exponent $n$,

$$\text{SIR} \approx \frac{(D/R)^n}{6} = \frac{(\sqrt{3N})^n}{6}$$

For $N = 7$ and $n = 4$ this is 73.5, or 18.7 dB. The exact geometry at a cell corner, in `downlink_sir_db`, gives a little less. A larger $N$ lowers interference but leaves each cell $1/N$ of the spectrum. CDMA, LTE and NR reuse every frequency in every cell ($N = 1$) and manage **inter-cell interference** by spreading, coding, power control and coordination between cells.

**Channel assignment.** **Fixed** assignment gives each cell its own group. **Dynamic** assignment picks a channel, when a call arrives, that no neighbour is using. Some channels may be held back for handoffs, since dropping a call is worse than refusing one.

**Handoff.** A moving terminal is passed to a new base station when that one is stronger. Without a margin, shadowing makes the choice flip back and forth (**ping-pong**). A **hysteresis** margin, often with a minimum time, prevents it, at the price of a later handoff. CDMA also allows **soft handoff**, connected to two stations at once.

**System capacity.** With $S$ channels per cell, offered traffic $A$ (in erlangs) is blocked with the **Erlang B** probability. A large pool blocks less than two small ones with the same channels per user (**trunking efficiency**). Capacity per area grows by making cells smaller, since the same spectrum is then reused more often [9].

## Scheduling: 3G, 4G, 5G

A scheduler chooses, slot by slot, which user to serve using each user's reported channel quality.

| Policy | Serve the user with the largest | Effect |
|---|---|---|
| Round robin | (take turns) | equal airtime, ignores the channel |
| Max rate | rate $r_i$ now | highest cell throughput, starves weak users |
| Proportional fair | $r_i$ / average throughput $\bar R_i$ | serves each user near its own peaks |

Proportional fairness maximises $\sum \log \bar R_i$ [10]; CDMA/HDR, the data system of the CDMA2000 family, was designed around it [11]. Serving whoever is at a peak turns fading into a gain: **multi-user diversity** [2]. Fairness is measured by **Jain's index** $\big(\sum x_i\big)^2/\big(n \sum x_i^2\big)$ [12].

With users at mean SNRs of 0, 5, 10 and 20 dB, the simulations below give:

| Policy | HSDPA cell | HSDPA fairness | LTE cell | LTE fairness |
|---|---|---|---|---|
| Round robin | 6.1 Mbit/s | 0.65 | 15.2 Mbit/s | 0.59 |
| Max rate | 13.4 Mbit/s | 0.30 | 36.6 Mbit/s | 0.28 |
| Proportional fair | 8.8 Mbit/s | 0.71 | 23.3 Mbit/s | 0.65 |

- **3G HSDPA** shares one high-speed channel in 2 ms intervals, scheduled in the base station (Node-B) [13]. The channel is up to 15 spreading codes, so users can be separated by code as well as by time: a terminal that can receive only 5 or 10 of them leaves the rest to others. The table above is for terminals that take all 15.
- **4G LTE** schedules 180 kHz resource blocks every 1 ms subframe, so users can be matched to good frequencies as well as good times [14].
- **5G NR** adds a choice of **numerology** $\mu$: subcarrier spacing $15 \cdot 2^\mu$ kHz and slot length $1/2^\mu$ ms [15, 16]. Shorter slots cut waiting time. In the demo, small URLLC packets wait on average 1.6 ms at $\mu = 0$ and 0.35 ms at $\mu = 2$, while broadband throughput falls a little, partly because 20 MHz then holds fewer subcarriers in total [17]. These means cover delivered packets only, so read them together with the number still queued, which grows when a user's channel is too weak for its traffic.

These are teaching models: rates come from a capacity formula with a fixed gap, and control signalling, retransmissions, interference and reporting delay are left out.

## Worked example

**Combining.** Two antennas see SNRs of 10 and 3 (linear). Selection takes 10. Equal gain gives $(\sqrt{10} + \sqrt{3})^2/2 \approx 11.98$. MRC gives $10 + 3 = 13$.

**Alamouti by hand.** Let $h_1 = 1$, $h_2 = j$, $s_1 = 1$ and $s_2 = -1$, without noise.

1. In time 1 the receiver gets $r_1 = h_1 s_1 + h_2 s_2 = 1 - j$.
2. In time 2 it gets $r_2 = -h_1 s_2^* + h_2 s_1^* = 1 + j$.
3. It combines: $h_1^* r_1 + h_2 r_2^* = (1 - j) + j(1 - j) = 2$.
4. And: $h_2^* r_1 - h_1 r_2^* = -j(1 - j) - (1 - j) = -2$.

The results are $s_1$ and $s_2$, each times $\lvert h_1 \rvert^2 + \lvert h_2 \rvert^2 = 2$. Neither symbol leaks into the other.

## Exercises

One for each item on the checklist. Try it before opening the solution.

**1.** Two branches have SNRs of 4 and 9 (linear). Find the output SNR of selection, equal gain and maximal ratio combining, and the mean gains of SC and MRC in Rayleigh fading.

<details>
<summary>Solution</summary>

SC: 9. EGC: $(2 + 3)^2/2 = 12.5$. MRC: $4 + 9 = 13$. The mean gains for $L = 2$ are $1 + 1/2 = 1.5$ for SC and 2 for MRC.

</details>

**2.** With selection combining, how likely is the output to be 10 dB below the mean branch SNR for 1, 2 and 4 branches?

<details>
<summary>Solution</summary>

$(1 - e^{-0.1})^L$ gives about 0.095, 0.0091 and $8.2 \times 10^{-5}$. Each extra branch makes a deep fade roughly ten times rarer at this level.

</details>

**3.** What gain does Alamouti decoding give each symbol when $h_1 = 1$ and $h_2 = j$? At high SNR, what does a 4×4 spatial-multiplexing link gain from 3 dB more power, compared with a single antenna pair?

<details>
<summary>Solution</summary>

The gain is $\lvert h_1 \rvert^2 + \lvert h_2 \rvert^2 = 2$. The 4×4 link gains about 4 bit/s/Hz and the single pair about 1.

</details>

**4.** Ten users each have 0 dB SNR. Compare the sum rate of orthogonal access with CDMA that treats other users as noise.

<details>
<summary>Solution</summary>

Orthogonal: $\log_2(1 + 10) \approx 3.46$ bit/s/Hz. CDMA: $10 \log_2(1 + 1/10) \approx 1.37$ bit/s/Hz.

</details>

**5.** For $i = 2$, $j = 1$ and cell radius 1 km, find the cluster size, the reuse distance and the approximate SIR with $n = 4$. Compare with $N = 3$.

<details>
<summary>Solution</summary>

$N = 4 + 2 + 1 = 7$, $D = \sqrt{21} \approx 4.6$ km and SIR $\approx 441/6 = 73.5$, or 18.7 dB. With $N = 3$, $D = 3$ km and SIR $\approx 81/6 = 13.5$, or 11.3 dB: more spectrum per cell, more interference.

</details>

**6.** A terminal receives −70, −74, −76, −75, −80 dBm from station A and −75, −72, −73, −76, −72 dBm from station B. Count the handoffs with no hysteresis and with 3 dB.

<details>
<summary>Solution</summary>

Without hysteresis the server is A, B, B, A, B: three handoffs. With 3 dB, B must be more than 3 dB stronger, which happens only at the last sample: one handoff.

</details>

## Interactive demo

Open the [Stage 17 demo](demos/lab/index.html?path=stage17_mimo_cellular/demo.ipynb) for diversity, MIMO, multiple access, frequency reuse and handoff.

The schedulers are Elixir Livebooks:

- [3G HSDPA](https://livebook.dev/run?url=https%3A%2F%2Fraw.githubusercontent.com%2Fmuratcanozdemir%2Fwaveguide%2Fmain%2Fimplementations%2Fstage17_mimo_cellular%2Fhsdpa.livemd)
- [4G LTE](https://livebook.dev/run?url=https%3A%2F%2Fraw.githubusercontent.com%2Fmuratcanozdemir%2Fwaveguide%2Fmain%2Fimplementations%2Fstage17_mimo_cellular%2Flte.livemd)
- [5G NR](https://livebook.dev/run?url=https%3A%2F%2Fraw.githubusercontent.com%2Fmuratcanozdemir%2Fwaveguide%2Fmain%2Fimplementations%2Fstage17_mimo_cellular%2Fnr.livemd)

These links open the Livebook in your own Livebook installation.

## Implementation

The Python functions are in `implementations/stage17_mimo_cellular/signals.py`, and the tests are in `tests/test_stage17_mimo_cellular.py`.

```python
{{#include ../implementations/stage17_mimo_cellular/signals.py}}
```

The Elixir schedulers are in `implementations/stage17_mimo_cellular/elixir/`, tested with `mix test`.

### 3G: HSDPA

```elixir
{{#include ../implementations/stage17_mimo_cellular/elixir/lib/hsdpa.ex}}
```

### 4G: LTE

```elixir
{{#include ../implementations/stage17_mimo_cellular/elixir/lib/lte.ex}}
```

### 5G: NR

```elixir
{{#include ../implementations/stage17_mimo_cellular/elixir/lib/nr.ex}}
```

## References

1. A. Goldsmith, *Wireless Communications*, Cambridge University Press, 2005. Chapters 7, 10, 14 and 15. [doi:10.1017/CBO9780511841224](https://doi.org/10.1017/CBO9780511841224)
2. D. Tse and P. Viswanath, *Fundamentals of Wireless Communication*, Cambridge University Press, 2005. Chapters 3, 6 and 7. [doi:10.1017/CBO9780511807213](https://doi.org/10.1017/CBO9780511807213)
3. D. G. Brennan, "Linear diversity combining techniques", *Proceedings of the IRE*, vol. 47, pp. 1075–1102, 1959. [doi:10.1109/JRPROC.1959.287136](https://doi.org/10.1109/JRPROC.1959.287136)
4. S. M. Alamouti, "A simple transmit diversity technique for wireless communications", *IEEE Journal on Selected Areas in Communications*, vol. 16, pp. 1451–1458, 1998. [doi:10.1109/49.730453](https://doi.org/10.1109/49.730453)
5. V. Tarokh, H. Jafarkhani and A. R. Calderbank, "Space-time block codes from orthogonal designs", *IEEE Transactions on Information Theory*, vol. 45, pp. 1456–1467, 1999. [doi:10.1109/18.771146](https://doi.org/10.1109/18.771146)
6. E. Telatar, "Capacity of multi-antenna Gaussian channels", *European Transactions on Telecommunications*, vol. 10, pp. 585–595, 1999. [doi:10.1002/ett.4460100604](https://doi.org/10.1002/ett.4460100604)
7. G. J. Foschini and M. J. Gans, "On limits of wireless communications in a fading environment when using multiple antennas", *Wireless Personal Communications*, vol. 6, pp. 311–335, 1998. [doi:10.1023/A:1008889222784](https://doi.org/10.1023/A:1008889222784)
8. L. Zheng and D. N. C. Tse, "Diversity and multiplexing: a fundamental tradeoff in multiple-antenna channels", *IEEE Transactions on Information Theory*, vol. 49, pp. 1073–1096, 2003. [doi:10.1109/TIT.2003.810646](https://doi.org/10.1109/TIT.2003.810646)
9. V. H. Mac Donald, "Advanced mobile phone service: the cellular concept", *Bell System Technical Journal*, vol. 58, pp. 15–41, 1979. [doi:10.1002/j.1538-7305.1979.tb02209.x](https://doi.org/10.1002/j.1538-7305.1979.tb02209.x)
10. F. P. Kelly, A. K. Maulloo and D. K. H. Tan, "Rate control for communication networks: shadow prices, proportional fairness and stability", *Journal of the Operational Research Society*, vol. 49, pp. 237–252, 1998. [doi:10.1057/palgrave.jors.2600523](https://doi.org/10.1057/palgrave.jors.2600523)
11. A. Jalali, R. Padovani and R. Pankaj, "Data throughput of CDMA-HDR a high efficiency-high data rate personal communication wireless system", *IEEE VTC 2000-Spring*, pp. 1854–1858, 2000. [doi:10.1109/VETECS.2000.851593](https://doi.org/10.1109/VETECS.2000.851593)
12. R. Jain, D. Chiu and W. Hawe, "A quantitative measure of fairness and discrimination for resource allocation in shared computer systems", DEC Research Report TR-301, 1984. [arXiv:cs/9809099](https://arxiv.org/abs/cs/9809099)
13. 3GPP TS 25.214, *Physical layer procedures (FDD)*.
14. 3GPP TS 36.213, *Evolved Universal Terrestrial Radio Access (E-UTRA); Physical layer procedures*.
15. 3GPP TS 38.211, *NR; Physical channels and modulation*.
16. 3GPP TS 38.214, *NR; Physical layer procedures for data*.
17. 3GPP TS 38.101-1, *NR; User Equipment radio transmission and reception; Part 1: Range 1 Standalone*.
