# Stage 16 — Random access

**Goal:** Let many stations share one medium without anyone handing out turns.

**Topics:** shared media, ALOHA and slotted ALOHA, offered load and throughput, carrier sense (CSMA), collision detection, collision avoidance, binary exponential backoff, hidden terminals, RTS/CTS.

**Depends on:** Stages 8 and 15.

## Checklist

- [ ] Derive the throughput of ALOHA and of slotted ALOHA
- [ ] Say when listening before sending helps, and when it does not
- [ ] Explain why Ethernet needs a shortest frame length
- [ ] Draw backoff windows and follow them through a collision
- [ ] Describe the hidden terminal problem and what RTS/CTS does about it

## The problem

Stage 15 had one sender on a link. On a radio channel or a shared cable there are many, and two that send at once destroy both frames: a **collision**. A scheduler can hand out turns, as a cellular base station does (Stage 17). But when stations send rarely and unpredictably, most turns would go unused. **Random access** lets each station send when it has something, and repairs collisions afterwards [1].

Count time in **frame times**, the time one frame takes to send. The **offered load** $G$ is the mean number of transmissions begun per frame time, repeats included. The **throughput** $S$ is the fraction of time that carries frames which arrive whole.

## ALOHA

In **ALOHA**, a station sends as soon as it has a frame [2]. If no acknowledgement comes back, it waits a random time and sends again.

Model the starts of all transmissions as a **Poisson process**: the number that begin in $t$ frame times is $k$ with probability $(Gt)^k e^{-Gt}/k!$. A frame survives if nobody else starts from one frame time before it to one frame time after, a **vulnerable period** of two frame times:

$$S = G \cdot P(\text{no other start in 2 frame times}) = G e^{-2G}$$

The best is at $G = 1/2$, where $S = 1/2e \approx 0.184$.

**Slotted ALOHA** allows starts only at the boundaries of slots one frame long. Frames then overlap entirely or not at all, the vulnerable period halves, and $S = G e^{-G}$, at most $1/e \approx 0.368$ at $G = 1$ [3].

Beyond the peak, more load means *less* gets through. Collisions cause repeats, repeats add load, and without a longer wait the system locks up.

## Listen before you talk

With **carrier sense multiple access** (CSMA), a station listens first and stays silent while the medium is busy [4]. Collisions still happen, because a transmission takes time to be heard. Let $a$ be that propagation delay in frame times. A station that finds the medium busy may wait a random time before listening again (**non-persistent**) or send the moment it falls idle (**1-persistent**, which collides whenever two were waiting). For non-persistent CSMA [4]

$$S_\text{unslotted} = \frac{G e^{-aG}}{G(1 + 2a) + e^{-aG}}, \qquad S_\text{slotted} = \frac{a G e^{-aG}}{1 - e^{-aG} + a}$$

At $a = 0.01$ the unslotted form reaches about 0.82, far above ALOHA. At $a = 1$ the news of a transmission arrives too late to matter, and it reaches only 0.14, worse than ALOHA. **Carrier sense helps when the medium is short compared with a frame.**

## Collision detection

On a cable a station can also listen *while* sending, and stop as soon as it hears a collision: **CSMA/CD**, the original Ethernet [5]. A collision then wastes little. But news of one may take a round trip, $2a$ frame times, to get back. A frame must therefore last at least that long, or its sender has finished before it learns of the damage. 10 Mbit/s Ethernet fixes the longest round trip at 51.2 µs, and so the shortest frame at $10^7 \times 51.2 \cdot 10^{-6} = 512$ bits, or 64 bytes.

Ethernet's answer to repeated collisions is **binary exponential backoff**: after the $n$th collision, wait a random number of slots from $0$ to $2^n - 1$. The busier the medium, the more the stations spread out [5].

## Wi-Fi: collision avoidance

A radio cannot hear others over its own transmission, so Wi-Fi does not detect collisions. It tries to **avoid** them, with the **distributed coordination function** (CSMA/CA):

1. Draw a random number of slots from a **contention window** of size $W$.
2. Count down while the medium is idle, and freeze while it is busy.
3. At zero, send. The receiver answers with an acknowledgement after a short gap (**SIFS**), which nobody else may use, since they must wait the longer **DIFS**.
4. No acknowledgement means a collision: double $W$, up to a limit, and draw again. After a success, start again from the smallest $W$.

### Bianchi's model

When all $n$ stations always have a frame to send, let $\tau$ be the chance that a station sends in a given slot. A transmission collides if any other station sends in the same slot [6]:

$$p = 1 - (1 - \tau)^{n-1}$$

With a smallest window $W$ that may double $m$ times, the backoff gives a second relation [6]:

$$\tau = \frac{2}{1 + W + pW \sum_{i=0}^{m-1} (2p)^i}$$

The two are solved together. A slot is then idle, a success or a collision, each with its own length, and the throughput is the payload time per mean slot time. With the values of the code below, the model gives 0.85 for two stations and 0.61 for fifty, and a simulation of the backoff agrees within 1 %.

## Hidden terminals and RTS/CTS

Two stations may both reach an access point but not each other. Each senses an idle medium and sends, and the frames collide at the receiver: the **hidden terminal** problem [7]. Carrier sense protects the sender's neighbourhood, but damage happens at the receiver's.

