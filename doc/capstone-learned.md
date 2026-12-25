# Capstone: a learned receiver

Every receiver in this book so far was designed from a model: noise is added, echoes are sums of
delayed copies, so undo them like this. A small neural network can instead learn to read bits from
examples. This page puts the two side by side on the same link, and asks when learning pays.

## Try it

Choose what goes wrong on the link. All three receivers learn from the same known symbols and are
then counted on fresh ones. Python is downloaded when you first touch the demo, and training takes
some seconds.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="learned">
<form>
<label>Signal to noise <input type="range" name="snr_db" min="10" max="30" value="19"> <output></output> dB</label>
<label>Amplifier drive <input type="range" name="drive" min="0" max="1" step="0.1" value="1"> <output></output></label>
<label><input type="checkbox" name="echoes" checked> Echoes</label>
<label>Phase wander <input type="range" name="wander" min="0" max="0.2" step="0.02" value="0"> <output></output> rad</label>
<label>Training symbols <select name="training"><option value="250">250</option><option value="1000">1000</option><option value="4000" selected>4000</option><option value="16000">16000</option></select></label>
<label>Link number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
<span class="demo-presets">Try:
<button type="button" data-preset='{"drive": 0}'>A linear link</button>
<button type="button" data-preset='{"training": 250}'>Little to learn from</button>
<button type="button" data-preset='{"echoes": false}'>Amplifier alone</button>
</span>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## The link

16-QAM, with any of: noise; two echoes; a transmit amplifier pushed into saturation, which
squashes and turns the large points; and a carrier phase that wanders.

```python
{{#include ../capstone/learned/link.py:amplifier}}
```

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m learned
```

## Three receivers

**A linear equaliser** adds up the 11 received samples around each symbol with fitted weights, then
takes the nearest point. It is the right design for echoes and noise.

**A polynomial equaliser** adds products of three samples to the sum. It is what an engineer would
reach for on knowing that the amplifier distorts [1]:

```python
{{#include ../capstone/learned/classical.py:features}}
```

Both are fitted by least squares, in one step:

```python
{{#include ../capstone/learned/classical.py:fit}}
```

**A neural network** sees the same 11 samples and knows nothing else. It has two layers of 48
units, and outputs each of the four bits directly [2]:

```python
{{#include ../capstone/learned/net.py:forward}}
```

```python
{{#include ../capstone/learned/net.py:backward}}
```

```python
{{#include ../capstone/learned/net.py:train}}
```

## What it shows

Percentage of bits wrong, averaged over three links, after training on 250 or 16,000 symbols:

| Link | Linear, 250 | Polynomial, 250 | Network, 250 | Linear, 16,000 | Polynomial, 16,000 | Network, 16,000 |
|---|---|---|---|---|---|---|
| noise only, 16 dB | **0.24** | 1.08 | 2.17 | **0.20** | **0.20** | 0.28 |
| echoes, 17 dB | **0.34** | 1.42 | 2.48 | 0.28 | **0.27** | 0.38 |
| saturating amplifier, 18 dB | **0.68** | 1.18 | 3.07 | 0.58 | 0.40 | **0.23** |
| amplifier and echoes, 19 dB | **0.80** | 1.64 | 2.99 | 0.70 | 0.53 | **0.30** |
| wandering phase, 19 dB | **0.29** | 0.91 | 1.51 | **0.10** | 0.11 | 0.14 |

Three things stand out.

**Where the model is right, the design wins.** With noise and echoes alone, the network is behind
even with 64 times the training symbols. Training it for four times as many steps$
does not close the gap.

**Where the model is wrong, learning wins, given examples.** Behind the saturating amplifier the
network makes less than half the errors of the linear equaliser, and fewer than the polynomial
one, from about 4000 training symbols on.

**With little to learn from, the fewest numbers win.** At 250 symbols the linear equaliser, with 11
weights, beats both others everywhere. A radio link that changes every few milliseconds lives at
this end.

The wandering phase helps nobody: none of the three follows it, and the model that changes least
loses least.

## In real systems

Transmitters correct their own amplifiers in advance, which removes much of what the network won
here. Learned receivers are studied for the rest, and their cost in power and the need to retrain
when the channel changes are the obstacles [3].

## Testing

The tests in `capstone/learned/` check the network's gradients against finite differences, that
every receiver undoes echoes without noise, and that the comparisons above come out the way the
text says.

## Assumptions and choices

- Every receiver is retrained for each link; none is asked to cope with a link it has not seen.
- The network's size and training were chosen once, not tuned for each case.
- Bits are decided one symbol at a time, with no error-correcting code.

## Not implemented

- A carrier-tracking loop ahead of the receivers.
- Recurrent or convolutional networks, and learning the transmitter too.

## References

1. M. Schetzen, *The Volterra and Wiener Theories of Nonlinear Systems*, Wiley, 1980.
2. I. Goodfellow, Y. Bengio and A. Courville, *Deep Learning*, MIT Press, 2016.
3. T. O'Shea and J. Hoydis, "An introduction to deep learning for the physical layer", *IEEE Transactions on Cognitive Communications and Networking*, vol. 3, no. 4, 2017.
