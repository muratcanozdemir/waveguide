# Capstone: MIMO-OFDM

The [OFDM modem](capstone-ofdm.md) with several antennas. Each subcarrier sees a flat channel,
so on each one the antennas form the small matrix $H$ of Stage 17, and everything that chapter
says about $y = Hx + n$ applies directly [1]. This is the arrangement of Wi-Fi since 802.11n,
and of LTE and NR.

Extra antennas can be spent on **reliability** (receive combining, Alamouti's code) or on
**rate** (a separate stream from each antenna), and this capstone measures both.

## Try it

Send one picture twice: over one antenna each end, and over more. Each few rows of the picture
travel as a packet with its own fade, so bad luck shows as damaged stripes. Python is downloaded when you
first touch the demo, so the first run takes a while.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="mimo">
<form>
<label>Compare 1 antenna with <select name="arrangement"><option value="alamouti" selected>Alamouti's code, 2 send, 1 receives</option><option value="receive">1 sends, 2 receive</option><option value="alamouti2">Alamouti's code, 2 send, 2 receive</option><option value="mmse">2 streams at once, MMSE</option><option value="zf">2 streams at once, zero forcing</option></select></label>
<label>Signal to noise, E<sub>b</sub>/N<sub>0</sub> <input type="range" name="ebn0_db" min="0" max="30" value="8"> <output></output> dB</label>
<label>Modulation <select name="bits_per_symbol"><option value="2" selected>QPSK</option><option value="4">16-QAM</option><option value="6">64-QAM</option></select></label>
<label><input type="checkbox" name="coded" checked> Error correction</label>
<label>Channel number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
                        ┌─▶ IFFT, prefix ─▶ antenna 1 ─╲      ╱─▶ antenna 1 ─▶ FFT ─┐
 bits ─▶ code ─▶ QAM ───┤                                paths                        ├─▶ per subcarrier:
          antenna mapping └─▶ IFFT, prefix ─▶ antenna 2 ─╱      ╲─▶ antenna 2 ─▶ FFT ─┘    estimate H, separate
                                                                                                  │
                                                             bits ◀─ Viterbi ◀─ soft bits ◀───────┘
```

| Package | Role | Background |
|---|---|---|
| `mimo` | antenna mapping, training, channel estimate, detectors | [Diversity and MIMO](17-mimo-and-cellular.md) |
| `ofdm` | subcarriers, coding, soft bits, the channel fit | [the OFDM modem](capstone-ofdm.md) |
| `channel` | the paths between each pair of antennas, and noise | [Wireless propagation](09-wireless-propagation.md) |

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m mimo
```

The tables below came from `--frames 1000`.

## Sending

The antennas share the transmit power, so adding one does not add energy.

```python
{{#include ../capstone/mimo/modem.py:transmit}}
```

## Training

The receiver needs the channel from every transmit antenna to every receive antenna. All
antennas train at the same time, each with its symbols signed by its own **Walsh code**
(Stage 17). Correlating with one code keeps that antenna's part and cancels the rest [2]:

```python
{{#include ../capstone/mimo/modem.py:estimate}}
```

The noise power, which the detectors need, is read from the 12 subcarriers that nothing is sent on.

## Separating

```python
{{#include ../capstone/mimo/modem.py:separate}}
```

- **Alamouti** turns two antennas into one stream that fades only when both do [3].
- **Zero forcing** inverts $H$. It removes the other streams completely and amplifies noise when
  $H$ is nearly singular.
- **MMSE** weighs the interference against the noise, and lets some interference through when
  that costs less [4].

## The simulated paths

```python
{{#include ../capstone/mimo/experiments.py:through}}
```

## What it does

With the channel given to the receiver, each arrangement lands on the error rate that theory
predicts for it: uncoded QPSK at 10 dB.

| Arrangement | Measured BER | Theory | Behaves as |
|---|---|---|---|
| 1×1 | 2.2e-2 | 2.3e-2 | one Rayleigh branch |
| 1×2, combining | 1.8e-3 | 1.6e-3 | 2-branch MRC |
| 2×1 Alamouti | 5.3e-3 | 5.5e-3 | 2-branch MRC, 3 dB down |
| 2×2 Alamouti | 1.0e-4 | 1.1e-4 | 4-branch MRC, 3 dB down |
| 2×2 streams, ZF | 2.3e-2 | 2.3e-2 | one branch, twice the rate |
| 2×4 streams, ZF | 1.4e-4 | 1.2e-4 | 3-branch MRC, twice the rate |

Zero forcing with $N_r$ receive antennas and $N_t$ streams has diversity order
$N_r - N_t + 1$: each extra stream uses up one antenna's worth [5].

**The same rate, spent two ways.** Four bits per symbol time as one stream of 16-QAM or two of
QPSK, coded, with the channel estimated. BER:

| $E_b/N_0$ | 1×2 16-QAM | 2×2 Alamouti 16-QAM | 2×2 QPSK, ZF | 2×2 QPSK, MMSE |
|---|---|---|---|---|
| 4 dB | 4.2e-2 | 2.5e-2 | 7.2e-2 | 2.6e-2 |
| 8 dB | 2.2e-3 | 2.7e-4 | 5.6e-3 | 1.8e-3 |
| 12 dB | 2.9e-5 | none seen | 1.6e-4 | 2.9e-5 |

With two antennas at each end, Alamouti's code wins at this rate, and MMSE is well ahead of
zero forcing.

**Rate.** As many streams as antennas, coded 16-QAM with MMSE, at 25 dB SNR:

| Antennas | Bits per symbol time sent | Frames lost | Delivered | Capacity |
|---|---|---|---|---|
| 1×1 | 2 | none seen | 2.0 | 7.5 |
| 2×2 | 4 | 0.02 | 3.9 | 14.5 |
| 4×4 | 8 | 0.18 | 6.5 | 28.4 |

The delivered rate grows with the antennas and no extra power or bandwidth. It needs signal:
at 20 dB the 4×4 link loses most frames and delivers less than the 2×2, because this short code
is far from capacity.

## In real systems

What antennas buy depends on the paths differing, so their spacing and placing matter. Real systems
estimate the channel from pilots, search for the likeliest symbols rather than only inverting $H$,
and precode at the transmitter when it knows the channel.

## Testing

The tests in `capstone/mimo/` recover clean frames and the true channel in every arrangement,
check the transmit power, compare six arrangements with theory, check the diversity slope, and
check the orderings above.

## Assumptions and choices

- Timing and carrier frequency are known: [capstone 1](capstone-ofdm.md) finds them.
- Antennas fade independently, which needs about half a wavelength between them in rich
  scattering.
- The channel holds still for a frame.
- There are no pilot subcarriers: with no carrier offset there is no phase to track.

## Not implemented

- Maximum-likelihood or successive-cancellation detection.
- Precoding, which needs the channel at the transmitter.
- Space-time codes for more than two antennas.
- Synchronisation across several antennas.

## References

1. G. L. Stüber, J. R. Barry, S. W. McLaughlin, Y. Li, M. A. Ingram and T. G. Pratt, "Broadband MIMO-OFDM wireless communications", *Proceedings of the IEEE*, vol. 92, pp. 271–294, 2004. [doi:10.1109/JPROC.2003.821912](https://doi.org/10.1109/JPROC.2003.821912)
2. Y. Li, N. Seshadri and S. Ariyavisitakul, "Channel estimation for OFDM systems with transmitter diversity in mobile wireless channels", *IEEE Journal on Selected Areas in Communications*, vol. 17, pp. 461–471, 1999. [doi:10.1109/49.753731](https://doi.org/10.1109/49.753731)
3. S. M. Alamouti, "A simple transmit diversity technique for wireless communications", *IEEE Journal on Selected Areas in Communications*, vol. 16, pp. 1451–1458, 1998. [doi:10.1109/49.730453](https://doi.org/10.1109/49.730453)
4. D. Tse and P. Viswanath, *Fundamentals of Wireless Communication*, Cambridge University Press, 2005. Chapter 8. [doi:10.1017/CBO9780511807213](https://doi.org/10.1017/CBO9780511807213)
5. J. H. Winters, J. Salz and R. D. Gitlin, "The impact of antenna diversity on the capacity of wireless communication systems", *IEEE Transactions on Communications*, vol. 42, pp. 1740–1751, 1994. [doi:10.1109/TCOMM.1994.582882](https://doi.org/10.1109/TCOMM.1994.582882)
