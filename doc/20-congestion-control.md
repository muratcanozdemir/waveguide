# Stage 20 — Congestion control

**Goal:** Let senders that cannot see the network share it without swamping it.

**Topics:** windows and the bandwidth–delay product, slow start, additive increase and multiplicative decrease, fairness, throughput under loss, delay-based control, buffers that are too large.

**Depends on:** Stages 15, 18 and 19.

## Checklist

- [ ] Work out the window that fills a path
- [ ] Trace slow start and congestion avoidance
- [ ] Say why additive increase and multiplicative decrease share fairly
- [ ] Estimate throughput from the loss rate

## Windows

A sender of Stage 15 may have a **window** of packets on the way, unacknowledged. An acknowledgement returns after a round trip $R$, so it sends at most $W / R$ packets a second. To keep a path of capacity $C$ busy the window must be at least $CR$, the **bandwidth–delay product**. Anything beyond that waits in a queue.

No one tells the sender what $C$ is, or how many others share it. When all of them send too much, queues overflow, the lost packets are sent again, and the network can spend its time carrying copies: **congestion collapse** [1].

```python
{{#include ../implementations/stage20_congestion/signals.py:window}}
```

## Slow start and congestion avoidance

TCP takes a lost packet as the sign of a full queue [1], [2]:

- **Slow start:** from a window of one, grow by one packet for every acknowledgement, which doubles the window each round trip, up to a **threshold**.
- **Congestion avoidance:** above it, grow by one packet a round trip.
- **A loss seen from three repeated acknowledgements:** send the missing packet, and halve the window.
- **A timeout:** nothing is getting through, so start again from one.

```python
{{#include ../implementations/stage20_congestion/signals.py:reno}}
```

## Why halve, and why add

Put two senders on a link and tell both whenever it is full. Adding the same to each leaves the difference between their windows as it was. Halving both halves the difference. So **additive increase with multiplicative decrease** brings them to equal shares from any start [3]. Adding to grow and subtracting to shrink never does, and neither does multiplying both ways.

```python
{{#include ../implementations/stage20_congestion/signals.py:aimd}}
```

**Jain's index**, $(\sum x_i)^2 / (n \sum x_i^2)$, puts a number on it: 1 for equal shares, $1/n$ when one of $n$ takes all [3].

## Throughput under loss

A window that grows by one a round trip and halves on each loss traces a saw-tooth. If packets are lost at random with probability $p$, its mean rate is close to [4]

$$\text{rate} \approx \frac{\text{packet size}}{R} \sqrt{\frac{3}{2p}}$$

Loss that has nothing to do with congestion, as on a radio link, still halves the window. That is one reason wireless links retry what they lose (Stages 15 and 16) instead of leaving it to TCP. A long round trip costs as well, so flows over different distances do not share equally.

## Delay instead of loss

A sender that waits for loss fills the buffer before it backs off, so the larger the buffer, the longer every packet waits: **bufferbloat** [5]. A sender can watch the round trip instead. When it rises above the shortest ever seen, a queue is forming. TCP Vegas [6] does this, and BBR estimates the path's capacity and round trip to the same end [7]. A sender that backs off early gets the smaller share next to one that does not.

## Worked example

Trace Reno with a threshold of 16, losing a packet in the tenth round trip.

1. Slow start: 1, 2, 4, 8, 16.
2. Congestion avoidance: 17, 18, 19, 20, 21.
3. The loss comes at 21, so the window and the threshold become 10.5.
4. It goes on 11.5, 12.5, 13.5.

## Exercises

One for each item on the checklist. Try it before opening the solution.

**1.** What window, in packets of 1500 bytes, fills a 100 Mbit/s path with a round trip of 80 ms?

<details>
<summary>Solution</summary>

$10^8 \times 0.08 = 8 \cdot 10^6$ bits, which is 667 packets of 12 000 bits.

</details>

**2.** With a threshold of 8, a loss is seen in the seventh round trip. What are the first nine windows?

<details>
<summary>Solution</summary>

1, 2, 4, 8, 9, 10, 11, 5.5, 6.5.

</details>

**3.** Two senders have windows of 10 and 30 on a path that holds 40. What are they after one round of increase and the halving that follows?

<details>
<summary>Solution</summary>

11 and 31 overflow, so 5.5 and 15.5. The difference has gone from 20 to 10.

</details>

**4.** Packets are 1500 bytes and the round trip is 100 ms. What does Reno reach with a loss rate of 1 %, and of 0.01 %?

<details>
<summary>Solution</summary>

$\frac{12000}{0.1} \sqrt{150} \approx 1.47$ Mbit/s, and ten times that, 14.7 Mbit/s: a hundredth of the loss is ten times the rate.

</details>

## Interactive demo

Open the [Stage 20 demo](demos/lab/index.html?path=stage20_congestion/demo.ipynb) to draw Reno's saw-tooth and try other ways of sharing a link.

## Implementation

The functions are in `implementations/stage20_congestion/signals.py`, and the tests in `tests/test_stage20_congestion.py`.

```python
{{#include ../implementations/stage20_congestion/signals.py}}
```

## References

1. V. Jacobson, "Congestion avoidance and control", *ACM SIGCOMM*, pp. 314–329, 1988. [doi:10.1145/52324.52356](https://doi.org/10.1145/52324.52356)
2. M. Allman, V. Paxson and E. Blanton, *TCP Congestion Control*, RFC 5681, 2009. [rfc-editor.org](https://www.rfc-editor.org/rfc/rfc5681)
3. D.-M. Chiu and R. Jain, "Analysis of the increase and decrease algorithms for congestion avoidance in computer networks", *Computer Networks and ISDN Systems*, vol. 17, pp. 1–14, 1989. [doi:10.1016/0169-7552(89)90019-6](https://doi.org/10.1016/0169-7552(89)90019-6)
4. M. Mathis, J. Semke, J. Mahdavi and T. Ott, "The macroscopic behavior of the TCP congestion avoidance algorithm", *ACM SIGCOMM Computer Communication Review*, vol. 27, pp. 67–82, 1997. [doi:10.1145/263932.264023](https://doi.org/10.1145/263932.264023)
5. J. Gettys and K. Nichols, "Bufferbloat: dark buffers in the Internet", *Communications of the ACM*, vol. 55, pp. 57–65, 2012. [doi:10.1145/2063176.2063196](https://doi.org/10.1145/2063176.2063196)
6. L. S. Brakmo and L. L. Peterson, "TCP Vegas: end to end congestion avoidance on a global Internet", *IEEE Journal on Selected Areas in Communications*, vol. 13, pp. 1465–1480, 1995. [doi:10.1109/49.464716](https://doi.org/10.1109/49.464716)
7. N. Cardwell, Y. Cheng, C. S. Gunn, S. H. Yeganeh and V. Jacobson, "BBR: congestion-based congestion control", *Communications of the ACM*, vol. 60, pp. 58–66, 2017. [doi:10.1145/3009824](https://doi.org/10.1145/3009824)
