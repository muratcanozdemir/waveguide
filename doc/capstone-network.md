# Capstone: a packet network

Two users send as fast as they dare across a shared backbone. One of them is on a radio link,
and the backbone has a longer way round for when it breaks. It joins the retransmission of
Stage 15 to the queues of Stage 18, the routing of Stage 19 and the congestion control of
Stage 20.

## Try it

Lose a little on the radio link and take away the retries. Give the routers a large buffer, or
cut the backbone. Python is downloaded when you first touch the demo, so the first run takes a
while. Each run simulates twenty seconds.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="network">
<form>
<label>User A sends with <select name="control"><option value="reno" selected>Reno</option><option value="delay">delay-based control</option><option value="none">a fixed window of 20</option></select></label>
<label>User C sends with <select name="other"><option value="reno" selected>Reno</option><option value="delay">delay-based control</option><option value="none">a fixed window of 20</option></select></label>
<label>Loss on A's radio link <input type="range" name="loss" min="0" max="10" step="0.5" value="0"> <output></output> %</label>
<label>Retries by the radio link <input type="range" name="retries" min="0" max="5" value="3"> <output></output></label>
<label>Room in the backbone's queues <input type="range" name="places" min="5" max="200" step="5" value="30"> <output></output> packets</label>
<label>Routers queue <select name="discipline"><option value="tail" selected>one line, dropping when full</option><option value="early">dropping early</option><option value="fair">a line for each flow</option></select></label>
<label>Cut the backbone after <input type="range" name="cut_at" min="0" max="18" value="0"> <output></output> s (0: never)</label>
<label>Noise number <input type="number" name="seed" min="0" value="1" style="width: 5em"></label>
<button type="submit">Run</button>
<span class="demo-presets">Try:
<button type="button" data-preset='{"loss": 2, "retries": 0}'>Radio loss, no retries</button>
<button type="button" data-preset='{"places": 200}'>Bloated buffer</button>
<button type="button" data-preset='{"other": "delay"}'>Reno against delay</button>
<button type="button" data-preset='{"other": "delay", "discipline": "fair"}'>The same, fair queues</button>
<button type="button" data-preset='{"cut_at": 8}'>Cut the backbone</button>
</span>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
 A ─┐ radio                    ┌─ B
    R1 ════ 4.8 Mbit/s ════ R2 ┤
 C ─┘ ╲                    ╱   └─ D
        ╲── 3 Mbit/s ── R3 ──╱ 3 Mbit/s
```

| Part | Role | Background |
|---|---|---|
| `network.queues` | three queue disciplines | [Queueing](18-queueing.md) |
| `network.links` | loss, link retries, forwarding | [Retransmission](15-error-detection-and-retransmission.md), [Queueing](18-queueing.md), [Routing](19-routing.md) |
| `network.transport` | windows, acknowledgements, congestion control | [Congestion control](20-congestion-control.md) |
| `network.scenario` | the topology and what is measured | |

It is a simulation event by event, as in [1]: each packet joins a queue, is sent, may be lost, and arrives
a propagation delay later.

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m network
```

The tables below are its output.

## A link

A link sends one packet at a time. A radio link that hears no acknowledgement sends the same
packet again before anything else, the stop-and-wait of Stage 15:

```python
{{#include ../capstone/network/links.py:retry}}
```

## Queues

What a router does with waiting packets decides who gets through. The simplest keeps one line
and loses whatever finds it full. **Random early detection** drops a packet now and then
before that, more often the longer the line has been [4]. Its thresholds stop growing with the
buffer: more room is there to take a longer burst, not to hold a longer line. **Fair queueing** keeps a line for
each flow and serves them in turn [5]:

```python
{{#include ../capstone/network/queues.py:queues}}
```

## Routing

Each router works out shortest paths with Dijkstra's algorithm. When a link is cut, the packets
sent into it are lost until the routers find out, half a second later:

```python
{{#include ../capstone/network/links.py:route}}
```

## The sender

The sender follows Stage 20's Reno, with NewReno's way of repairing several losses [2] and TCP's
retransmission timer [3], or else holds back as soon as the round trip shows a queue.
The receiver acknowledges every packet with the number of the first it is missing, so three
acknowledgements with the same number mean that one has gone astray:

```python
{{#include ../capstone/network/transport.py:control}}
```

## What it does

