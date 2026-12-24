# Capstone: an acoustic modem

Sends a file as sound. It writes a WAV file that a loudspeaker can play, and recovers the file
from a recording of it. It puts the [OFDM modem](capstone-ofdm.md) on an audio carrier and adds
what a real link needs: packets, checksums, and finding them in a long recording.

## Try it

Type a message, hear it as the modem sends it, and see whether it survives a simulated room.
Python is downloaded when you first
touch the demo, so the first run takes a while.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="acoustic">
<form>
<label>Message <input type="text" name="message" maxlength="64" value="Hello from the waveguide!"></label>
<label>Signal to noise <input type="range" name="snr_db" min="-5" max="35" value="25"> <output></output> dB</label>
<label>Echoes die in <input type="range" name="reverb_ms" min="1" max="30" value="4"> <output></output> ms</label>
<label>Recorder clock off by <input type="range" name="clock_ppm" min="0" max="500" step="25" value="0"> <output></output> ppm</label>
<label>Send it <select name="repeat"><option value="1" selected>once</option><option value="2">twice</option><option value="3">three times</option></select></label>
<label>Room number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
 file ─▶ packets + CRC ─▶ OFDM frames ─▶ up to 48 kHz ─▶ 6 kHz carrier ─▶ WAV ─▶ loudspeaker
                                                                                      │
                                                                                     room
                                                                                      ▼
 file ◀─ check CRC ◀─ OFDM receiver ◀─ find packets ◀─ down to 6 kHz ◀─ WAV ◀─ microphone
```

| Package | Role | Background |
|---|---|---|
| `acoustic` | packets, the audio carrier, packet detection, a simulated room, the command | [Analog modulation](07-modulation.md), [Sampling](06-sampling.md), [Filtering](05-filtering.md) |
| `ofdm` | each packet's modulation and coding | [the OFDM modem](capstone-ofdm.md) |

## Run it

From the repository root, first through the simulated room:

```sh
export PYTHONPATH=implementations:capstone
uv run python -m acoustic demo
```

Then with a real file. Play `message.wav` on one computer, record it on another as a WAV file,
and receive that:

```sh
uv run python -m acoustic send notes.txt message.wav
uv run python -m acoustic receive recording.wav notes-copy.txt
```

## Onto a carrier

The modem produces complex samples around zero frequency, which a loudspeaker cannot play.
They are interpolated to 48 kHz and shifted up: the real part onto a cosine and the imaginary
part onto a sine. The two carriers are orthogonal, so the receiver separates them again. The
sound lies between about 3.5 and 8.5 kHz.

```python
{{#include ../capstone/acoustic/passband.py:passband}}
```

## Packets

A long file is cut into packets of 64 bytes, each about 0.3 s with its gap.
Each carries its number, the total, and a CRC-32, so that a damaged packet is dropped and not
believed.

```python
{{#include ../capstone/acoustic/packets.py:packets}}
```

Short packets also limit the harm from two clocks that disagree. A recorder that runs slightly
fast slides against the transmitter, and each new packet's preamble starts afresh.

## Finding the packets

The receiver does not know when the sound began. It looks across the whole recording for the
repeating preamble, then decodes a window around each place it finds. A false alarm costs only
the time to decode it, since its checksum fails.

```python
{{#include ../capstone/acoustic/link.py:detect}}
```

## The simulated room

```python
{{#include ../capstone/acoustic/room.py:room}}
```

## What it survives

Fraction of packets lost, over 30 simulated rooms of 10 packets each. The other conditions stay
at their defaults: 25 dB of signal over noise, 4 ms of reverberation, no clock error.

| Signal over noise | 0 dB | 5 dB | 10 dB | 25 dB |
|---|---|---|---|---|
| Lost | 0.85 | 0.05 | none | none |

| Reverberation time constant | 1–4 ms | 8 ms | 16 ms |
|---|---|---|---|
| Lost, sent once | none | 0.20 | 0.39 |

| Clock error | 0–100 ppm | 200 ppm | 300 ppm | 500 ppm |
|---|---|---|---|---|
| Lost | none | 0.02 | 0.50 | all |

The rate is about 1.8 kbit/s: 1 KB takes about five seconds.

**These are simulations. It has not been tried with a real loudspeaker and microphone.** Echo
is the likely difficulty: a furnished room reverberates for tens of milliseconds, far longer
than the 5.3 ms cyclic prefix. Put the microphone close to the loudspeaker, so that the direct
sound dominates. Sending with `--repeat 3` helps only a little: at 8 ms it loses 0.13 of packets
instead of 0.20.

## In real systems

Between real devices the sample clocks differ, so a good receiver measures the drift and resamples.
It also listens to the room first and leaves out the frequencies that the loudspeaker, microphone
or echoes spoil, and asks again for packets that fail.

## Testing

The tests in `capstone/acoustic/` send files through the simulated room with noise, echo, a
quiet microphone and clock error; read back 8-bit, 44.1 kHz and stereo recordings; drown out
one packet; and check that silence, noise and hopeless conditions are reported as failures.

## Assumptions and choices

- QPSK with the rate 1/2 code, a 64-point FFT at 6 kHz and a 32-sample prefix.
- Two computers' clocks are within about 100 parts per million.
- The whole recording is available before decoding starts.

## Not implemented

- Live playing and recording: it reads and writes WAV files.
- Resampling to correct the clock error.
- A way for the receiver to ask for a lost packet again.
- Adapting the rate to the room.
