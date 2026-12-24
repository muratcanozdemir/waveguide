# Capstone: a voice call

One direction of a telephone call, from mouth to ear. Speech is squeezed by linear prediction,
cut into packets of 20 ms, sent over a noisy radio hop and a busy router, and played out on
time whether or not every packet made it. It joins the source coding of Stage 12 to the OFDM
modem, the check sequences of Stage 15 and the queues of Stage 18.

## Try it

Play what was said, then what was heard. Drop to the vocoder, lose packets, fill the router, or
fix the playout delay too short. The voice is made by the program, so no recording is needed.
Python is downloaded when you first touch the demo, so the first run takes a while.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="voice">
<form>
<label>Speech codec <select name="codec"><option value="mulaw">mu-law, 64 kbit/s</option><option value="pulses" selected>regular pulses, 13.5 kbit/s</option><option value="vocoder">vocoder, 2.75 kbit/s</option></select></label>
<label><input type="checkbox" name="radio"> Send over the radio hop</label>
<label>Radio Eb/N0 <input type="range" name="ebn0_db" min="3" max="12" value="8"> <output></output> dB</label>
<label>Packets lost in the network <input type="range" name="loss" min="0" max="30" value="0"> <output></output> %</label>
<label>Mean run of losses <input type="range" name="burst" min="1" max="8" value="2"> <output></output></label>
<label>Other traffic at the router <input type="range" name="load" min="0" max="85" step="5" value="0"> <output></output> %</label>
<label>Playout delay <input type="range" name="buffer_ms" min="0" max="250" step="5" value="0"> <output></output> ms (0: adapts)</label>
<label>For a missing packet <select name="conceal"><option value="repeat" selected>carry on, fading</option><option value="silence">play silence</option></select></label>
<label>Noise number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
<span class="demo-presets">Try:
<button type="button" data-preset='{"codec": "vocoder"}'>Vocoder</button>
<button type="button" data-preset='{"loss": 15, "conceal": "silence"}'>Losses, silent</button>
<button type="button" data-preset='{"loss": 15}'>Losses, concealed</button>
<button type="button" data-preset='{"load": 70, "buffer_ms": 45}'>Buffer too short</button>
<button type="button" data-preset='{"radio": true, "ebn0_db": 5}'>Weak radio</button>
</span>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
 voice ─▶ encoder ─▶ CRC ─▶ OFDM ─▶ noise ─▶ check ─▶ router ─▶ playout buffer ─▶ decoder ─▶ ear
          20 ms            └──────── radio hop ────┘            missing? conceal
```

| Part | Role | Background |
|---|---|---|
| `voice.speech` | a made-up voice | [LTI systems](04-lti-systems.md) |
| `voice.lpc`, `voice.codecs` | prediction and the three codecs | [Source coding](12-source-coding.md) |
| `voice.path` | the radio hop, losses and the router's queue | [Retransmission](15-error-detection-and-retransmission.md), [Queueing](18-queueing.md) |
| `voice.call` | the playout buffer and concealment | |

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m voice
PYTHONPATH=implementations:capstone uv run python -m voice --save call.wav
```

The tables below are the output of the first.

## Linear prediction

The mouth and throat are a filter that changes slowly [1]. So each sample is close to a weighted
sum of the ten before it, and the weights that fit a frame best solve a set of equations that
**Levinson and Durbin's** recursion works through one order at a time [2]:

```python
{{#include ../capstone/voice/lpc.py:levinson}}
```

Passing speech through the filter $A(z)$ leaves the **residual**, what could not be predicted.
Passing the residual through $1/A(z)$ gives the speech back exactly:

```python
{{#include ../capstone/voice/lpc.py:filters}}
```

The weights are sent as **log area ratios** of the reflection coefficients, which survive coarse
steps and cannot give an unstable filter:

```python
{{#include ../capstone/voice/codecs.py:lar}}
```

## Three codecs

**Mu-law** sends each sample in 8 bits, with fine steps for quiet ones [3]:

```python
{{#include ../capstone/voice/codecs.py:mulaw}}
```

**Regular pulses** sends the filter, then every 5 ms where the pitch last repeated, how strongly,
and a third of the samples of what is still left. It follows GSM's full-rate coder in outline
[4], but not its bit format:

```python
{{#include ../capstone/voice/codecs.py:pulses}}
```

**The vocoder** sends no residual at all, only its loudness and whether it has a pitch. The
receiver drives the filter with pulses or hiss of its own [5]. It is intelligible and sounds like
a machine:

