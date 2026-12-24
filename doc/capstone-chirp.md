# Capstone: a chirp link

A link that decodes messages weaker than the noise, by spreading each symbol over many samples
of a frequency sweep. LoRa sensors work this way. It joins the spectra of Stage 3 to the noise of
Stage 8, the coding of Stage 14 and the capacity of Stage 13. Everything here is simulated, so no
radio is needed.

It follows the ideas of LoRa but is not compatible with it.

## Try it

Lower the signal until the chirps vanish from the picture, and see that the message still
arrives. A higher spreading factor reaches further and takes longer. Python is downloaded when
you first touch the demo, so the first run takes a while.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="chirp">
<form>
<label>Message <input type="text" name="message" maxlength="32" value="Hello, far away!"></label>
<label>Spreading factor <select name="sf"><option value="7">7</option><option value="8" selected>8</option><option value="9">9</option><option value="10">10</option></select></label>
<label>Signal to noise <input type="range" name="snr_db" min="-20" max="10" value="-8"> <output></output> dB</label>
<label>Carrier offset <input type="range" name="cfo_bins" min="-20" max="20" step="0.5" value="6.5"> <output></output> bins</label>
<label><input type="checkbox" name="coded" checked> Error correction</label>
<label><input type="checkbox" name="soft" checked> Weigh doubtful bits</label>
<label>Noise number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
<span class="demo-presets">Try:
<button type="button" data-preset='{"snr_db": 10}'>Strong signal</button>
<button type="button" data-preset='{"snr_db": -16}'>Too weak</button>
<button type="button" data-preset='{"snr_db": -16, "sf": 10}'>Too weak, but spread further</button>
</span>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
 bytes ─▶ checksum ─▶ whiten ─▶ Hamming code ─▶ interleave ─▶ Gray ─▶ chirps ─▶ offset, noise
                                                                                     │
 bytes ◀─ dewhiten ◀─ correct ◀─ deinterleave ◀─ Gray ◀─ strongest line ◀─ FFT ◀─ synchronise
```

| Package | Role | Background |
|---|---|---|
| `chirp` | modulation, coding, synchronisation and demodulation | [Fourier transform](03-fourier-transform.md), [Digital modulation](11-digital-modulation.md), [Information theory](13-information-theory.md), [Error control coding](14-error-control-coding.md) |
| `channel` | the carrier offset and the noise | [Probability and random processes](08-probability-and-random-processes.md) |

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m chirp
```

The tables below are its output.

## One chirp per symbol

With **spreading factor** $SF$ a symbol lasts $M = 2^{SF}$ samples, sweeps once across the band
and carries $SF$ bits: the value is where in the sweep it starts [1], [2]. At one sample per chip,
the chirp for value $s$ is

$$x_s[n] = \exp\left(j 2\pi \left(\frac{n^2}{2M} + \left(\frac{s}{M} - \frac12\right) n\right)\right),
\qquad n = 0, \dots, M-1.$$

Multiplying by the conjugate of $x_0$ removes the sweep and leaves $\exp(j 2\pi s n / M)$, a tone
that the FFT puts in bin $s$:

```python
{{#include ../capstone/chirp/link.py:chirp}}
```

The FFT adds the $M$ samples of the signal in step, while the noise adds at random, so the line
stands $10 \log_{10} M$ dB higher above the noise than the signal did: 24 dB at $SF = 8$. That
is why the message survives a signal that is far below the noise. The price is the rate: $SF$
bits in $M$ samples.

## Coding

The bits are XORed with a fixed pseudorandom sequence, coded with the Hamming (7,4) code of
Stage 14 [3], and interleaved so that $SF$ codewords share 7 chirps. A chirp that is decided
wrongly then costs each codeword at most one bit, which the code corrects. Values are Gray
mapped, so that a line found one bin to the side costs one bit.

```python
{{#include ../capstone/chirp/link.py:code}}
```

## Doubtful bits

Taking the tallest line throws away how much taller it was. A receiver can keep that: for each
bit, how far the best line with a 1 there stands above the best with a 0. A codeword is then
chosen by all seven leanings together, so one weak bit no longer outweighs six strong ones [5]:

```python
{{#include ../capstone/chirp/link.py:soft}}
```

## Telling time from frequency

The receiver knows neither when the frame starts nor how far off its oscillator is, and a chirp
mistakes one for the other: a late window and a high carrier both move the line. A down-chirp
moves the opposite way for a late window. So a frame starts with eight up-chirps and then two
down-chirps, and the two readings give time and frequency separately [4]:

