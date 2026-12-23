# Stage 15 — Error detection and retransmission

**Goal:** Make a link reliable: notice damaged frames and send them again.

**Topics:** framing, parity and checksums, cyclic redundancy check, frame error rate, stop-and-wait, go-back-N, selective repeat, hybrid ARQ.

**Depends on:** Stage 14.

## Checklist

- [ ] Compute a CRC by hand
- [ ] Find a frame error rate from a bit error rate
- [ ] Explain why stop-and-wait wastes a long link, and size a window
- [ ] Compare go-back-N with selective repeat

## Detecting errors

The data link layer sends **frames**, each with a check field. A single **parity** bit catches any odd number of errors. The **cyclic redundancy check** (CRC) is far stronger for a few bytes [1]. Read the frame as a polynomial over GF(2), multiply by $x^r$, and send as check bits the remainder after dividing by a generator $g(x)$ of degree $r$. The receiver divides the whole frame: a nonzero remainder means damage.

An error goes unnoticed only if the error pattern is itself a multiple of $g$. So a CRC catches [1, 2]

- every burst no longer than $r$ bits, if $g$ has a constant term,
- every odd number of errors, if $x + 1$ divides $g$,
- all but about $2^{-r}$ of longer random damage.

Ethernet uses a 32-bit CRC. A CRC guards against accidents, not against tampering: anyone can recompute it.

If bits fail independently with probability $p_b$, a frame of $n$ bits fails with probability $p = 1 - (1 - p_b)^n$.

## Automatic repeat request

In **ARQ** the receiver acknowledges good frames and the sender repeats the others [3]. Let $a$ be the one-way delay measured in frame times, so that an acknowledgement returns $1 + 2a$ frame times after sending starts. With frame error rate $p$ and a window of $N$ frames at least $1 + 2a$:

| Scheme | The sender | Efficiency |
|---|---|---|
| stop-and-wait | sends one frame and waits | $(1 - p)/(1 + 2a)$ |
| go-back-N | keeps sending; after a loss, repeats from it | $(1 - p)/(1 + 2ap)$ |
| selective repeat | repeats only what was lost | $1 - p$ |

A window smaller than $1 + 2a$ leaves the link idle while the sender waits, whatever the scheme. Selective repeat is the best, and needs the receiver to store frames that arrive out of order [3, 4].

**Hybrid ARQ** keeps the damaged frame and combines it with the repeat, so each attempt adds energy or new check bits. Mobile networks do this; the [adaptive link](capstone-adaptive.md) builds it.

## Worked example

A 5 Mbit/s link has a one-way delay of 20 ms, carries 1500-byte frames and has a bit error rate of $10^{-6}$.

1. A frame takes $12{,}000/5 \cdot 10^6 = 2.4$ ms, so $a = 20/2.4 \approx 8.33$.
2. The round trip is $1 + 2a \approx 17.7$ frame times. The window must be at least 18 frames.
3. The frame error rate is $p = 1 - (1 - 10^{-6})^{12000} \approx 0.012$.
4. Efficiencies: stop-and-wait $(1 - p)/17.7 \approx 0.056$, go-back-N $(1 - p)/(1 + 2ap) \approx 0.82$, selective repeat $1 - p \approx 0.99$.

Stop-and-wait gets 280 kbit/s out of a 5 Mbit/s link, and errors are hardly the reason: the waiting is.

## Exercises

One for each item on the checklist. Try it before opening the solution.

**1.** Find the CRC of 1101 with $g(x) = x^3 + x + 1$.

<details>
<summary>Solution</summary>

Divide 1101000 by 1011 with XOR. The remainder is 001, so the frame sent is 1101001.

</details>

**2.** A 12,000-bit frame crosses a link with a bit error rate of $10^{-5}$. How often does it fail?

<details>
<summary>Solution</summary>

$1 - (1 - 10^{-5})^{12000} \approx 0.11$.

</details>

**3.** A satellite link has a one-way delay of 270 ms and sends 10 kbit frames at 1 Mbit/s. Find the error-free efficiency of stop-and-wait, and the window that fills the link.

<details>
<summary>Solution</summary>

A frame takes 10 ms, so $a = 27$. Stop-and-wait reaches $1/55 \approx 1.8$ %. A window of 55 frames fills the link.

</details>

**4.** On that link with $p = 0.1$, compare go-back-N and selective repeat.

<details>
<summary>Solution</summary>

Go-back-N reaches $0.9/(1 + 5.4) \approx 0.14$, selective repeat 0.9. On long links each loss costs go-back-N a whole round trip of frames.

</details>

## Interactive demo

Open the [Stage 15 demo](demos/lab/index.html?path=stage15_link_reliability/demo.ipynb) to see which damage a CRC catches, and how the three schemes behave with delay and loss.

## Implementation

The functions below are in `implementations/stage15_link_reliability/signals.py`, and the tests are in `tests/test_stage15_link_reliability.py`.

```python
{{#include ../implementations/stage15_link_reliability/signals.py}}
```

## References

1. W. W. Peterson and D. T. Brown, "Cyclic codes for error detection", *Proceedings of the IRE*, vol. 49, pp. 228–235, 1961. [doi:10.1109/JRPROC.1961.287814](https://doi.org/10.1109/JRPROC.1961.287814)
2. P. Koopman and T. Chakravarty, "Cyclic redundancy code (CRC) polynomial selection for embedded networks", *International Conference on Dependable Systems and Networks*, 2004. [doi:10.1109/DSN.2004.1311885](https://doi.org/10.1109/DSN.2004.1311885)
3. D. Bertsekas and R. Gallager, *Data Networks*, 2nd ed., Prentice Hall, 1992. Chapter 2.
4. W. Stallings, *Data and Computer Communications*, 10th ed., Pearson, 2013.