With **RTS/CTS**, the sender first sends a short *request to send*, and the receiver answers *clear to send*. Every station that hears either one stays silent for the announced duration, and hidden stations hear the CTS [7]. A collision now costs only a short RTS. The price is two extra frames on every success, so it pays for long frames and crowded cells, and costs for short ones.

## Worked example

Put two stations with the code's values through Bianchi's model: $W = 32$, $m = 5$, a slot of 50 µs, a success of 8982 µs, a collision of 8713 µs and a payload of 8184 µs.

1. Solving the two equations gives $\tau \approx 0.057$, and with two stations $p = \tau$.
2. A slot is idle with probability $(1 - \tau)^2 \approx 0.889$, a success with $2\tau(1 - \tau) \approx 0.108$, and a collision with $\tau^2 \approx 0.0033$.
3. The mean slot lasts $0.889 \cdot 50 + 0.108 \cdot 8982 + 0.0033 \cdot 8713 \approx 1040$ µs.
4. The throughput is $0.108 \cdot 8184 / 1040 \approx 0.85$.

Nine slots in ten are idle, yet they cost little: an idle slot is 180 times shorter than a frame.

## Exercises

One for each item on the checklist. Try it before opening the solution.

**1.** A slotted ALOHA channel carries an offered load of $G = 2$. What fraction of slots succeed, are empty, and collide?

<details>
<summary>Solution</summary>

Success $G e^{-G} = 2e^{-2} \approx 0.27$. Empty $e^{-2} \approx 0.135$. The rest, $\approx 0.59$, are collisions: the channel is past its peak.

</details>

**2.** A 1000-bit frame is sent at 1 Mbit/s to a geostationary satellite and on to another station, a one-way delay of 270 ms. Is carrier sense worth using?

<details>
<summary>Solution</summary>

No. A frame takes 1 ms, so $a = 270$: what a station hears is 270 frames out of date. ALOHA was designed for such links.

</details>

**3.** A 100 Mbit/s Ethernet keeps the 64-byte shortest frame. What is the longest round trip it can allow?

<details>
<summary>Solution</summary>

$512 / 10^8 = 5.12$ µs, a tenth of the 10 Mbit/s figure. Faster Ethernet must be shorter, and today's full-duplex switched links do without CSMA/CD altogether.

</details>

**4.** Two stations have collided three times in a row under binary exponential backoff. What is the chance that they collide again?

<details>
<summary>Solution</summary>

Each draws from $0 \ldots 7$, so they pick the same slot with probability $1/8$.

</details>

**5.** A and C both send to B and cannot hear each other. Which frame of the RTS/CTS exchange silences C, and can a collision still happen?

<details>
<summary>Solution</summary>

B's CTS. C's own transmission can still collide with A's RTS, which C cannot hear, but only a short frame is lost.

</details>

## Interactive demo

Open the [Stage 16 demo](demos/lab/index.html?path=stage16_random_access/demo.ipynb) to load an ALOHA channel past its peak, change the propagation delay under carrier sense, and fill a Wi-Fi cell with stations.

## Implementation

The functions below are in `implementations/stage16_random_access/signals.py`, and the tests are in `tests/test_stage16_random_access.py`.

```python
{{#include ../implementations/stage16_random_access/signals.py}}
```

## References

1. D. Bertsekas and R. Gallager, *Data Networks*, 2nd ed., Prentice Hall, 1992. Chapter 4.
2. N. Abramson, "The ALOHA system: another alternative for computer communications", *AFIPS Fall Joint Computer Conference*, vol. 37, pp. 281–285, 1970. [doi:10.1145/1478462.1478502](https://doi.org/10.1145/1478462.1478502)
3. L. G. Roberts, "ALOHA packet system with and without slots and capture", *ACM SIGCOMM Computer Communication Review*, vol. 5, pp. 28–42, 1975. [doi:10.1145/1024916.1024920](https://doi.org/10.1145/1024916.1024920)
4. L. Kleinrock and F. A. Tobagi, "Packet switching in radio channels: Part I — carrier sense multiple-access modes and their throughput-delay characteristics", *IEEE Transactions on Communications*, vol. 23, pp. 1400–1416, 1975. [doi:10.1109/TCOM.1975.1092768](https://doi.org/10.1109/TCOM.1975.1092768)
5. R. M. Metcalfe and D. R. Boggs, "Ethernet: distributed packet switching for local computer networks", *Communications of the ACM*, vol. 19, pp. 395–404, 1976. [doi:10.1145/360248.360253](https://doi.org/10.1145/360248.360253)
6. G. Bianchi, "Performance analysis of the IEEE 802.11 distributed coordination function", *IEEE Journal on Selected Areas in Communications*, vol. 18, pp. 535–547, 2000. [doi:10.1109/49.840210](https://doi.org/10.1109/49.840210)
7. V. Bharghavan, A. Demers, S. Shenker and L. Zhang, "MACAW: a media access protocol for wireless LAN's", *ACM SIGCOMM*, pp. 212–225, 1994. [doi:10.1145/190314.190334](https://doi.org/10.1145/190314.190334)
