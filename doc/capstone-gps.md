# Capstone: GPS acquisition

The first thing a GPS receiver does: find which satellites are overhead. Each arrives about
20 dB below the noise, all on the same frequency at the same time. It joins the correlation of
Stage 4 to the spectra of Stage 3, the sampling of Stage 6 and the noise of Stage 8. Everything
here is simulated, so no antenna is needed.

## Try it

Make a sky, search it, and weaken the signals until satellites are missed. Then listen longer.
Python is downloaded when you first touch the demo, so the first run takes a while. The longest
settings take several seconds in a browser.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="gps">
<form>
<label>Satellites in the sky <input type="range" name="count" min="0" max="8" value="5"> <output></output></label>
<label>Strength, C/N0 <input type="range" name="cn0" min="35" max="50" value="42"> <output></output> dB-Hz</label>
<label>Add with phase <select name="coherent"><option value="1" selected>1 ms</option><option value="5">5 ms</option><option value="10">10 ms</option></select></label>
<label>Then add as powers <select name="looks"><option value="1">once</option><option value="5">5 times</option><option value="10" selected>10 times</option></select></label>
<label>Draw satellite <input type="number" name="show" min="0" max="32" value="0" style="width: 5em"> (0: the clearest)</label>
<label>One satellite stronger by <input type="range" name="louder" min="0" max="24" value="0"> <output></output> dB</label>
<label><input type="checkbox" name="cancel" checked> Take out what is found and search again</label>
<label>Sky number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
<span class="demo-presets">Try:
<button type="button" data-preset='{"cn0": 38, "looks": 1}'>Weak sky, 1 ms</button>
<button type="button" data-preset='{"cn0": 38}'>Weak sky, 10 ms</button>
<button type="button" data-preset='{"count": 0}'>Empty sky</button>
</span>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
 samples ─▶ remove a Doppler shift ─▶ add milliseconds ─▶ FFT ─▶ × conj FFT of one code ─▶ IFFT
                    ▲                                                                     │
                    └──── next shift ──── strongest cell against threshold ◀── add powers ◀┘
```

| Package | Role | Background |
|---|---|---|
| `gps` | the codes, the simulated antenna and the search | [LTI systems](04-lti-systems.md), [Fourier transform](03-fourier-transform.md), [Sampling](06-sampling.md), [Probability and random processes](08-probability-and-random-processes.md) |

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m gps
```

The first table below is its output.

## One code per satellite

Every satellite sends on the same carrier, 1575.42 MHz, and each multiplies its message by its
own sequence of 1023 **chips**, repeating every millisecond. These are **Gold codes** [1]: two
shift registers, added together in a combination that is different for each satellite [2].

```python
{{#include ../capstone/gps/acquisition.py:code}}
```

A code correlates with itself to 1023 at one delay and to −65, −1 or 63 at every other, and
with another satellite's code only to those three values. So correlating with one code picks
out one satellite, and says when its code started.

## What the antenna delivers

```python
{{#include ../capstone/gps/acquisition.py:antenna}}
```

At a carrier to noise density of 42 dB-Hz, sampled at 2.046 MHz, a satellite is 21 dB weaker
than the noise. Correlating over one millisecond gains $10 \log_{10} 2046 = 33$ dB.

## The search

The receiver does not know the delay, and the satellite's motion shifts its frequency by up to
5 kHz. It has to try every pair. A circular correlation is a multiplication of spectra, so one
FFT and its inverse try all 2046 delays at once [3], [4]:

```python
{{#include ../capstone/gps/acquisition.py:acquire}}
```

Weaker satellites need a longer look:

- **Coherently**, adding milliseconds with their phase. It gains the most, but needs the
  frequency to within a finer step, so more shifts to try, and the message's bits, which last
  20 ms, can flip the sign part way and cancel the sum.
- **Non-coherently**, adding the powers. Flips and phase no longer matter, but noise adds too.

A satellite is declared when its strongest cell is above what noise alone would reach in one
search out of a hundred. A sum of $N$ powers of noise has a gamma distribution, which gives the
threshold exactly for one cell, and the number of cells does the rest.

## What it does

Fraction of satellites found at the right place, with four in the sky, and in brackets the
fraction of the 28 absent ones reported:

