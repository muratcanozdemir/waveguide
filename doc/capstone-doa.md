# Capstone: direction finding

A single antenna says that something is transmitting. A row of them says **where from**,
because a wave from one side reaches each a little later than the one before. This is how
interference is hunted down, how emergency calls can be placed and how a base station aims at a
phone. Three arrays here take bearings on transmitters and cross them into positions. The
transmitters are made up, so no radio is needed.

## Try it

Bring two transmitters together until they cannot be told apart, or make them send the same
signal. Python is downloaded when you first touch the demo, so the first run takes a while.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="doa">
<form>
<label>First transmitter <input type="range" name="angle" min="-40" max="30" value="-10"> <output></output>°</label>
<label>Second, further right by <input type="range" name="apart" min="0" max="30" value="12"> <output></output>° (0 for none)</label>
<label>Signal to noise <input type="range" name="snr_db" min="-15" max="30" value="10"> <output></output> dB</label>
<label>Antennas in each array <input type="range" name="antennas" min="4" max="16" value="8"> <output></output></label>
<label>Snapshots <select name="snapshots"><option value="200" selected>200</option><option value="20">20</option><option value="1000">1000</option></select></label>
<label>Method <select name="method"><option value="music" selected>MUSIC</option><option value="capon">Capon</option><option value="beamformer">Beamformer</option></select></label>
<label><input type="checkbox" name="coherent"> Both send the same signal</label>
<label><input type="checkbox" name="smoothing"> Spatial smoothing</label>
<label>Uncalibrated phase <input type="range" name="phase_error" min="0" max="30" value="0"> <output></output>°</label>
<label>Noise number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
<span class="demo-presets">Try:
<button type="button" data-preset='{"method": "beamformer"}'>Beamformer</button>
<button type="button" data-preset='{"apart": 4}'>Very close</button>
<button type="button" data-preset='{"coherent": true}'>Same signal</button>
<button type="button" data-preset='{"coherent": true, "smoothing": true}'>Same signal, smoothed</button>
<button type="button" data-preset='{"phase_error": 20}'>Uncalibrated</button>
</span>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
 snapshots ─▶ covariance ─▶ count ─▶ spectrum ─▶ peaks ─▶ bearings ─▶ cross ─▶ positions
              (smooth)               beamformer, Capon or MUSIC       three arrays
```

| Package | Role | Background |
|---|---|---|
| `doa` | the arrays, the three methods and the crossing of bearings | [Probability and random processes](08-probability-and-random-processes.md), [Diversity, MIMO and cellular](17-mimo-and-cellular.md) |

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m doa
```

The tables below are its output.

## The array

The antennas are half a wavelength apart, so each step along the row turns a wave's phase by
$\pi \sin\theta$. The pattern of phases is the **steering vector** of that angle:

```python
{{#include ../capstone/doa/array.py:steering}}
```

## Three spectra

All three work from the **covariance** of what the antennas received, and give a value for
every angle. The **beamformer** adds the antennas with the phases that would line up a wave
from there. It is a Fourier transform along the row, so two transmitters closer than about
$2/M$ radians, 14° for eight antennas, merge. **Capon's** method weights the antennas to shut
out everything else [1]. **MUSIC** splits the covariance into the part that holds signals and
the part that is only noise, and finds the angles whose steering vectors have nothing in the
latter [2]:

```python
{{#include ../capstone/doa/methods.py:spectra}}
```

The number of transmitters is read from the same split [3].

## The same signal twice

A wave and its reflection off a building arrive from two directions but are one signal. The
covariance then shows one source, and MUSIC fails. **Spatial smoothing** averages over shorter
runs of neighbouring antennas, which restores the two at the cost of a shorter array [4]:

```python
{{#include ../capstone/doa/methods.py:smooth}}
```

## From bearings to places

Each array gives bearings without saying whose they are. Lines to different transmitters
cross too, where there is nothing. Of all the ways of matching the bearings, the right one is
where the three lines meet:

