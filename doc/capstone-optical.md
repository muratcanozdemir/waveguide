# Capstone: a coherent optical link

A fibre carries hundreds of gigabits a second over thousands of kilometres. On the way the
glass spreads every symbol over its neighbours, its index of refraction follows the signal's
own power, and the amplifiers add noise. This capstone sends two polarisations of 32 billion
symbols a second down such a fibre and reads them with a coherent receiver.

## Try it

Raise the launch power and watch dispersion compensation alone fail, then switch to
backpropagation. Python is downloaded when you first touch the demo, so the first run takes a
while.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="optical">
<form>
<label>Modulation <select name="modulation"><option value="QPSK">QPSK</option><option value="16QAM" selected>16QAM</option><option value="64QAM">64QAM</option></select></label>
<label>Spans of 80 km <input type="range" name="spans" min="1" max="40" value="20"> <output></output></label>
<label>Launch power <input type="range" name="power_dbm" min="-6" max="6" value="0"> <output></output> dBm</label>
<label>Receiver <select name="compensate"><option value="dispersion" selected>dispersion compensation</option><option value="backpropagation">backpropagation</option><option value="none">no compensation</option></select></label>
<label>Error correction <select name="code"><option value="none">none</option><option value="5/6" selected>rate 5/6</option><option value="3/4">rate 3/4</option></select></label>
<label>Laser linewidth <input type="number" name="linewidth_khz" min="0" max="10000" value="100" style="width: 6em"> kHz</label>
<label>Noise number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
<span class="demo-presets">Try:
<button type="button" data-preset='{"power_dbm": 4}'>Too much power</button>
<button type="button" data-preset='{"power_dbm": 4, "compensate": "backpropagation"}'>The same, undone</button>
<button type="button" data-preset='{"spans": 2, "compensate": "none"}'>Dispersion left in</button>
</span>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
 bits ─▶ code ─▶ symbols ─▶ root raised cosine ─▶ [ 80 km of fibre ─▶ amplifier ] × spans ─▶ second laser
                                                                                  │
 bits ◀─ decode ◀─ soft bits ◀─ phase loop ◀─ 2 × 2 filters ◀─ dispersion, or backwards ◀─ offset
```

| Part | Role | Background |
|---|---|---|
| `optical.fibre` | dispersion, the Kerr effect, amplifier noise and backpropagation | [Fourier transform](03-fourier-transform.md), [LTI systems](04-lti-systems.md) |
| `optical.link` | transmitter, lasers and the receiver | [Baseband](10-baseband-transmission.md), [Digital modulation](11-digital-modulation.md) |
| `optical.fec` | error correction | [Error control coding](14-error-control-coding.md) |

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m optical
```

The tables below are its output, and take about two minutes.

## The fibre

Two things happen to the field $A$ besides loss. **Dispersion** delays frequencies by
different amounts: over 80 km, one edge of this signal's band arrives some 350 ps, eleven
symbols, after the other. The **Kerr effect** turns the phase in proportion to the power
$|A|^2$. With both polarisations this is the Manakov equation [1]:

$$\frac{\partial A}{\partial z} = -\frac{\alpha}{2}A - \frac{i\beta_2}{2}\frac{\partial^2 A}{\partial t^2}
+ i\,\frac{8}{9}\gamma |A|^2 A$$

It has no general solution, but each part alone is easy: dispersion is a filter and the Kerr
effect a multiplication. The **split-step** method takes them in turns over short stretches [2]:

```python
{{#include ../capstone/optical/fibre.py:step}}
```

After 80 km only 1/40 of the power is left. An erbium amplifier restores it and adds noise of
its own, which accumulates span after span:

```python
{{#include ../capstone/optical/fibre.py:amplify}}
```

## The receiver

A **coherent** receiver mixes the light with a laser of its own, and so has the whole field:
amplitude, phase and both polarisations. Dispersion is then just a filter run backwards, over
any distance, where it once took reels of compensating fibre [3].

The second laser is not quite at the first's frequency, and the fibre has turned the
polarisations arbitrarily:

```python
{{#include ../capstone/optical/link.py:lasers}}
```

The frequency is found from the line that a square constellation's fourth power has:

```python
{{#include ../capstone/optical/link.py:offset}}
```

Four short filters then separate the two polarisations, adapting as they go, with a loop that
follows the lasers' phase:

```python
{{#include ../capstone/optical/link.py:equalise}}
```

## Undoing the nonlinearity

The receiver can solve the fibre's equation with every sign turned round, **digital
backpropagation** [4]. It undoes what the signal did to itself, but not what it did with the
amplifiers' noise, which the receiver never saw:

```python
{{#include ../capstone/optical/fibre.py:backwards}}
```

## Correcting what is left

No setting reads every bit, so the data is sent in codewords of 6144 bits of a low-density
parity-check code, as in [the codes capstone](capstone-codes.md). They fill the symbols of both
polarisations that are neither training nor pilots, with their bits shuffled among them:

```python
{{#include ../capstone/optical/fec.py:encode}}
```

The receiver does not decide the symbols first. It gives the decoder each bit's likelihood,
from how much nearer the symbol is to the points that would make it a 1:

```python
{{#include ../capstone/optical/fec.py:decode}}
```

## What it does

16QAM, 256 Gbit/s, over 20 spans (1600 km): fraction of bits wrong. "Lost" is more than one
in ten.