```python
{{#include ../capstone/voice/codecs.py:vocoder}}
```

## The playout buffer

Packets leave every 20 ms and arrive unevenly. The receiver holds each one until its time, and a
packet that comes later is as good as lost. A long wait saves more packets and makes
conversation awkward: ITU-T asks for less than 150 ms from mouth to ear [6]. The delay can
follow the network, changing only in pauses [7]:

```python
{{#include ../capstone/voice/call.py:buffer}}
```

## What it does

Distortion is the mean difference of the spectra of what was said and heard, in dB, so smaller
is better. It is a rough guide to the ear, not a measure of it. With packets lost in runs of two
on average:

| Codec | kbit/s | No loss | 5 %, silence | 5 %, carry on | 15 %, silence | 15 %, carry on |
|---|---|---|---|---|---|---|
| mu-law | 64 | 1.7 | 3.3 | 2.6 | 6.0 | 4.0 |
| regular pulses | 13.5 | 6.1 | 7.6 | 6.9 | 10.4 | 8.3 |
| vocoder | 2.75 | 11.6 | 12.6 | 11.9 | 14.1 | 12.3 |

Late packets, and the mean delay from mouth to ear, as other traffic fills the router:

| Load | 45 ms fixed | 80 ms fixed | 200 ms fixed | Adaptive |
|---|---|---|---|---|
| 30 % | 25 %, 65 ms | 1 %, 100 ms | 0 %, 220 ms | 4 %, 89 ms |
| 60 % | 52 %, 65 ms | 9 %, 100 ms | 0 %, 220 ms | 3 %, 122 ms |
| 80 % | 75 %, 65 ms | 28 %, 100 ms | 0 %, 220 ms | 5 %, 162 ms |

The radio hop spoils whole packets, and the call goes from fine to useless within 3 dB:

| Eb/N0 | Packets spoiled | Distortion |
|---|---|---|
| 4 dB | 79.3 % | 21.8 |
| 5 dB | 40.0 % | 10.9 |
| 6 dB | 12.9 % | 7.9 |
| 7 dB | 2.6 % | 6.4 |
| 8 dB | 0.6 % | 6.1 |

The check bits are sent inverted. A receiver that hears only noise can decode a word of zeros,
and a plain check sequence of a word of zeros is zero, so it would pass.

## In real systems

Real calls use codecs such as AMR or Opus, which change rate with the link and hide lost packets.
They add error correction, stretch or shrink silences to adapt the playout delay, cancel echo, and
give voice packets priority in queues.

## Testing

The tests in `capstone/voice/` check the recursion against a direct solution, that synthesis
undoes analysis, each codec's bit count and relative quality, concealment, the burst lengths,
the buffer, and that noise is not taken for speech.

## Assumptions and choices

- The voice is synthetic: syllables of two vowels, some with a hiss before them.
- The radio hop has noise only, without fading, and nothing is sent again.
- Each radio packet carries its own preamble, so most of its time is overhead.
- The two clocks run at the same rate, and packets are played in the order sent.

## Not implemented

- The other direction, echo cancelling and pausing transmission in silences.
- A standard codec's bit format, so it talks to no real telephone.
- Interleaving or forward error correction across packets.

## References

1. B. S. Atal and S. L. Hanauer, "Speech analysis and synthesis by linear prediction of the speech wave", *The Journal of the Acoustical Society of America*, vol. 50, pp. 637–655, 1971. [doi:10.1121/1.1912679](https://doi.org/10.1121/1.1912679)
2. J. Durbin, "The fitting of time-series models", *Revue de l'Institut International de Statistique*, vol. 28, pp. 233–244, 1960. [doi:10.2307/1401322](https://doi.org/10.2307/1401322)
3. ITU-T Recommendation G.711, *Pulse code modulation (PCM) of voice frequencies*.
4. 3GPP TS 46.010, *Full rate speech transcoding*.
5. T. E. Tremain, "The government standard linear predictive coding algorithm: LPC-10", *Speech Technology*, pp. 40–49, April 1982.
6. ITU-T Recommendation G.114, *One-way transmission time*.
7. H. Schulzrinne, S. Casner, R. Frederick and V. Jacobson, *RTP: A Transport Protocol for Real-Time Applications*, RFC 3550, 2003. [rfc-editor.org](https://www.rfc-editor.org/rfc/rfc3550)