```python
{{#include ../capstone/doa/locate.py:cross}}
```

## What it does

Fraction of trials in which two transmitters at 10 dB are told apart, with 8 antennas and 200
snapshots:

| Apart | Beamformer | Capon | MUSIC |
|---|---|---|---|
| 4° | 0.00 | 0.00 | 1.00 |
| 6° | 0.00 | 0.85 | 1.00 |
| 8° | 0.00 | 1.00 | 1.00 |
| 12° | 0.09 | 1.00 | 1.00 |
| 16° | 1.00 | 1.00 | 1.00 |

When the beamformer cannot separate two, the second peak it reports is a sidelobe, far from
either.

The same signal from two directions, 12° apart:

| | Beamformer | Capon | MUSIC |
|---|---|---|---|
| As heard | 0.50 | 0.49 | 0.39 |
| Smoothed over runs of 6 | 0.22 | 0.90 | 1.00 |

MUSIC's sharpness rests on knowing the array exactly. A phase that each antenna adds and that
nobody has measured moves the answer, however strong the signal:

| Phase error | Bearing error |
|---|---|
| 0° | 0.047° |
| 2° | 0.11° |
| 5° | 0.25° |
| 10° | 0.49° |
| 20° | 0.97° |

For one transmitter, MUSIC comes down to the **Cramér-Rao bound**, the least spread any
unbiased estimate can have:

| SNR | MUSIC | Bound |
|---|---|---|
| -10 dB | 0.70° | 0.45° |
| 0 dB | 0.155° | 0.143° |
| 10 dB | 0.047° | 0.045° |
| 20 dB | 0.015° | 0.014° |

## In real systems

Real arrays must be calibrated: cables, mutual coupling between antennas and nearby metal shift the
phases, and fine methods such as MUSIC suffer first. Averaging over time and placing arrays so that
their bearings cross at wide angles improve the position.

## Testing

The tests in `capstone/doa/` check that all three methods find well separated transmitters,
that the transmitters are counted, that MUSIC separates what the beamformer cannot and meets
the bound, that coherent ones need smoothing, and that bearings are matched and crossed at the
right places.

## Assumptions and choices

- A straight row of identical antennas, half a wavelength apart, hearing one narrow band.
  A row cannot tell front from back: the transmitters are all in front.
- Every transmitter arrives equally strong at every array, whatever its distance.
- The three arrays run separately. Each counts the transmitters for itself.

## Not implemented

- Arrays in two dimensions, for elevation as well.
- Calibrating the array.
- Time differences of arrival, the other way to a position.
- Samples from a real array.

## References

1. J. Capon, "High-resolution frequency-wavenumber spectrum analysis", *Proceedings of the IEEE*, vol. 57, no. 8, pp. 1408–1418, 1969. [doi:10.1109/PROC.1969.7278](https://doi.org/10.1109/PROC.1969.7278)
2. R. O. Schmidt, "Multiple emitter location and signal parameter estimation", *IEEE Transactions on Antennas and Propagation*, vol. 34, no. 3, pp. 276–280, 1986. [doi:10.1109/TAP.1986.1143830](https://doi.org/10.1109/TAP.1986.1143830)
3. M. Wax and T. Kailath, "Detection of signals by information theoretic criteria", *IEEE Transactions on Acoustics, Speech, and Signal Processing*, vol. 33, no. 2, pp. 387–392, 1985. [doi:10.1109/TASSP.1985.1164557](https://doi.org/10.1109/TASSP.1985.1164557)
4. T.-J. Shan, M. Wax and T. Kailath, "On spatial smoothing for direction-of-arrival estimation of coherent signals", *IEEE Transactions on Acoustics, Speech, and Signal Processing*, vol. 33, no. 4, pp. 806–811, 1985. [doi:10.1109/TASSP.1985.1164649](https://doi.org/10.1109/TASSP.1985.1164649)
