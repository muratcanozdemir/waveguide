# Capstone: an FMCW radar

The radar behind a car's bumper sends tones that sweep upward in frequency and listens to the
echoes while still sending. From that it says how far things are, how fast they are moving and
in which direction. This is **frequency-modulated continuous-wave** (FMCW) radar. It is two
Fourier transforms (Stage 3), a third across several antennas, and a detector that has to
decide what is noise (Stage 11). The scene here is made up, so no radar is needed.

## Try it

Move your car, make it outrun the radar, or bring a second one alongside until they can no
longer be told apart. Python is downloaded when you first touch the demo, so the first run
takes a while.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="radar">
<form>
<label>Your car: distance <input type="range" name="distance" min="5" max="120" value="40"> <output></output> m</label>
<label>Speed, away <input type="range" name="speed" min="-30" max="30" value="8"> <output></output> m/s</label>
<label>Angle <input type="range" name="angle" min="-60" max="60" value="-10"> <output></output>°</label>
<label>Second car beside it <input type="range" name="apart" min="0" max="40" value="0"> <output></output>° over (0 for none)</label>
<label>Echo strength <input type="range" name="strength" min="-10" max="30" value="10"> <output></output> dB</label>
<label>Chirps per frame <select name="chirps"><option value="128" selected>128</option><option value="64">64</option><option value="32">32</option></select></label>
<label><input type="checkbox" name="traffic" checked> Other traffic</label>
<label>Noise number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
<span class="demo-presets">Try:
<button type="button" data-preset='{"speed": 25}'>Too fast</button>
<button type="button" data-preset='{"apart": 1, "traffic": false}'>Too close together</button>
<button type="button" data-preset='{"apart": 25, "traffic": false}'>Side by side</button>
<button type="button" data-preset='{"distance": 110, "strength": 0}'>Far and faint</button>
</span>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
 echoes ─▶ range FFT ─▶ Doppler FFT ─▶ CFAR threshold ─▶ peaks ─▶ fit waves ─▶ targets
```

| Package | Role | Background |
|---|---|---|
| `radar` | the scene, the echoes and the processing | [Fourier transform](03-fourier-transform.md), [Sampling](06-sampling.md), [Digital modulation](11-digital-modulation.md) |

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m radar
```

The tables below are its output.

## The echo

A **chirp** sweeps 300 MHz upward from 77 GHz in 40 µs. An echo from distance $R$ comes back
$2R/c$ later, when the transmitter has moved on up the sweep. Mixing the echo with what is
being sent leaves a tone at the difference, the **beat frequency**, proportional to the
delay [1], [2]:

$$f_b = \frac{B}{T}\,\frac{2R}{c} + f_d, \qquad f_d = \frac{2v}{\lambda}$$

A moving target adds its Doppler shift $f_d$. Over one chirp that is small beside the range
term, but it also turns the phase from one chirp to the next, and that is how speed is
measured. Across the antennas the phase turns with the angle:

```python
{{#include ../capstone/radar/scene.py:echo}}
```

## Range and speed

A Fourier transform along each chirp sorts the echoes by beat frequency, so by range. A
second across the chirps sorts each range by how fast its phase turns, so by speed. The
windows keep a strong echo's sidelobes from looking like other targets:

```python
{{#include ../capstone/radar/processing.py:map}}
```

The sweep sets the range cell, $c/2B = 0.50$ m, and the length of the frame sets the speed
cell, $\lambda / 2MT_c = 0.30$ m/s for $M = 128$ chirps $T_c = 50$ µs apart. The phase from
chirp to chirp is only known to within a turn, so speeds beyond $\lambda/4T_c = 19.5$ m/s
wrap round: a car leaving at 25 m/s looks like one approaching at 14 m/s. Its range is then
off by 0.4 m, because the wrong Doppler shift is taken out of the beat.

## What counts as an echo

The noise is not the same everywhere, so no one threshold will do. **Constant false alarm
rate** (CFAR) detection measures the noise around each cell and sets that cell's threshold a
fixed multiple above it [3]:

```python
{{#include ../capstone/radar/processing.py:cfar}}
```

The multiple follows from the chance of a false alarm that is wanted. The tests check that
noise passes as often as designed.

## Direction

The eight antennas are half a wavelength apart, so an echo from angle $\theta$ reaches each
one $\pi \sin\theta$ later in phase than the one before. A Fourier transform along the antennas
would find that step, but eight of them can then only tell apart two echoes about 14° from each
other.

