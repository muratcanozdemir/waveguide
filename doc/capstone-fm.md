# Capstone: an FM broadcast receiver

The first program most people write for a software-defined radio. From raw samples it gets
mono sound, then stereo, then the station's name. It joins the filters of Stage 5 and the
sampling of Stage 6 to the carriers of Stage 7 and the noise of Stage 8. The broadcast here is
made up, so no radio is needed.

## Try it

Listen to the two ears, weaken the station, and hear the hiss arrive in stereo long before it
would in mono. Python is downloaded when you first touch the demo, so the first run takes a
while. Each run simulates one second.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="fm">
<form>
<label>Station name <input type="text" name="name" maxlength="8" value="WAVEFM"></label>
<label>Carrier to noise <input type="range" name="cnr_db" min="0" max="40" value="30"> <output></output> dB</label>
<label>Radio is tuned off by <input type="range" name="error_khz" min="-20" max="20" value="3"> <output></output> kHz</label>
<label>Station 200 kHz above <select name="neighbour"><option value="-1">none</option><option value="0">as strong</option><option value="20" selected>20 dB stronger</option></select></label>
<label><input type="checkbox" name="stereo" checked> Sent in stereo</label>
<label>Noise number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
<span class="demo-presets">Try:
<button type="button" data-preset='{"cnr_db": 15}'>Weak, stereo</button>
<button type="button" data-preset='{"cnr_db": 15, "stereo": false}'>Weak, mono</button>
<button type="button" data-preset='{"cnr_db": 8}'>Name lost</button>
</span>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
 IQ ─▶ channel filter ─▶ FM demodulate ─▶ baseband
                                             │
          ┌──────────────────────────────────┼──────────────────────┐
          ▼                                  ▼                      │
      low-pass                          19 kHz pilot                │
          │                                  │ phase                │
          │                          ┌───────┴───────┐              │
          │                         × 2             × 3             │
          │                          ▼               ▼              │
          │               mix down the difference   mix down the data ◀┘
          │                          │               │
          ▼                          ▼               ▼
     left + right               left − right     bits ─▶ blocks ─▶ name
```

| Package | Role | Background |
|---|---|---|
| `fm` | the broadcast, the receiver and the Radio Data System | [Filtering](05-filtering.md), [Sampling](06-sampling.md), [Analog modulation](07-modulation.md) |
| `channel` | adds the noise | [Probability and random processes](08-probability-and-random-processes.md) |

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m fm
```

The table below is its output.

## What a station sends

An FM station changes the frequency of its carrier in step with a **baseband** signal, by up to
75 kHz [1]. For stereo the baseband is built so that a mono radio still works [2]:

| Frequency | What is there |
|---|---|
| up to 15 kHz | left + right |
| 19 kHz | a pilot tone |
| 23 to 53 kHz | left − right, on a 38 kHz carrier that is not itself sent |
| 57 kHz | data: the Radio Data System |

```python
{{#include ../capstone/fm/station.py:multiplex}}
```

## Demodulation

The radio samples at 912 kHz, wide enough to hold a neighbouring station too. A low-pass filter
keeps one channel, and every fourth sample is enough to carry it. The frequency is how far the
phase turns from one sample to the next. A radio that is tuned slightly off sees every
frequency shifted by the same amount, which is only a constant to subtract:

```python
{{#include ../capstone/fm/receiver.py:demodulate}}
```

## The pilot and stereo

The difference channel was sent without its carrier, and the receiver needs that carrier's
exact phase. The pilot is there to give it: twice the pilot's phase is the phase of the 38 kHz
carrier.

```python
{{#include ../capstone/fm/receiver.py:pilot}}
```

```python
{{#include ../capstone/fm/receiver.py:stereo}}
```

The station boosted the treble before sending, and the receiver cuts it by the same amount. The
noise added on the way is cut with it.

## The station's name

The data rides near three times the pilot, at 1187.5 bits a second. Each bit is differentially
coded and sent as a half up and a half down [3]:

```python
{{#include ../capstone/fm/receiver.py:rds}}
```

Bits come in blocks of 16, each followed by 10 check bits to which one of four offset words has
been added. A receiver slides along the bits until four blocks in a row check with the four
words in order, and then it knows both where it is and that what it reads is right:

```python
{{#include ../capstone/fm/rds.py:blocks}}
```

## What it does

Sound over noise, in dB, against the station's power over the noise in its 200 kHz channel
(CNR). The last column is the fraction of one-second recordings that gave the whole name:

| CNR | Mono | Stereo | Name heard |
|---|---|---|---|
| 8 dB | 32 | 17 | 0.00 |
| 10 dB | 35 | 19 | 0.00 |
| 12 dB | 37 | 21 | 0.40 |
| 15 dB | 40 | 24 | 0.90 |
| 20 dB | 45 | 29 | 1.00 |
| 30 dB | 51 | 34 | 1.00 |
| 40 dB | 53 | 36 | 1.00 |

Stereo costs about 17 dB of hiss. After FM demodulation the noise grows with the square of the
frequency [4], and the difference channel sits far higher than the sum.

## In real systems

Reception improves most with the antenna. Real receivers also blend towards mono as the signal
weakens, repair RDS bits with the check bits, and filter out strong neighbouring stations before
the samples saturate.

## Testing

The tests in `capstone/fm/` check that the two channels stay apart and the name arrives with a
tuning error, a much stronger neighbour and noise, that without a pilot both ears get the sum,
that the name is read from bits starting anywhere, and that a wrong bit loses only its own
group.

## Assumptions and choices

- The receiver processes the whole second at once, with ideal filters applied by FFT.
- The radio's sample clock is right.
- All three carriers are cosines of multiples of one phase. A real station fixes them as sines.
- The simulated station sends only RDS groups of type 0A. The receiver reads the name from
  those, and RadioText from groups of type 2A.
- There is no multipath.

## Not implemented

- Correcting wrong RDS bits, which the check bits could do.
- Blending from stereo to mono as the signal weakens.
- A stream that goes on: scanning, gain control and clock recovery.
- Samples straight from a radio. A [recording](capstone-recordings.md) of a real station is decoded.

## References

1. E. H. Armstrong, "A method of reducing disturbances in radio signaling by a system of frequency modulation", *Proceedings of the IRE*, vol. 24, pp. 689–740, 1936. [doi:10.1109/JRPROC.1936.227383](https://doi.org/10.1109/JRPROC.1936.227383)
2. ITU-R Recommendation BS.450, *Transmission standards for FM sound broadcasting at VHF*.
3. IEC 62106, *Radio data system (RDS)*.
4. A. B. Carlson and P. B. Crilly, *Communication Systems*, 5th ed., McGraw-Hill, 2010.
