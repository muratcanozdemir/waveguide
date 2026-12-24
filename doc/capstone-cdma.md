# Capstone: CDMA and the rake receiver

In 3G every user talks in the same band at the same time, each on a code of its own. Echoes
that would smear an ordinary signal can be picked apart and added back together, and the
phones' powers have to be steered 1500 times a second. This capstone takes the spreading codes
of Stage 17 through the multipath of Stage 9.

## Try it

Give the channel four paths and allow only one finger, then four. On the uplink, turn power
control off and watch the far phone disappear. Python is downloaded when you first touch the
demo, so the first run takes a while.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="cdma">
<form>
<label>Paths to your phone <select name="paths"><option value="one">one</option><option value="two">two</option><option value="four" selected>four</option></select></label>
<label>Rake fingers, at most <input type="range" name="fingers" min="1" max="6" value="4"> <output></output></label>
<label>Users on the downlink <input type="range" name="users" min="1" max="48" value="8"> <output></output></label>
<label>Downlink Eb/N0 <input type="range" name="ebn0_db" min="0" max="30" value="10"> <output></output> dB</label>
<label>Phones on the uplink <input type="range" name="others" min="2" max="16" value="4"> <output></output></label>
<label>Farthest is weaker by <input type="range" name="far_db" min="0" max="30" value="20"> <output></output> dB</label>
<label><input type="checkbox" name="control" checked> Fast power control</label>
<label>Noise number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
<span class="demo-presets">Try:
<button type="button" data-preset='{"fingers": 1}'>One finger</button>
<button type="button" data-preset='{"users": 48, "ebn0_db": 30}'>Crowded cell</button>
<button type="button" data-preset='{"control": false}'>No power control</button>
</span>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
 downlink:  users × Walsh codes + pilot ─▶ scramble ─▶ paths ─▶ noise ─▶ search ─▶ fingers ─▶ combine
 uplink:    each phone × its own code ─▶ distance, fading ─▶ sum ─▶ despread ─▶ measure ─▶ up / down
                      ▲                                                               │
                      └───────────────────────── one command a slot ──────────────────┘
```

| Part | Role | Background |
|---|---|---|
| `cdma.downlink` | spreading, the paths, the searcher and the rake | [Propagation](09-wireless-propagation.md), [Cellular](17-mimo-and-cellular.md) |
| `cdma.uplink` | many phones and closed-loop power control | [Cellular](17-mimo-and-cellular.md) |

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m cdma
```

The tables below are its output.

## Spreading

A symbol is sent as 64 **chips**, its value times a code of +1s and −1s. The base station's
codes are **orthogonal Walsh codes**, so users who arrive together cancel exactly, and a long
scrambling sequence on top makes the sum look like noise to everyone else [1]:

```python
{{#include ../capstone/cdma/downlink.py:spread}}
```

## The rake

A path that arrives a few chips late looks, after despreading, like noise: the scrambling no
longer lines up. So a receiver that lines up with one path loses the others' energy. A **rake**
has a **finger** for each path [2]. First it has to find them, by sliding along the pilot:

```python
{{#include ../capstone/cdma/downlink.py:search}}
```

Then each finger despreads at its own delay, and the fingers are added with **maximal ratio
combining**, each turned by its path's phase and weighted by its strength:

```python
{{#include ../capstone/cdma/downlink.py:rake}}
```

Because the paths fade independently, several of them rarely fade at once: the echoes have
become **diversity**.

## Near and far

Phones send without agreeing on their timing, so their codes are not orthogonal when they
arrive, and each is noise to the others. A phone near the base station can be 20 dB louder than
one far away and bury it. 3G measures each phone every slot, two thirds of a millisecond, and
sends one bit back: up or down by 1 dB [3]:

```python
{{#include ../capstone/cdma/uplink.py:control}}
```

## What it does

The downlink with 8 users at an Eb/N0 of 10 dB, fraction of bits wrong:

| Paths | 1 finger | 2 fingers | 4 fingers |
|---|---|---|---|
| one | 0.92 % | 0.92 % | 0.92 % |
| two | 2.06 % | 0.60 % | 0.60 % |
| four | 4.13 % | 1.63 % | 0.84 % |

Almost without noise, over four paths, what remains is the users disturbing one another, since
each path arrives out of step with the others' codes:

| Users | 1 finger | 4 fingers |
|---|---|---|
| 1 | 0 | 0 |
| 4 | 0.42 % | 0 |
| 16 | 4.22 % | 1.01 % |
| 48 | 13.81 % | 8.58 % |

The uplink, with the phones' path losses spread over 20 dB:

| Phones | No power control | Power control | All equally near |
|---|---|---|---|
| 4 | 25.91 % | 2.27 % | 1.90 % |
| 8 | 26.64 % | 3.85 % | 3.54 % |
| 16 | 28.25 % | 7.67 % | 7.40 % |
| 24 | 29.33 % | 11.19 % | 10.95 % |

With control, distance costs next to nothing, and capacity is set by how many share the band.
These are uncoded bits; a real system's codes correct error rates of a few per cent.

## In real systems

Real 3G systems add codes and interleaving, combine two or more base stations for a phone at a cell
edge, adjust the power target until the block error rate is right, and can subtract strong users
before decoding weak ones.

## Testing

The tests in `capstone/cdma/` check that unused codes hear nothing, that the searcher finds
paths where they are, that the rake recovers the bits without noise, the gain of more fingers,
the loss of orthogonality, and that power control rescues the far phone.

## Assumptions and choices

- Spreading factor 64 and QPSK, with no channel code.
- Delays are whole chips, and paths are at least a few chips apart.
- The uplink has one path per phone, and the base station knows its timing.
- The power command arrives one slot late and is never wrong.
- The scrambling sequences are random, not 3G's.

## Not implemented

- Soft handover, variable spreading factors and the control channels.
- Equalisers that restore orthogonality, or detectors that cancel other users.
- Outer-loop control, which moves the target to hold a block error rate.

## References

1. A. J. Viterbi, *CDMA: Principles of Spread Spectrum Communication*, Addison-Wesley, 1995.
2. R. Price and P. E. Green, "A communication technique for multipath channels", *Proceedings of the IRE*, vol. 46, pp. 555–570, 1958. [doi:10.1109/JRPROC.1958.286870](https://doi.org/10.1109/JRPROC.1958.286870)
3. 3GPP TS 25.214, *Physical layer procedures (FDD)*.