Sharper is possible because the radar knows what an echo looks like: a plane wave, the same step
from each antenna to the next. So it fits one such wave to the eight values, and then the best
pair of waves, trying every pair of angles. The pair is believed only if it explains much more
than noise could, and CFAR has already measured the noise:

```python
{{#include ../capstone/radar/processing.py:angle}}
```

Each cell gives only one value from each antenna. Methods that average over many such
snapshots, such as MUSIC in [direction finding](capstone-doa.md), have little to work with
here. Fitting the waves directly, the maximum likelihood estimate, needs no average [4].

## What it does

Fraction of frames in which a lone target is found, with a 10 m², car-sized target at 10 m
giving 0 dB of signal over noise in one sample, and the errors when it is found:

| Target | Distance | Found | Range | Speed | Angle |
|---|---|---|---|---|---|
| Car | 20 m | 1.00 | 0.005 m | 0.003 m/s | 0.1° |
| Car | 40 m | 1.00 | 0.019 m | 0.010 m/s | 0.3° |
| Car | 60 m | 1.00 | 0.040 m | 0.024 m/s | 0.7° |
| Car | 80 m | 0.36 | 0.079 m | 0.049 m/s | 1.1° |
| Car | 100 m | 0.02 | | | |
| Person (1 m²) | 20 m | 1.00 | 0.014 m | 0.009 m/s | 0.3° |
| Person (1 m²) | 40 m | 0.89 | 0.068 m | 0.039 m/s | 1.0° |
| Person (1 m²) | 60 m | 0.00 | | | |

The echo falls as the fourth power of the distance, so twice as far costs 12 dB and the edge
is sharp. The two transforms add the 32 768 samples of an antenna's frame in step, which is
why anything is heard at all from echoes far below the noise.

Two cars at one distance and speed, side by side:

| Apart | 2° | 3° | 4° | 6° | 8° |
|---|---|---|---|---|---|
| Reported as two | 0.42 | 0.89 | 0.91 | 1.00 | 1.00 |

Too close to resolve, they are reported as one car between them.

This rests on the antennas matching each other. With a random error in each one's phase, two
cars at 30 m are reported as two this often:

| Phase error, standard deviation | 0° | 2° | 5° | 10° |
|---|---|---|---|---|
| Cars 3° apart | 0.89 | 0.69 | 0.44 | 0.24 |
| Cars 6° apart | 1.00 | 0.96 | 0.85 | 0.69 |

The errors did not make one car look like two.

## In real systems

Real radars use several transmitters to act as a larger array, sweep in two patterns to tell a
wrapped speed from a true one, and follow targets from frame to frame, which discards most false
alarms. Cameras are often combined with them to say what a target is.

## Testing

The tests in `capstone/radar/` check the distance, speed and angle of several targets at
once, that a fast target wraps round as predicted, the fourth-power law, and that the
detector's false alarm rate is the one asked for, both on ideal noise and after the windows,
and that one echo in noise is not taken for two.

## Assumptions and choices

- One transmitting antenna and eight receiving. Targets are points that do not leave their
  range cell during a frame.
- The mixing is taken as done: the samples are the beat tones, complex, 256 per chirp.
- The antennas are perfectly matched. Real arrays are calibrated, and never quite.
- At most two directions are looked for in one range and speed cell.
- Cell-averaging CFAR over a square ring. A strong target close to a weak one raises the weak
  one's threshold and can hide it [3].

## Not implemented

- Telling a wrapped speed from a true one, as radars do with a second chirp spacing.
- Several transmitting antennas to make a larger virtual array.
- Following targets from frame to frame.
- Clutter from the road and the surroundings.

## References

1. A. G. Stove, "Linear FMCW radar techniques", *IEE Proceedings F*, vol. 139, no. 5, pp. 343–350, 1992. [doi:10.1049/ip-f-2.1992.0048](https://doi.org/10.1049/ip-f-2.1992.0048)
2. M. A. Richards, *Fundamentals of Radar Signal Processing*, McGraw-Hill.
3. H. Rohling, "Radar CFAR thresholding in clutter and multiple target situations", *IEEE Transactions on Aerospace and Electronic Systems*, vol. AES-19, no. 4, pp. 608–621, 1983. [doi:10.1109/TAES.1983.309350](https://doi.org/10.1109/TAES.1983.309350)
4. P. Stoica and A. Nehorai, "MUSIC, maximum likelihood, and Cramér-Rao bound", *IEEE Transactions on Acoustics, Speech, and Signal Processing*, vol. 37, pp. 720–741, 1989. [doi:10.1109/29.17564](https://doi.org/10.1109/29.17564)