| C/N0, dB-Hz | 1 ms | 1 ms × 10 | 10 ms | 5 ms × 2 |
|---|---|---|---|---|
| 35 | 0.00 (0.01) | 0.71 (0.01) | 0.83 (0.01) | 0.90 (0.01) |
| 38 | 0.04 (0.01) | 1.00 (0.01) | 0.90 (0.01) | 1.00 (0.01) |
| 41 | 0.28 (0.01) | 1.00 (0.01) | 0.89 (0.01) | 1.00 (0.01) |
| 44 | 0.87 (0.01) | 1.00 (0.01) | 0.89 (0.05) | 1.00 (0.04) |
| 47 | 1.00 (0.01) | 1.00 (0.06) | 0.89 (0.01) | 1.00 (0.02) |
| 50 | 1.00 (0.02) | 1.00 (0.00) | 0.89 (0.00) | 1.00 (0.00) |

A single 10 ms sum stops near 0.9 however strong the signal: those are the satellites whose bit
flipped near the middle.

The codes' low cross-correlation holds when two satellites have the same Doppler shift. When
they differ, a strong satellite shows up under other codes about 19 dB down, and at high
strengths those peaks clear the noise threshold. So a peak more than 13 dB under the strongest
is not believed, which leaves a margin. This is the **near–far problem**: a satellite that
much weaker than another, say one behind a roof, is lost by this rule.

## Taking the strong ones out

A satellite once found is known: its code and delay, and nearly its frequency. Its strength and
phase are then measured in each millisecond, and it is subtracted from the samples. What is left
is searched again, so that the weak ones no longer stand beside it [5]:

```python
{{#include ../capstone/gps/acquisition.py:cancel}}
```

One satellite much stronger than three others, those at 42 dB-Hz, with ten sums of 1 ms:

| Stronger by | 10 dB | 14 dB | 18 dB | 22 dB |
|---|---|---|---|---|
| Weak ones found by one search | 1.00 | 0.08 | 0.00 | 0.00 |
| Found in turn | 1.00 | 1.00 | 1.00 | 1.00 |

A second search has no rule against likenesses to hide what noise alone puts up, so it asks
for a higher peak. What the first search finds is kept as it was, and weak signals with no
strong one beside them fare the same as before.

## In real systems

Real receivers find satellites faster and weaker with help from the network: the orbits, the time
and a rough position narrow the search. Longer integration, a better antenna with a view of the
sky, and an accurate oscillator each add sensitivity.

## Testing

The tests in `capstone/gps/` check that all 32 codes begin with the chips that IS-GPS-200 lists,
that their correlations take only the three values, that noise crosses the threshold as often as
it should, that satellites are found with their delay and Doppler shift, that longer
integration finds a weaker one, that neither an empty sky nor a very strong satellite raises
others, and that taking out a strong satellite uncovers weak ones.

## Assumptions and choices

- Two samples per chip, taken at the chip boundaries, and no filtering of the signal.
- The Doppler shift changes the carrier but not the chip rate.
- Each code is searched on its own, with no help from an almanac or a previous fix.

## Not implemented

- Tracking the satellites, reading their message and working out a position: that is the
  [position fix](capstone-gpsfix.md).
- Samples straight from an antenna. A [recording](capstone-recordings.md) of the real sky is searched.

## References

1. R. Gold, "Optimal binary sequences for spread spectrum multiplexing", *IEEE Transactions on Information Theory*, vol. 13, pp. 619–621, 1967. [doi:10.1109/TIT.1967.1054048](https://doi.org/10.1109/TIT.1967.1054048)
2. IS-GPS-200, *Navstar GPS Space Segment/Navigation User Segment Interfaces*. [gps.gov](https://www.gps.gov/technical/icwg/)
3. D. J. R. van Nee and A. J. R. M. Coenen, "New fast GPS code-acquisition technique using FFT", *Electronics Letters*, vol. 27, pp. 158–160, 1991. [doi:10.1049/el:19910102](https://doi.org/10.1049/el:19910102)
4. K. Borre, D. M. Akos, N. Bertelsen, P. Rinder and S. H. Jensen, *A Software-Defined GPS and Galileo Receiver*, Birkhäuser, 2007. [doi:10.1007/978-0-8176-4540-3](https://doi.org/10.1007/978-0-8176-4540-3)
5. P. Madhani, P. Axelrad, K. Krumvieda and J. Thomas, "Application of successive interference cancellation to the GPS pseudolite near-far problem", *IEEE Transactions on Aerospace and Electronic Systems*, vol. 39, pp. 481–488, 2003. [doi:10.1109/TAES.2003.1207260](https://doi.org/10.1109/TAES.2003.1207260)