```python
{{#include ../capstone/chirp/link.py:synchronise}}
```

Demodulation then needs no phase at all, only which line is strongest:

```python
{{#include ../capstone/chirp/link.py:receive}}
```

## What it does

Fraction of 20-byte frames lost. The signal to noise ratio is in the bandwidth of the chirp:

| SNR | SF7 | SF8 | SF9 | SF10 |
|---|---|---|---|---|
| −18 dB | 1.00 | 1.00 | 0.99 | 0.01 |
| −15 dB | 1.00 | 0.96 | 0.01 | 0.00 |
| −12 dB | 0.84 | 0.01 | 0.00 | 0.00 |
| −10 dB | 0.04 | 0.00 | 0.00 | 0.00 |
| −8 dB | 0.01 | 0.00 | 0.00 | 0.00 |
| −6 dB | 0.00 | 0.00 | 0.00 | 0.00 |
| Time on air at 125 kHz | 60 ms | 106 ms | 213 ms | 369 ms |

Each step of the spreading factor buys about 3 dB and roughly doubles the time on air.

At $SF = 8$, soft decisions are worth about 0.7 dB over hard ones, the code altogether nearly
2 dB, and finding the frame costs almost nothing compared with being told where it is:

| SNR | Coded, soft | Coded, hard | Uncoded | Soft, told the timing and offset |
|---|---|---|---|---|
| −14 dB | 0.46 | 0.82 | 0.98 | 0.43 |
| −13 dB | 0.07 | 0.27 | 0.77 | 0.06 |
| −12 dB | 0.01 | 0.04 | 0.33 | 0.00 |
| −11 dB | 0.01 | 0.01 | 0.07 | 0.00 |
| −10 dB | 0.00 | 0.00 | 0.00 | 0.00 |

## In real systems

In the field, height and a clear path for the antenna matter most. Real receivers also track the
drift of cheap crystals, use stronger codes, and can often rescue the stronger of two
frames that collide.

## Testing

The tests in `capstone/chirp/` check that each value dechirps to one line, that the code survives
the loss of any one chirp, that soft decisions lose fewer frames than hard ones, that synchronisation finds the exact sample and the offset for delays
and offsets of either sign, that frames arrive from 10 dB below the noise, and that a higher
spreading factor reaches further.

## Assumptions and choices

- One sample per chip, and a delay of a whole number of samples. A real receiver must also
  handle a fraction of a sample.
- The sender's and receiver's sample clocks do not drift.
- The carrier offset is less than a quarter of the bandwidth.
- The receiver is told the length of the data and the spreading factor: there is no header.
- Noise is the only impairment besides time and frequency.

## Not implemented

- Compatibility with real LoRa frames: its header, sync words, code rates and interleaver.
- Telling apart frames that collide, or that use different spreading factors.

## References

1. A. J. Berni and W. Gregg, "On the utility of chirp modulation for digital signaling", *IEEE Transactions on Communications*, vol. 21, pp. 748–751, 1973. [doi:10.1109/TCOM.1973.1091721](https://doi.org/10.1109/TCOM.1973.1091721)
2. L. Vangelista, "Frequency shift chirp modulation: the LoRa modulation", *IEEE Signal Processing Letters*, vol. 24, pp. 1818–1821, 2017. [doi:10.1109/LSP.2017.2762960](https://doi.org/10.1109/LSP.2017.2762960)
3. R. W. Hamming, "Error detecting and error correcting codes", *Bell System Technical Journal*, vol. 29, pp. 147–160, 1950. [doi:10.1002/j.1538-7305.1950.tb00463.x](https://doi.org/10.1002/j.1538-7305.1950.tb00463.x)
4. C. Bernier, F. Dehmas and N. Deparis, "Low complexity LoRa frame synchronization for ultra-low power software-defined radios", *IEEE Transactions on Communications*, vol. 68, pp. 3140–3152, 2020. [doi:10.1109/TCOMM.2020.2974464](https://doi.org/10.1109/TCOMM.2020.2974464)
5. D. Chase, "A class of algorithms for decoding block codes with channel measurement information", *IEEE Transactions on Information Theory*, vol. 18, pp. 170–182, 1972. [doi:10.1109/TIT.1972.1054746](https://doi.org/10.1109/TIT.1972.1054746)
