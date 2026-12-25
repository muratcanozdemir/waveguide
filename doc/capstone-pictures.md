# Capstone: pictures from space

Two ways of sending a picture from orbit with nothing but a radio's audio. NOAA's weather
satellites scanned the Earth below and sent it as it went, **APT**. The International Space
Station sends cards to radio amateurs as **slow-scan television**, SSTV. Both predate digital
pictures, and both can be received with a cheap radio. This page's decoders work on recordings of
the real thing.

## Try it

A test card sent from a made-up satellite, with the carrier off tune and the receiver's clock a
little wrong. Python is downloaded when you first touch the demo, so the first run takes a while.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="pictures">
<form>
<label>Format <select name="mode"><option value="sstv" selected>Slow-scan television</option><option value="apt">Weather satellite (APT)</option></select></label>
<label>Carrier over noise <input type="range" name="snr_db" min="0" max="30" value="15"> <output></output> dB</label>
<label>Off tune <input type="range" name="offset_khz" min="-5" max="5" step="0.5" value="2"> <output></output> kHz</label>
<label>Clock error <input type="range" name="clock_ppm" min="-300" max="300" step="10" value="100"> <output></output> ppm</label>
<label>Noise number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
<span class="demo-presets">Try:
<button type="button" data-preset='{"snr_db": 6}'>Low in the sky</button>
<button type="button" data-preset='{"mode": "apt", "snr_db": 6}'>Weather, low in the sky</button>
</span>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
 samples ─▶ tune ─▶ FM ─┬─▶ 2400 Hz envelope ─▶ find sync, fit lines ─▶ grey picture   (APT)
                        └─▶ tone frequency ─▶ header ─▶ fit lines ─▶ colours            (SSTV)
```

| Package | Role | Background |
|---|---|---|
| `pictures` | both formats, the radio front end and a test card | [Modulation](07-modulation.md), [Sampling](06-sampling.md) |

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m pictures
PYTHONPATH=implementations:capstone uv run python -m pictures apt recording.cf32 --rate 100000
```

## Finding the carrier

A hand-tuned radio is off by kilohertz, and a satellite's motion shifts its carrier as it passes.
The space station's signal in the recording below sits 5 to 9 kHz from the middle, far enough
that a filter placed at the middle cuts it away. So the receiver first finds where the power is:

```python
{{#include ../capstone/pictures/radio.py:tune}}
```

```python
{{#include ../capstone/pictures/radio.py:fm}}
```

## Keeping the lines straight

A picture is sent line by line, each opening with a sync pulse. One pulse in noise cannot be
trusted, but they come at a steady pace, so the receiver fits a straight line through the ones it
hears, ignoring those far from it [1]:

```python
{{#include ../capstone/pictures/radio.py:lines}}
```

Over a long pass even a straight line is not enough: the satellite comes nearer and draws away,
and its pulses arrive a little early or late. The weather decoder follows that slow bend.

## Weather pictures

Each half-second holds two lines of 2080 words, one from each of two cameras [2]. A word's
brightness is the strength of a 2400 Hz tone:

```python
{{#include ../capstone/pictures/apt.py:envelope}}
```

## Slow-scan television

Here the tone's *frequency* is the brightness, from 1500 Hz for black to 2300 Hz for white, and
1200 Hz marks a sync pulse [3]:

```python
{{#include ../capstone/pictures/sstv.py:pitch}}
```

A header of tones names the mode before each picture:

```python
{{#include ../capstone/pictures/sstv.py:header}}
```

A line carries the brightness of two rows and one pair of colour differences that both share,
since the eye sees colour less sharply than light:

```python
{{#include ../capstone/pictures/sstv.py:picture}}
```

## On real recordings

**NOAA 18**, recorded on 13 December 2020 by Gary Schafer (CC BY 4.0) [4]. The whole pass,
reduced to half size. The left half is visible light and the right half infrared; the grey steps
beside them are for calibration. Noise fills the top and bottom, where the satellite was near the
horizon.

![Clouds seen by NOAA 18 in two channels](apt-noaa18.png)

**The space station**, recorded from Besançon in August 2020 by Jean-Michel Friedt (CC BY-SA)
[5]. The receiver finds one PD120 picture, a card marking forty years of the Interkosmos
spaceflights, with every sync pulse heard and its captions readable. Its licence asks that copies
be shared on the same terms as the recording, so it is not reprinted here: fetch it and decode it
yourself, as [Real recordings](capstone-recordings.md) shows.

NOAA retired its APT satellites in 2025, so weather pictures of this kind now come only from
recordings. The station still sends SSTV now and then.

## What it does

Average error of a pixel, out of 255, for the test card with the carrier 2 kHz off and the clock
100 parts in a million fast:

| Carrier over noise | 6 dB | 9 dB | 12 dB | 15 dB | 20 dB | 30 dB |
|---|---|---|---|---|---|---|
| SSTV | 20 | 15 | 11 | 9 | 6 | 3 |
| APT | 12 | 9 | 8 | 7 | 7 | 6 |

The two are not comparable: APT's card is grey and sent in a wider channel. FM degrades
gently at first, as speckle, and then collapses.

## In real systems

An antenna that sees the whole sky, a filter and an amplifier matter more than the decoder. Good
decoders also predict the satellite's path, to correct for Doppler and to lay a map over the
picture.

## Testing

The tests in `capstone/pictures/` find a carrier off tune, find lines through noise with some
missing, send both formats through a wrong clock and get the picture back, and check that noise
gives nothing. The tests in `capstone/recordings/` decode the start of both recordings.

## Assumptions and choices

- The PD modes only, which the space station uses, and a small mode of the same shape for the demo.
- An SSTV picture is found by its header; one whose header was missed is not decoded.
- APT's grey scale is stretched to the picture, not calibrated against the grey steps.

## Not implemented

- Temperatures from the calibration steps, and maps.
- The other SSTV families (Martin, Scottie, Robot).
- Listening with a radio of your own.

## References

1. P. J. Huber, *Robust Statistics*, Wiley, 1981.
2. National Oceanic and Atmospheric Administration, *NOAA KLM User's Guide*, section "APT".
3. J. L. Barber, "Proposal for SSTV mode specifications", Dayton SSTV forum, 2000.
4. IQEngine, "NOAA18-APT-137M9125CF-100K0FS-20201213". [iqengine.org](https://iqengine.org/)
5. IQEngine, "ISS_180412_sstv". [iqengine.org](https://iqengine.org/)
