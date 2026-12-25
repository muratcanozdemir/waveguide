# Capstone: the whole stack at once

Each capstone so far is one part of a telephone system, tried on its own. This one runs the parts
on top of one another: a phone on the move downloads a file and takes a call, sharing a radio cell
with others. It shows what no single part can: how trouble at the bottom comes out at the top.

## Try it

Send the phone into a tunnel, take away the radio's second tries, or let the call queue behind the
download. Listen to what came through. Python is downloaded when you first touch the demo, so the
first run takes a while.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="stack">
<form>
<label>Signal to noise <input type="range" name="mean_db" min="5" max="30" value="18"> <output></output> dB</label>
<label>Tunnel <input type="range" name="tunnel" min="0" max="3" step="0.5" value="1"> <output></output> s</label>
<label>Speed <input type="range" name="speed_kmh" min="3" max="120" value="30"> <output></output> km/h</label>
<label>Other phones <input type="range" name="others" min="0" max="8" value="3"> <output></output></label>
<label>Scheduler <select name="scheduler"><option value="round robin">Round robin</option><option value="best channel">Best channel</option><option value="proportional fair" selected>Proportional fair</option></select></label>
<label>Radio tries <input type="range" name="attempts" min="1" max="6" value="4"> <output></output></label>
<label><input type="checkbox" name="priority" checked> Voice goes first</label>
<label>Street number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
<span class="demo-presets">Try:
<button type="button" data-preset='{"tunnel": 0}'>No tunnel</button>
<button type="button" data-preset='{"tunnel": 0, "attempts": 1}'>One try only</button>
<button type="button" data-preset='{"tunnel": 0, "priority": false}'>Voice waits in line</button>
</span>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## The layers

| Layer | What happens | From |
|---|---|---|
| Application | a download and a call | |
| Source coding | 20 ms of speech in 270 bits, and a guess when they do not come | [Voice call](capstone-voice.md) |
| Transport | TCP finds its speed and resends what is lost | [Packet network](capstone-network.md) |
| Network | a server, a router, a base station and the phone, with queues | [Packet network](capstone-network.md) |
| Link | blocks tried again, adding up what was heard | [Adaptive link](capstone-adaptive.md) |
| Sharing the cell | which phone each millisecond goes to | [MIMO and cellular](17-mimo-and-cellular.md) |
| Physical | the modulation and code the signal can carry, over Rayleigh fading | [Adaptive link](capstone-adaptive.md), [Wireless propagation](09-wireless-propagation.md) |

The network simulator, TCP, the speech coder and the table of modulation schemes are the other
capstones' own code. Only the radio hop is new: decoding every block would take too long, so
whether one gets through is drawn from a curve through the adaptive link's thresholds:

```python
{{#include ../capstone/stack/radio.py:blocks}}
```

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m stack
```

## Putting it together

```python
{{#include ../capstone/stack/sim.py:run}}
```

The radio takes the place of the last link. Every millisecond it picks one phone:

```python
{{#include ../capstone/stack/radio.py:schedule}}
```

and sends it a block, or sends the last one again:

```python
{{#include ../capstone/stack/radio.py:retransmit}}
```

## What it shows

Eight seconds, averaged over eight runs.

**A tunnel.** The radio holds the packets while there is no signal, so the download stands still for
about as long as the signal is gone. But it costs more than the silence. TCP hears nothing,
takes the packets for lost and falls back to a window of one, then has to grow again. The call's
playout buffer stretches to cover the wait, and everything said afterwards arrives later.

| Time in the tunnel | Downloaded | Download stood still | Speech lost or late | Mouth to ear |
|---|---|---|---|---|
| none | 2.06 MB | 0.31 s | 0.5 % | 92 ms |
| 0.5 s | 1.78 MB | 0.51 s | 1.5 % | 168 ms |
| 1 s | 1.66 MB | 1.01 s | 2.5 % | 329 ms |
| 2 s | 1.40 MB | 2.01 s | 4.2 % | 782 ms |
| 3 s | 1.13 MB | 3.01 s | 4.2 % | 1384 ms |

**The radio's second tries.** TCP takes every loss for a sign of a full queue. A radio that loses a
block and says nothing therefore looks to it like a jammed network:

| Tries of each block | Downloaded | Speech lost or late |
|---|---|---|
| 1 | 0.06 MB | 32 % |
| 2 | 0.81 MB | 6.7 % |
| 3 | 1.90 MB | 1.3 % |
| 4 | 2.06 MB | 0.5 % |

This is why radio links repair their own losses, fast, underneath a transport protocol that was
designed for wires [1].

**The scheduler.** Serving whoever has the best signal gives this phone the most here, 2.84 MB,
against 2.06 for proportional fair and 1.53 for round robin. That is this phone's luck with the
others it shares with: a phone at the cell's edge would get nothing that way.

**Voice first.** A call that waits in the same queue as the download sits behind TCP's window:
the delay goes from 92 to 326 ms, and ten times as much speech is lost. Real networks give voice
its own queue [2].

## In real systems

A real stack has more in between: headers compressed, blocks of many sizes, several retransmission
processes side by side, a second layer of retransmission above them, and handover between cells.

## Testing

The tests in `capstone/stack/` check the block error curve, that the download waits out a tunnel
and TCP starts again from one packet, that one try per block ruins the download, and that voice
without priority is late.

## Assumptions and choices

- One cell. The other phones always have something to receive.
- Only the way down is over the radio; acknowledgements come back over a plain link.
- A phone's report of its signal is 5 ms old, and feedback on a block takes 4 ms.
- The call is one way, and its buffer allows 10 ms beyond what the delays ask for.

## Not implemented

- Handover, and the uplink's own scheduling.
- Adding redundancy that was not sent before when a block is repeated.

## References

1. H. Balakrishnan, V. N. Padmanabhan, S. Seshan and R. H. Katz, "A comparison of mechanisms for improving TCP performance over wireless links", *IEEE/ACM Transactions on Networking*, vol. 5, no. 6, 1997.
2. S. Sesia, I. Toufik and M. Baker (eds.), *LTE: The UMTS Long Term Evolution*, 2nd ed., Wiley, 2011.
