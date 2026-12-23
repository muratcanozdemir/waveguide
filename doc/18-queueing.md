# Stage 18 — Queueing

**Goal:** Say how long packets wait, and how many are lost, when they share a link.

**Topics:** arrivals and service, Little's law, the M/M/1 queue, the Pollaczek–Khinchine formula, finite buffers and loss.

**Depends on:** Stages 8 and 16.

## Checklist

- [ ] Apply Little's law
- [ ] Work out the delay of an M/M/1 queue, and say what happens near full load
- [ ] Say what irregular service times cost
- [ ] Relate the size of a buffer to loss and delay

## Why there is a queue

A network that reserved a path for each conversation would leave it idle whenever nobody spoke. A **packet** network instead cuts data into pieces, and each link sends whichever piece is next. When two arrive together, one waits. The links are used far better, and the price is a delay that changes from packet to packet [1].

Let packets arrive at $\lambda$ a second, and let the link send $\mu$ a second when it has something to send. The **load** $\rho = \lambda / \mu$ is the fraction of time it is busy.

## Little's law

Whatever the arrivals and the service look like, in a system that does not grow without end [2]

$$N = \lambda T$$

The mean number present is the arrival rate times the mean time each spends inside. It holds for a queue, a whole router, or a window of unacknowledged packets (Stage 20).

## The M/M/1 queue

Take Poisson arrivals, as in Stage 16, service times with an exponential distribution, one server and room for everyone. Then $n$ are present with probability $(1 - \rho)\rho^n$, and [1], [3]

$$N = \frac{\rho}{1 - \rho}, \qquad T = \frac{1}{\mu - \lambda}$$

The delay does not grow in proportion to the load. From half full to 95 % full it grows tenfold, and at $\rho = 1$ it has no limit. A network engineer who fills a link to the brim buys delay.

## Irregular service

If service times have mean $E[S]$ and variance $\sigma^2$ but any distribution, the mean wait before service is given by **Pollaczek and Khinchine's** formula [3], [4]:

$$W = \frac{\lambda (\sigma^2 + E[S]^2)}{2 (1 - \rho)}$$

Exponential service has $\sigma^2 = E[S]^2$. Service that always takes the same time has $\sigma^2 = 0$ and waits half as long. A mix of very short and very long packets waits longer.

## Finite buffers

A real router has room for only so many packets. With $K$ places, counting the one being sent, the M/M/1/K queue is full with probability [1]

$$P_K = \frac{\rho^K (1 - \rho)}{1 - \rho^{K+1}}, \qquad P_K = \frac{1}{K + 1} \text{ when } \rho = 1$$

and that is the fraction of packets it turns away. A bigger buffer loses fewer, and makes those it keeps wait longer.

## The code

```python
{{#include ../implementations/stage18_queueing/signals.py:formulas}}
```

A queue that serves in order of arrival can also be followed packet by packet, which checks the formulas and works for any arrivals:

```python
{{#include ../implementations/stage18_queueing/signals.py:simulate}}
```

## Worked example

A link sends 1000 packets a second and 800 arrive each second, with exponential service times.

1. The load is $\rho = 0.8$.
2. There are $0.8 / 0.2 = 4$ packets present on average.
3. Each spends $1 / (1000 - 800) = 5$ ms, as Little's law confirms: $800 \times 0.005 = 4$. Of that, 4 ms is waiting.
4. At 950 arrivals a second, 19 packets are present and each spends 20 ms.
5. If every packet took exactly 1 ms to send, the wait at 800 a second would be 2 ms, not 4.

## Exercises

One for each item on the checklist. Try it before opening the solution.

**1.** A router holds 30 packets on average and forwards 6000 a second. How long does a packet spend in it?

<details>
<summary>Solution</summary>

$T = N / \lambda = 30 / 6000 = 5$ ms.

</details>

**2.** A 10 Mbit/s link carries packets whose lengths are exponential with mean 10 000 bits. At what load is the mean delay 10 ms?

<details>
<summary>Solution</summary>

$\mu = 1000$ a second, and $1 / (1000 - \lambda) = 0.01$ gives $\lambda = 900$: a load of 0.9. Without queueing the delay would be 1 ms.

</details>

**3.** On a 10 Mbit/s link, 1000 packets a second arrive, half of them 100 bytes long and half 1500. How long do they wait?

<details>
<summary>Solution</summary>

They take 0.08 ms or 1.2 ms: mean 0.64 ms, variance $0.56^2 = 0.3136$ ms². With $\rho = 0.64$, $W = 1000 (0.3136 + 0.4096) \cdot 10^{-6} / (2 \times 0.36) \approx 1.0$ ms.

</details>

**4.** A queue with 4 places is offered a load of 1. What fraction of packets is lost?

<details>
<summary>Solution</summary>

All five states, 0 to 4, are equally likely, so $1/5$.

</details>

## Interactive demo

Open the [Stage 18 demo](demos/lab/index.html?path=stage18_queueing/demo.ipynb) to raise the load on a simulated queue and give it more or less room.

## Implementation

The functions are in `implementations/stage18_queueing/signals.py`, and the tests in `tests/test_stage18_queueing.py`.

```python
{{#include ../implementations/stage18_queueing/signals.py}}
```

## References

1. D. Bertsekas and R. Gallager, *Data Networks*, 2nd ed., Prentice Hall, 1992. Chapter 3.
2. J. D. C. Little, "A proof for the queuing formula: L = λW", *Operations Research*, vol. 9, pp. 383–387, 1961. [doi:10.1287/opre.9.3.383](https://doi.org/10.1287/opre.9.3.383)
3. L. Kleinrock, *Queueing Systems, Volume 1: Theory*, Wiley, 1975.
4. D. G. Kendall, "Stochastic processes occurring in the theory of queues and their analysis by the method of the imbedded Markov chain", *The Annals of Mathematical Statistics*, vol. 24, pp. 338–354, 1953. [doi:10.1214/aoms/1177728975](https://doi.org/10.1214/aoms/1177728975)
