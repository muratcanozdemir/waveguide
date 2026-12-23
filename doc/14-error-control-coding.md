# Stage 14 — Error control coding

**Goal:** Add redundancy so that the receiver can correct errors.

**Topics:** Hamming distance, linear block codes, Hamming codes, finite fields, BCH and Reed-Solomon codes, erasures, convolutional codes, Viterbi decoding, interleaving, concatenation, coding gain.

**Depends on:** Stages 11 and 13.

## Checklist

- [ ] Say how many errors a code detects and corrects from its minimum distance
- [ ] Give the length and rate of the Hamming codes
- [ ] Decode a Hamming word from its syndrome
- [ ] Multiply in a finite field
- [ ] State what a Reed-Solomon code can correct
- [ ] Explain coding gain, and why coding helps more under fading

## Distance

A **block code** turns $k$ data symbols into $n$; its **rate** is $k/n$. The **Hamming distance** between two words is the number of places in which they differ, and the code's **minimum distance** $d$ is the smallest over all pairs of codewords [1]. Decoding to the nearest codeword then

- **detects** up to $d - 1$ errors,
- **corrects** up to $t = \lfloor (d - 1)/2 \rfloor$ errors,
- **fills** up to $d - 1$ **erasures**, places known to be unreliable.

No code can have $d > n - k + 1$, the **Singleton bound** [2].

## Linear codes

In a **linear** code the sum of two codewords is a codeword, so $d$ is the smallest weight of a nonzero one. A **generator matrix** $G$ makes codewords, $c = mG$, and a **parity-check matrix** $H$ tests them: $Hc^T = 0$ [2]. For received $r = c + e$ the **syndrome** $Hr^T = He^T$ depends only on the error. In binary all sums are modulo 2.

## Hamming codes

With $r$ check bits there are $2^r - 1$ nonzero syndromes. Make each the column of $H$ for one position, and any single error names itself [1]. This gives codes $(2^r - 1,\ 2^r - 1 - r)$ with $d = 3$: (7,4), (15,11), (31,26), and ever closer to rate 1.

One more parity bit over the whole word gives the **extended** code with $d = 4$. It corrects one error and *detects* two (**SECDED**), which is what ECC memory does.

## Finite fields

Stronger codes need arithmetic on symbols longer than a bit. The field **GF($2^m$)** has $2^m$ elements, written as $m$ bits and read as polynomials over GF(2) [2]. Addition is XOR. Multiplication is polynomial multiplication, reduced modulo a fixed **primitive polynomial**. Its root $\alpha$ has powers that run through every nonzero element, so multiplying is adding logarithms.

In GF(256) with $x^8 + x^4 + x^3 + x^2 + 1$, $\alpha = \texttt{0x02}$.

## BCH and Reed-Solomon codes

Read a word as a polynomial $c(x)$. A **cyclic code** makes every codeword a multiple of a **generator** $g(x)$. Choose $g$ to vanish at $\alpha, \alpha^2, \ldots, \alpha^{2t}$ and the minimum distance is at least $2t + 1$.

- **BCH codes** keep the codeword binary [3, 4]. The (15,7) code corrects any 2 bit errors.
- **Reed-Solomon codes** let each symbol be a whole field element, usually a byte [5]. With $n - k$ check symbols, $d = n - k + 1$, which meets the Singleton bound. They correct $e$ errors and $f$ erasures together if $2e + f \le n - k$.

A byte with one wrong bit or eight wrong bits is one symbol error, so Reed-Solomon codes suit **bursts**. They protect QR codes, CDs, DVB and deep-space links.

**Decoding** works on the syndromes $S_j = r(\alpha^j)$, all zero for a codeword [2].

1. The **Berlekamp-Massey** algorithm finds the shortest **error locator** polynomial that explains them [6, 7].
2. Its roots give the wrong positions (**Chien search**).
3. For Reed-Solomon, **Forney's formula** gives the wrong values [8]. Binary codes just flip the bits.

Known erasures start the locator, so each costs one check symbol where an unknown error costs two.

## Convolutional codes

A **convolutional code** has no blocks: each output depends on the last few input bits. Its states and transitions form a **trellis**, and the **Viterbi algorithm** finds the most likely path through it [9]. Using **soft** values rather than hard bit decisions is worth about 2 dB. The LDPC and polar codes of the [codes capstone](capstone-codes.md) go further.

## Interleaving and concatenation