**Loss on the radio link** costs far more than the packets lost, because Reno takes each as a
sign of a full queue. One user, Mbit/s of the 4.8 the backbone carries:

| Loss | No retries | 3 retries |
|---|---|---|
| 0 % | 4.71 | 4.71 |
| 0.1 % | 4.47 | 4.71 |
| 1 % | 2.11 | 4.71 |
| 5 % | 0.71 | 4.71 |
| 20 % | 0.11 | 4.26 |

**A larger buffer** buys Reno nothing but delay. Two users with the same control:

| Places | Control | A | C | A's round trip |
|---|---|---|---|---|
| 10 | Reno | 2.17 | 2.20 | 74 ms |
| 10 | delay | 2.79 | 2.01 | 77 ms |
| 30 | Reno | 2.30 | 2.37 | 108 ms |
| 30 | delay | 2.70 | 2.10 | 80 ms |
| 200 | Reno | 2.47 | 2.33 | 404 ms |
| 200 | delay | 2.70 | 2.10 | 80 ms |

The delay-based users do not share quite evenly: the second to start measures its shortest
round trip while the first one's packets are already queued.

**One of each**, with one line in each router, is no contest: the delay-based sender backs off
when a queue appears, and Reno takes the room it leaves. The routers can change that:

| Places | Queue | Reno | delay | Round trip of delay |
|---|---|---|---|---|
| 30 | one line | 3.80 | 0.93 | 99 ms |
| 30 | early drop | 2.36 | 1.92 | 75 ms |
| 30 | fair | 2.36 | 2.41 | 80 ms |
| 200 | one line | 4.38 | 0.42 | 268 ms |
| 200 | early drop | 2.39 | 1.94 | 75 ms |
| 200 | fair | 2.40 | 2.40 | 80 ms |

Rates are in Mbit/s; here the delay-based user starts first. Fair queues settle it whatever the
senders do and however large the buffer: each has a line of its own, so Reno's long queue
delays only Reno. Early drop gets the delay-based sender most of the way with one line, and
with a large buffer as with a small one. Were its thresholds a sixth and a half of the buffer,
with 200 places the delay-based sender would get 0.68 Mbit/s, at a round trip of 120 ms.

## In real systems

Real routers combine the two, as in FQ-CoDel, which also judges a queue by how long packets wait
in it and not by their number. Marking a packet can stand in for dropping it. Congestion control that watches delay or the delivery rate,
selective acknowledgements and ready-made backup routes all help.

## Testing

The tests in `capstone/network/` check that one user fills the slowest link, that packets arrive
once and in order, that two alike share, that radio loss costs rate and retries restore it, the
bloated round trip, the starved sender, that fair queues give it back its half, that early drops
keep the queue short however large the buffer, and that traffic goes round a cut link.

## Assumptions and choices

- Packets are 1500 bytes, and an acknowledgement is a twentieth of that.
- Each retry of a radio link is as likely to be lost as the first try.
- The radio link also loses acknowledgements, less often as they are shorter.
- Routers learn of a cut all at once, not by passing the news along.

## Not implemented

- Selective acknowledgements, and the rest of TCP: opening, closing and flow control.
- Routing protocols' own messages.
- Marking packets instead of dropping them, and queues judged by waiting time.

## References

1. J. F. Kurose and K. W. Ross, *Computer Networking: A Top-Down Approach*, 8th ed., Pearson, 2021.
2. S. Floyd, T. Henderson and A. Gurtov, *The NewReno Modification to TCP's Fast Recovery Algorithm*, RFC 6582, 2012. [rfc-editor.org](https://www.rfc-editor.org/rfc/rfc6582)
3. V. Paxson, M. Allman, J. Chu and M. Sargent, *Computing TCP's Retransmission Timer*, RFC 6298, 2011. [rfc-editor.org](https://www.rfc-editor.org/rfc/rfc6298)
4. S. Floyd and V. Jacobson, "Random early detection gateways for congestion avoidance", *IEEE/ACM Transactions on Networking*, vol. 1, pp. 397–413, 1993. [doi:10.1109/90.251892](https://doi.org/10.1109/90.251892)
5. A. Demers, S. Keshav and S. Shenker, "Analysis and simulation of a fair queueing algorithm", *ACM SIGCOMM*, pp. 1–12, 1989. [doi:10.1145/75246.75248](https://doi.org/10.1145/75246.75248)
