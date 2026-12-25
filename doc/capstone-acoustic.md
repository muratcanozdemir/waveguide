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
<label>Recorder clock off by <input type="range" name="clock_ppm" min="0" max="1000" step="25" value="0"> <output></output> ppm</label>
<label>Send it <select name="repeat"><option value="1" selected>once</option><option value="2">twice</option><option value="3">three times</option></select></label>
<label>Ask again for what is missing <select name="rounds"><option value="0" selected>never</option><option value="1">once</option><option value="3">up to three times</option></select></label>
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
uv run python -m acoustic receive recording.wav notes-copy.txt --ask request.wav
```

If anything is missing, play `request.wav` back to the sender, record it there, and answer with
only those. Then give the receiver both recordings:

```sh
uv run python -m acoustic send notes.txt again.wav --answer request-heard.wav
uv run python -m acoustic receive recording.wav recording2.wav notes-copy.txt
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

## Two clocks

A recorder whose clock runs slightly fast or slow stretches the sound, and the modem's symbols
slide out from under it. The receiver does not measure the error. It reads the recording as it
is, then resampled for one clock error after another, and each packet's CRC says when one is
right [1]:

```python
{{#include ../capstone/acoustic/link.py:drift}}
```

## Asking again

The receiver can say what it lacks, in a packet of its own that names the numbers, and the
sender sends only those. This is **selective repeat** [2]. If nothing at all passed there is
nothing to name, and a request that names nothing asks for the whole file. The request is sent
three times, since without it nothing changes:

```python
{{#include ../capstone/acoustic/packets.py:request}}
```

```python
{{#include ../capstone/acoustic/link.py:again}}
```

## Adding up the copies

A room's echoes spoil the same subcarriers every time, so a packet sent again the same way tends
to fail again the same way. Each request therefore asks for the next **version**: the same coded
bits, moved along to other subcarriers. The receiver keeps what it heard of every packet that
failed, a strength for each coded bit, and adds the next copy to it before decoding. This is
**Chase combining** [3]. Two copies that each fail can pass together:

```python
{{#include ../capstone/acoustic/link.py:combine}}
```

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

With no correction, 300 ppm lost half the packets and 500 ppm all of them. Resampling loses none
from −800 to 1000 ppm.

Asking again, up to three times, in 100 rooms with a file of 10 packets. Each room keeps its
echoes from one turn to the next, and only the noise is new. The last columns are the time on the
air, requests included, against sending once:

| Condition | File arrives, sent once | With asking again | Time on the air |
|---|---|---|---|
| 5 dB | 0.77 | 1.00 | 1.1 |
| 2 dB | 0.20 | 1.00 | 1.6 |
| 8 ms echo | 0.80 | 1.00 | 1.2 |
| 16 ms echo | 0.52 | 0.93 | 1.8 |

Sending the same form again and keeping only whole copies, the file arrived in 0.69 of the rooms
at 2 dB, 0.81 with 8 ms of echo and 0.54 with 16 ms.

The rate is about 1.8 kbit/s: 1 KB takes about five seconds.

**These are simulations. It has not been tried with a real loudspeaker and microphone.** Echo
is the likely difficulty: a furnished room reverberates for tens of milliseconds, far longer
than the 5.3 ms cyclic prefix. Put the microphone close to the loudspeaker, so that the direct
sound dominates. Sending with `--repeat 3` helps only a little: at 8 ms it loses 0.13 of packets
instead of 0.20.

## In real systems

A good receiver measures the drift from the signal and follows it as it changes, instead of
trying rates one by one. It also listens to the room first and leaves out the frequencies that the
loudspeaker, microphone or echoes spoil.

## Testing

The tests in `capstone/acoustic/` send files through the simulated room with noise, echo, a
quiet microphone and clock error; read back 8-bit, 44.1 kHz and stereo recordings; drown out
one packet, ask for it again and get it; add up copies that fail alone, in a room that keeps
its echoes; find and undo clock errors; and check that silence, noise and hopeless conditions are reported as failures.

## Assumptions and choices

- QPSK with the rate 1/2 code, a 64-point FFT at 6 kHz and a 32-sample prefix.
- Two computers' clocks are within 1000 parts per million, and the difference does not change
  during a recording.
- The whole recording is available before decoding starts.

## Not implemented

- Live playing and recording: it reads and writes WAV files.
- Adding up the copies made by `--repeat`, or sending them in different versions.
- Adapting the rate to the room.

## References

1. F. M. Gardner, "Interpolation in digital modems. I. Fundamentals", *IEEE Transactions on Communications*, vol. 41, pp. 501–507, 1993. [doi:10.1109/26.221081](https://doi.org/10.1109/26.221081)
2. S. Lin, D. J. Costello and M. J. Miller, "Automatic-repeat-request error-control schemes", *IEEE Communications Magazine*, vol. 22, no. 12, pp. 5–17, 1984. [doi:10.1109/MCOM.1984.1091865](https://doi.org/10.1109/MCOM.1984.1091865)
3. D. Chase, "Code combining: a maximum-likelihood decoding approach for combining an arbitrary number of noisy packets", *IEEE Transactions on Communications*, vol. 33, pp. 385–393, 1985. [doi:10.1109/TCOM.1985.1096314](https://doi.org/10.1109/TCOM.1985.1096314)