Fading and interference make errors arrive together. An **interleaver** writes codewords as rows and sends them by columns, so a burst is shared between many words, a few errors each. A **concatenated** code puts an outer Reed-Solomon code around an inner convolutional one: the inner decoder fails in bursts, which the outer code is good at [10].

## Coding gain

**Coding gain** is the reduction in the $E_b/N_0$ needed for a target bit error rate, after paying for the extra bits. A rate-$R$ code leaves each channel bit only $R E_b$.

Over fading with interleaving, a code of minimum distance $d$ has to suffer about $d$ bad fades to fail (soft decisions), so BER falls like $1/\bar\gamma^d$ instead of $1/\bar\gamma$: coding provides **diversity**, and its gain is much larger than on AWGN [11].

## Worked example

The arithmetic is easiest to see in the small field GF(16), with $x^4 + x + 1$. Start at 1 and keep multiplying by $\alpha = x$, which shifts the bits left. When a 1 falls off the fourth place, replace $x^4$ by $x + 1$, that is, XOR with `0011`:

| $i$ | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| $\alpha^i$ | `0001` | `0010` | `0100` | `1000` | `0011` | `0110` | `1100` | `1011` |

| $i$ | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
|---|---|---|---|---|---|---|---|---|
| $\alpha^i$ | `0101` | `1010` | `0111` | `1110` | `1111` | `1101` | `1001` | `0001` |

All 15 nonzero elements appear once, and then the cycle repeats. So **add** by XOR, and **multiply** by adding exponents modulo 15: $\alpha^9 \cdot \alpha^{11} = \alpha^{20} = \alpha^5$.

### Decoding two bit errors

Take the (15,7) BCH code, $t = 2$. Since the code is linear, suppose the all-zero word was sent and bits $x^9$ and $x^2$ arrived wrong, so $r(x) = x^9 + x^2$. The decoder does not know this. It computes four syndromes, $S_j = r(\alpha^j) = \alpha^{9j} + \alpha^{2j}$, using the table:

$$S_1 = \alpha^{11}, \quad S_2 = \alpha^{7}, \quad S_3 = \alpha^{4}, \quad S_4 = \alpha^{14}$$

With errors at places $X_1$ and $X_2$ (here $\alpha^9$ and $\alpha^2$), the **error locator** $\Lambda(x) = (1 - X_1 x)(1 - X_2 x)$ has roots $1/X_1$ and $1/X_2$. Its coefficients satisfy $S_k = \Lambda_1 S_{k-1} + \Lambda_2 S_{k-2}$ (in this field minus is plus): each syndrome is predicted by those before it.

**Berlekamp-Massey** finds the shortest such rule. It goes through the syndromes one at a time. The **discrepancy** $\delta$ is the difference between the next syndrome and what the current rule predicts. If it is zero, keep the rule. If not, correct it with a shifted copy of an earlier rule that failed, scaled to cancel $\delta$:

| Step | Discrepancy $\delta$ | Rule $\Lambda(x)$ afterwards | Length |
|---|---|---|---|
| start | | $1$ | 0 |
| 1 | $S_1 = \alpha^{11}$ | $1 + \alpha^{11}x$ | 1 |
| 2 | $S_2 + \alpha^{11}S_1 = 0$ | unchanged | 1 |
| 3 | $S_3 + \alpha^{11}S_2 = \alpha^{7}$ | $1 + \alpha^{11}x + \alpha^{11}x^2$ | 2 |
| 4 | $S_4 + \alpha^{11}S_3 + \alpha^{11}S_2 = 0$ | unchanged | 2 |

In step 3 the earlier rule is the one from before step 1, which was 1 with discrepancy $\alpha^{11}$. Two steps have passed, so the correction is $(\delta/\alpha^{11})\,x^2 \cdot 1 = \alpha^{11}x^2$.

**Chien search** then tries all 15 elements in $\Lambda$. It is zero at $\alpha^6 = \alpha^{-9}$ and at $\alpha^{13} = \alpha^{-2}$, so the errors are at $x^9$ and $x^2$. Flipping those bits gives back the zero word.

### Finding a value: Reed-Solomon

With symbols, the decoder must also learn *what* was added. Take two check symbols and one error of value $e$ at place $X$. The syndromes are $S_1 = eX$ and $S_2 = eX^2$, so $X = S_2/S_1$ and $e = S_1/X$. If $S_1 = \alpha^{14}$ and $S_2 = \alpha^{8}$, then $X = \alpha^{8-14} = \alpha^{9}$ and $e = \alpha^{14-9} = \alpha^{5}$. Forney's formula does this for many errors at once.

