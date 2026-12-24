# Capstone: an OFDM modem

A packet modem that turns bits into complex baseband samples and gets them back after
multipath, a carrier offset, an unknown arrival time and noise. It is the physical layer of
Wi-Fi and LTE in miniature, built from Stages 3–6, 9 and 10.

OFDM splits a wide channel into many narrow subcarriers. Each is so narrow that the channel is
flat across it (Stage 9), so undoing multipath takes one complex division per subcarrier
instead of a long equaliser [1, 2].

## Try it

Send a picture through the modem. Turn the noise up, add long echoes and take the prefix away,
and see what arrives. Python is downloaded when you first touch the demo, so the first run takes a while.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="ofdm">
<form>
<label>Signal to noise, E<sub>b</sub>/N<sub>0</sub> <input type="range" name="ebn0_db" min="0" max="30" value="18"> <output></output> dB</label>
<label>Modulation <select name="bits_per_symbol"><option value="2">QPSK</option><option value="4" selected>16-QAM</option><option value="6">64-QAM</option></select></label>
<label><input type="checkbox" name="coded" checked> Error correction</label>
<label>Echoes <select name="echoes"><option value="none">none</option><option value="short" selected>short</option><option value="long">long</option></select></label>
<label>Cyclic prefix <select name="prefix"><option value="16" selected>16 samples</option><option value="8">8 samples</option><option value="0">none</option></select></label>
<label>Carrier offset <input type="range" name="offset" min="0" max="0.9" step="0.1" value="0.3"> <output></output> subcarriers</label>
<label>Channel number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
<span class="demo-presets">Or try:
<button type="button" data-preset='{"echoes": "long", "prefix": "0"}'>Long echoes, no prefix</button>
<button type="button" data-preset='{"echoes": "long"}'>Long echoes, with prefix</button>
<button type="button" data-preset='{"ebn0_db": 12, "coded": false}'>Noise, no error correction</button>
<button type="button" data-preset='{"ebn0_db": 12}'>Noise, with error correction</button>
</span>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
 bits ─▶ convolutional code ─▶ interleave ─▶ QAM ─▶ IFFT ─▶ cyclic prefix ─▶ samples
                                                                                 │
                                                  multipath, carrier offset, noise
                                                                                 ▼
 bits ◀─ Viterbi ◀─ deinterleave ◀─ soft bits ◀─ one-tap equaliser ◀─ FFT ◀─ synchronise
```

A frame is a preamble, a training symbol and data symbols. Each has 64 subcarriers: 48 carry
data, 4 carry known pilots, and the rest are left empty.

| Package | Role | Background |
|---|---|---|
| `ofdm` | transmitter, receiver and the error-rate experiments | [Digital modulation](11-digital-modulation.md), [Fourier transform](03-fourier-transform.md) |
| `channel` | multipath, fading, carrier offset and noise | [Wireless propagation](09-wireless-propagation.md) |

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m ofdm
```

Or use it directly:

```python
from ofdm import Config, receive, transmit

config = Config(bits_per_symbol=4)  # 16-QAM, rate 1/2
samples = transmit(bits, config)
received = receive(samples, len(bits), config)
```

## Sending

The inverse FFT puts one constellation point on each subcarrier:

```python
{{#include ../capstone/ofdm/modem.py:transmit}}
```

The **cyclic prefix** repeats the end of each symbol in front of it. A channel shorter than the
prefix then acts on each symbol as a *circular* convolution, which the FFT turns into a
multiplication (Stage 4): $Y_k = H_k X_k + N_k$. Without it, each symbol spills into the next
and the subcarriers leak into each other.

## Finding the frame

The preamble loads only even subcarriers, so its two halves are identical. The channel changes
both halves alike, and a carrier offset only turns the second against the first. Correlating
the samples with those half a symbol later therefore finds the preamble, and the angle of the
correlation gives the offset [3]. That finds the frame only roughly, and a preamble behind a
long prefix repeats itself more than twice. Fine timing therefore comes from correlating with
the training symbol and its prefix, which match in one place only.

```python
{{#include ../capstone/ofdm/modem.py:synchronise}}
```

## Receiving

The training symbol gives $H_k$ at every loaded subcarrier. The receiver fits a channel no
longer than the prefix to them, which removes much of the noise [4]. The pilots then track the
phase that any remaining carrier offset adds from symbol to symbol.

```python
{{#include ../capstone/ofdm/modem.py:receive}}
```

The decoder gets **soft bits** weighted by $\lvert H_k \rvert^2$, so a subcarrier in a deep fade
counts for little. The interleaver spreads neighbouring coded bits across the band, so one
fade does not remove a run of them.

