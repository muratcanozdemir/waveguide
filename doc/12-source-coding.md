# Stage 12 — Source coding

**Goal:** Represent information in as few bits as possible.

**Topics:** quantisation, PCM, companding, entropy, prefix codes, Huffman coding, Lempel-Ziv compression.

**Depends on:** Stages 6 and 8.

## Checklist

- [ ] Compute the entropy of a source
- [ ] Build a Huffman code and find its mean length
- [ ] Find the bit rate and quantisation noise of PCM
- [ ] Compress a string with Lempel-Ziv-Welch

## From samples to bits

Sampling (Stage 6) gives numbers of unlimited precision. A **quantiser** rounds each to one of $2^b$ levels, and sending those is **pulse-code modulation** (PCM). For a signal that fills the range evenly, the signal to quantisation noise ratio is about $6.02\,b$ dB; a full-scale sine gets $6.02\,b + 1.76$ dB [1]. Each extra bit buys 6 dB.

Speech is mostly quiet. **Companding** compresses the amplitude before a uniform quantiser and expands it afterwards, giving quiet samples finer steps. Telephony's G.711 uses 8 bits at 8 kHz with a logarithmic law, µ-law or A-law [2].

## Entropy

A source that emits symbol $i$ with probability $p_i$ has **entropy** [3, 4]

$$H = -\sum_i p_i \log_2 p_i \quad \text{bits per symbol}$$

It is the average surprise, largest when all symbols are equally likely. Shannon's **source coding theorem** says that no lossless code can average fewer than $H$ bits per symbol, and that coding long blocks can come as close as you like [3].

## Huffman coding

A **prefix code** gives no symbol a codeword that begins another, so a bit stream splits in only one way. Frequent symbols should get short words. **Huffman's algorithm** repeatedly merges the two least likely symbols into one and reads the codewords off the resulting tree [5]. It is the best possible prefix code, with mean length $L$ satisfying $H \le L < H + 1$. **Arithmetic coding** removes the up to one bit of waste by coding a whole message as a single number [4].

## Lempel-Ziv

Huffman needs the probabilities in advance. Lempel-Ziv methods learn them from the data [6]. **LZW** keeps a dictionary of strings, sends the index of the longest one that matches, and adds that string plus the next symbol [7]. The decoder builds the same dictionary from the indices, so it is never sent. GIF uses LZW; ZIP and PNG use its sibling LZ77 followed by Huffman coding.

All of the above is **lossless**. Audio and video codecs also discard what the ear or eye will not miss, which saves far more.

## Worked example

Code a source with five symbols, A to E, of probabilities 0.35, 0.25, 0.20, 0.12 and 0.08. Huffman merges the two smallest until one is left:

| Step | Merge | What is left |
|---|---|---|
| 1 | E (0.08) + D (0.12) = 0.20 | 0.35, 0.25, 0.20 (C), 0.20 (DE) |
| 2 | C (0.20) + DE (0.20) = 0.40 | 0.40 (CDE), 0.35, 0.25 |
| 3 | B (0.25) + A (0.35) = 0.60 | 0.60 (AB), 0.40 (CDE) |
| 4 | CDE (0.40) + AB (0.60) = 1 | done |

A symbol's length is the number of merges it went through: 2 bits for A, B and C, 3 for D and E. The mean is $2 + 0.12 + 0.08 = 2.2$ bits, against an entropy of 2.15 and 3 bits for a fixed length.

Now LZW on `ABABAB`, with single bytes already in the dictionary:

| Longest match | Index sent | Added |
|---|---|---|
| A | 65 | AB = 256 |
| B | 66 | BA = 257 |
| AB | 256 | ABA = 258 |
| AB | 256 | |

Six characters became four indices, and the matches grow as the text repeats.

## Exercises

One for each item on the checklist. Try it before opening the solution.

**1.** Find the entropy of a source with probabilities $1/2, 1/4, 1/8, 1/8$.

<details>
<summary>Solution</summary>

$H = \tfrac12 \cdot 1 + \tfrac14 \cdot 2 + 2 \cdot \tfrac18 \cdot 3 = 1.75$ bits.

</details>

**2.** Build a Huffman code for probabilities 0.4, 0.3, 0.2 and 0.1.

<details>
<summary>Solution</summary>

Merge 0.1 and 0.2, then that 0.3 with the other 0.3, then with 0.4. The lengths are 1, 2, 3 and 3, so $L = 1.9$ bits against an entropy of 1.85 bits.

</details>

**3.** Find the bit rate of G.711, and the quantisation SNR of a full-scale sine in 16-bit audio.

<details>
<summary>Solution</summary>

$8000 \cdot 8 = 64$ kbit/s. $6.02 \cdot 16 + 1.76 \approx 98$ dB.

</details>

**4.** Encode ABABABA with LZW, starting from single bytes (A is 65, B is 66).

<details>
<summary>Solution</summary>

65, 66, 256, 258: A, B, then AB, then ABA. The last index names a string that the decoder is still building when it arrives.

</details>

## Interactive demo

Open the [Stage 12 demo](demos/lab/index.html?path=stage12_source_coding/demo.ipynb) to try quantisation, companding, Huffman coding and compression.

## Implementation

The functions below are in `implementations/stage12_source_coding/signals.py`, and the tests are in `tests/test_stage12_source_coding.py`.

```python
{{#include ../implementations/stage12_source_coding/signals.py}}
```

## References

1. W. R. Bennett, "Spectra of quantized signals", *Bell System Technical Journal*, vol. 27, pp. 446–472, 1948. [doi:10.1002/j.1538-7305.1948.tb01340.x](https://doi.org/10.1002/j.1538-7305.1948.tb01340.x)
2. ITU-T Recommendation G.711, *Pulse code modulation (PCM) of voice frequencies*, 1988.
3. C. E. Shannon, "A mathematical theory of communication", *Bell System Technical Journal*, vol. 27, pp. 379–423, 1948. [doi:10.1002/j.1538-7305.1948.tb01338.x](https://doi.org/10.1002/j.1538-7305.1948.tb01338.x)
4. T. M. Cover and J. A. Thomas, *Elements of Information Theory*, 2nd ed., Wiley, 2006. Chapters 2, 5 and 13. [doi:10.1002/047174882X](https://doi.org/10.1002/047174882X)
5. D. A. Huffman, "A method for the construction of minimum-redundancy codes", *Proceedings of the IRE*, vol. 40, pp. 1098–1101, 1952. [doi:10.1109/JRPROC.1952.273898](https://doi.org/10.1109/JRPROC.1952.273898)
6. J. Ziv and A. Lempel, "Compression of individual sequences via variable-rate coding", *IEEE Transactions on Information Theory*, vol. 24, pp. 530–536, 1978. [doi:10.1109/TIT.1978.1055934](https://doi.org/10.1109/TIT.1978.1055934)
7. T. A. Welch, "A technique for high-performance data compression", *Computer*, vol. 17, no. 6, pp. 8–19, 1984. [doi:10.1109/MC.1984.1659158](https://doi.org/10.1109/MC.1984.1659158)