| Launch power | Dispersion compensation | Backpropagation |
|---|---|---|
| -6 dBm | $1.6 \times 10^{-2}$ | $1.7 \times 10^{-2}$ |
| -4 dBm | $3.7 \times 10^{-3}$ | $3.2 \times 10^{-3}$ |
| -2 dBm | $7.6 \times 10^{-4}$ | $3.5 \times 10^{-4}$ |
| 0 dBm | $4.0 \times 10^{-4}$ | $2.8 \times 10^{-5}$ |
| 2 dBm | $2.2 \times 10^{-3}$ | 0 |
| 4 dBm | lost | 0 |
| 6 dBm | lost | 0 |

At low power the amplifiers' noise limits the link; at high power the fibre's nonlinearity
does. So there is a best launch power, unlike on a radio link, and backpropagation raises it.

Reach, with dispersion compensation at 0 dBm and with backpropagation at 2 dBm:

| km | QPSK | 16QAM | 64QAM | QPSK, back | 16QAM, back | 64QAM, back |
|---|---|---|---|---|---|---|
| 80 | 0 | 0 | $1.9 \times 10^{-5}$ | 0 | 0 | $4.6 \times 10^{-6}$ |
| 400 | 0 | $2.8 \times 10^{-5}$ | $6.0 \times 10^{-4}$ | 0 | $2.8 \times 10^{-5}$ | $2.8 \times 10^{-4}$ |
| 800 | 0 | $2.4 \times 10^{-4}$ | $8.4 \times 10^{-3}$ | 0 | $1.7 \times 10^{-4}$ | $1.0 \times 10^{-3}$ |
| 1600 | 0 | $4.0 \times 10^{-4}$ | lost | 0 | 0 | $5.4 \times 10^{-3}$ |
| 2400 | 0 | $3.1 \times 10^{-3}$ | lost | 0 | $2.8 \times 10^{-5}$ | $8.2 \times 10^{-2}$ |
| 3200 | 0 | $1.1 \times 10^{-2}$ | lost | 0 | $1.7 \times 10^{-4}$ | lost |

With error correction at rate 3/4, which leaves 192 of the 256 Gbit/s for data, over 20 spans
with dispersion compensation alone:

| Launch power | −8 dBm | −7 dBm | −6 dBm | 0 dBm | 3 dBm | 4 dBm |
|---|---|---|---|---|---|---|
| Bits wrong before | 0.26 | $9 \times 10^{-2}$ | $1.6 \times 10^{-2}$ | $3.4 \times 10^{-4}$ | $6.1 \times 10^{-3}$ | 0.14 |
| After | 0.28 | $8 \times 10^{-2}$ | 0 | 0 | 0 | 0.16 |

The decoder either clears the errors or, above a few in a hundred, is no help at all. The range
of launch powers that works is now 9 dB wide. At 0 dBm, the longest links tried on which no bit
was wrong after correction:

| | Rate 5/6 | Rate 3/4 |
|---|---|---|
| 16QAM | 2400 km | 3200 km |
| 64QAM | 800 km | 800 km |

Without compensation QPSK survives one span at most: $6 \times 10^{-4}$ at 80 km, lost at
160 km. The lasers matter too. 16QAM over 10 spans at -1 dBm:

| Linewidth of each | 0 | 100 kHz | 1 MHz | 3 MHz | 10 MHz |
|---|---|---|---|---|---|
| Bits wrong | 0 | $1.7 \times 10^{-4}$ | $1.4 \times 10^{-3}$ | $4.5 \times 10^{-3}$ | lost |

## In real systems

Deployed links use longer codes than these, often with a second code outside them to catch the
few errors the first leaves. They also gain from constellation
shaping, which sends the outer points less often. Fibre with less loss and a wider core, and
Raman amplification along the span, lower the noise or the nonlinearity at the source.

## Testing

The tests in `capstone/optical/` check the fibre's numbers: a pulse's spread against the
17 ps/(nm km) of standard fibre, the amplifier's noise against its formula, and that the split
steps have converged. They check that backpropagation undoes a noiseless span, that the
receiver finds the lasers' offset and reads every modulation, that launch power has an
optimum, and that the code clears a few errors in a hundred but cannot mend a lost link.

## Assumptions and choices

- One wavelength. Real fibres carry dozens, which disturb one another through the same effect.
- The receiver knows the fibre, and its sampling clock is the transmitter's.
- The first 2000 symbols are known, and every 32nd after them.
- The laser offset is within an eighth of the symbol rate, ±4 GHz.
- No polarisation mode dispersion and no drift of the polarisations with time.

## Not implemented

- Constellation shaping, and the standards' own codes.
- Timing recovery, and the imperfections of modulators and converters.
- Neighbouring wavelengths, and distributed Raman amplification.

## References

1. D. Marcuse, C. R. Menyuk and P. K. A. Wai, "Application of the Manakov-PMD equation to studies of signal propagation in optical fibers with randomly varying birefringence", *Journal of Lightwave Technology*, vol. 15, pp. 1735–1746, 1997. [doi:10.1109/50.622902](https://doi.org/10.1109/50.622902)
2. G. P. Agrawal, *Nonlinear Fiber Optics*, 6th ed., Academic Press, 2019.
3. S. J. Savory, "Digital filters for coherent optical receivers", *Optics Express*, vol. 16, pp. 804–817, 2008. [doi:10.1364/OE.16.000804](https://doi.org/10.1364/OE.16.000804)
4. E. Ip and J. M. Kahn, "Compensation of dispersion and nonlinear impairments using digital backpropagation", *Journal of Lightwave Technology*, vol. 26, pp. 3416–3425, 2008. [doi:10.1109/JLT.2008.927791](https://doi.org/10.1109/JLT.2008.927791)