## The channel

The `channel` package is the other side of the modem, and the later capstones share it. A
moving channel is a tapped delay line whose taps fade independently:

```python
{{#include ../capstone/channel/__init__.py:fading}}
```

## What it does

The command above prints these tables. With the channel given to the receiver, QPSK follows the
theory of Stage 11: over noise alone as $Q(\sqrt{2E_b/N_0})$, and through eight fading paths as
flat Rayleigh fading on each subcarrier.

| $E_b/N_0$ | AWGN | theory | Rayleigh multipath | theory |
|---|---|---|---|---|
| 0 dB | 7.8e-2 | 7.9e-2 | 1.47e-1 | 1.46e-1 |
| 4 dB | 1.20e-2 | 1.25e-2 | 7.8e-2 | 7.7e-2 |
| 8 dB | 1.7e-4 | 1.9e-4 | 3.55e-2 | 3.55e-2 |

With the whole receiver, a carrier offset of 0.3 of a subcarrier and an unknown arrival time:

| $E_b/N_0$ | uncoded | coded |
|---|---|---|
| 10 dB | 3.4e-2 | 7.1e-3 |
| 20 dB | 3.8e-3 | none seen |
| 30 dB | 4.9e-4 | none seen |

A prefix shorter than the channel leaves errors that no transmit power removes. Here 16-QAM
crosses 12 paths with practically no noise:

| Prefix (samples) | 0 | 4 | 8 | 16 |
|---|---|---|---|---|
| BER | 1.1e-1 | 4.5e-2 | 9.4e-3 | none seen |

The channel is estimated once per frame, so it must hold still for a frame. As the Doppler
shift grows, the estimate goes stale and the subcarriers stop being orthogonal:

| Doppler × frame length | 0.01 | 0.1 | 0.5 | 1 |
|---|---|---|---|---|
| Coded BER at 25 dB | none seen | 1.3e-3 | 2.2e-1 | 3.0e-1 |

## In real systems

Real modems must first notice that a packet is there, follow the two sample clocks and a changing
channel with pilots, and keep the signal's peaks low enough that the power amplifier does not clip
them. Stronger codes, such as LDPC, buy several decibels.

## Testing

The tests in `capstone/ofdm/` and `capstone/channel/` check every constellation with and without
coding, the two theory curves to within 8%, synchronisation across offsets up to 0.9 of a
subcarrier, and that each of the failures above does happen.

## Assumptions and choices

- Delays are whole samples, and nothing depends on a sample rate. At 20 MHz the numbers match
  802.11a: 312.5 kHz subcarriers and a 0.8 µs prefix [5].
- The carrier offset is less than one subcarrier spacing either way.
- The receiver knows the frame's length and coding.
- $E_b/N_0$ counts the energy on data subcarriers only, so that it compares with theory. The
  prefix, pilots, preamble and training cost about another 2–3 dB on air.
- The receiver starts each FFT 3 samples inside the prefix, so that a weak first path, found
  late, does not spill the next symbol into this one.

## Not implemented

- Detecting whether a frame is there at all: the receiver assumes there is one.
- Difference between the two sample clocks.
- A header or checksum. The caller learns the bits, not whether they are right.
- Time-varying channel tracking within a frame.
- Synchronisation is not reliable below about 10 dB: in tests with eight fading paths, the
  timing was lost in a few frames per hundred at 5 dB, against a few per thousand at 10 dB.

## References

1. A. Goldsmith, *Wireless Communications*, Cambridge University Press, 2005. Chapter 12. [doi:10.1017/CBO9780511841224](https://doi.org/10.1017/CBO9780511841224)
2. S. B. Weinstein and P. M. Ebert, "Data transmission by frequency-division multiplexing using the discrete Fourier transform", *IEEE Transactions on Communication Technology*, vol. 19, pp. 628–634, 1971. [doi:10.1109/TCOM.1971.1090705](https://doi.org/10.1109/TCOM.1971.1090705)
3. T. M. Schmidl and D. C. Cox, "Robust frequency and timing synchronization for OFDM", *IEEE Transactions on Communications*, vol. 45, pp. 1613–1621, 1997. [doi:10.1109/26.650240](https://doi.org/10.1109/26.650240)
4. J.-J. van de Beek, O. Edfors, M. Sandell, S. K. Wilson and P. O. Börjesson, "On channel estimation in OFDM systems", *IEEE VTC*, pp. 815–819, 1995. [doi:10.1109/VETEC.1995.504981](https://doi.org/10.1109/VETEC.1995.504981)
5. IEEE Std 802.11, *Wireless LAN Medium Access Control (MAC) and Physical Layer (PHY) Specifications*.