## Exercises

One for each item on the checklist. Try it before opening the solution.

**1.** A code has $d = 5$. How many errors can it detect, correct, or fill as erasures?

<details>
<summary>Solution</summary>

Detect 4, correct 2, or fill 4 erasures.

</details>

**2.** Give the length, data bits and rate of the Hamming code with 4 check bits.

<details>
<summary>Solution</summary>

$n = 2^4 - 1 = 15$, $k = 11$, rate $11/15 \approx 0.73$.

</details>

**3.** With the (7,4) code below, 1011 is sent as 1011010. The second bit arrives wrong. Find the syndrome.

<details>
<summary>Solution</summary>

The word 1111010 gives syndrome 101, which is the column of $H$ for the second position, so that bit is flipped back.

</details>

**4.** Multiply `0x80` by `0x02` in the GF(256) above.

<details>
<summary>Solution</summary>

Shifting gives `0x100`, which does not fit in a byte. Subtracting (XOR) the polynomial `0x11D` leaves `0x1D`.

</details>

**5.** What can a (255,223) Reed-Solomon code correct? How long a burst of bits is it sure to correct?

<details>
<summary>Solution</summary>

16 byte errors, or 32 erasures. A burst of 121 bits touches at most 16 bytes; one of 122 can touch 17.

</details>

**6.** What does the rate of the Hamming (7,4) code cost in $E_b/N_0$ per channel bit, and why can the code still help much more under fading?

<details>
<summary>Solution</summary>

Each data bit's energy is spread over 7/4 channel bits, a cost of $10 \log_{10}(7/4) \approx 2.4$ dB, which error correction has to earn back. With interleaving over independent fades, a codeword fails only if several of its bits fade together, so BER falls with a higher power of $1/\bar\gamma$.

</details>

## Interactive demo

Open the [Stage 14 demo](demos/lab/index.html?path=stage14_error_control/demo.ipynb) to hit Hamming and Reed-Solomon codes with the same burst, and to compare coding gains.

## Implementation

The functions below are in `implementations/stage14_error_control/signals.py`, and the tests are in `tests/test_stage14_error_control.py`.

```python
{{#include ../implementations/stage14_error_control/signals.py}}
```

## References

1. R. W. Hamming, "Error detecting and error correcting codes", *Bell System Technical Journal*, vol. 29, pp. 147–160, 1950. [doi:10.1002/j.1538-7305.1950.tb00463.x](https://doi.org/10.1002/j.1538-7305.1950.tb00463.x)
2. S. Lin and D. J. Costello, *Error Control Coding*, 2nd ed., Pearson, 2004.
3. R. C. Bose and D. K. Ray-Chaudhuri, "On a class of error correcting binary group codes", *Information and Control*, vol. 3, pp. 68–79, 1960. [doi:10.1016/S0019-9958(60)90287-4](https://doi.org/10.1016/S0019-9958%2860%2990287-4)
4. A. Hocquenghem, "Codes correcteurs d'erreurs", *Chiffres*, vol. 2, pp. 147–156, 1959.
5. I. S. Reed and G. Solomon, "Polynomial codes over certain finite fields", *Journal of the Society for Industrial and Applied Mathematics*, vol. 8, pp. 300–304, 1960. [doi:10.1137/0108018](https://doi.org/10.1137/0108018)
6. E. R. Berlekamp, *Algebraic Coding Theory*, McGraw-Hill, 1968.
7. J. L. Massey, "Shift-register synthesis and BCH decoding", *IEEE Transactions on Information Theory*, vol. 15, pp. 122–127, 1969. [doi:10.1109/TIT.1969.1054260](https://doi.org/10.1109/TIT.1969.1054260)
8. G. D. Forney, "On decoding BCH codes", *IEEE Transactions on Information Theory*, vol. 11, pp. 549–557, 1965. [doi:10.1109/TIT.1965.1053825](https://doi.org/10.1109/TIT.1965.1053825)
9. A. J. Viterbi, "Error bounds for convolutional codes and an asymptotically optimum decoding algorithm", *IEEE Transactions on Information Theory*, vol. 13, pp. 260–269, 1967. [doi:10.1109/TIT.1967.1054010](https://doi.org/10.1109/TIT.1967.1054010)
10. G. D. Forney, *Concatenated Codes*, MIT Press, 1966.
11. A. Goldsmith, *Wireless Communications*, Cambridge University Press, 2005. Chapter 8. [doi:10.1017/CBO9780511841224](https://doi.org/10.1017/CBO9780511841224)
