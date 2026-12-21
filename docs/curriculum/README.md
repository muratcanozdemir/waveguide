# Signals → Wireless: Reconstruction Curriculum

Built from [`../chat.md`](../chat.md). It covers the two courses:

- **ENS 211 — Signals** (reference: *Signal Processing First*, McClellan, Schafer, Yoder)
- **TE 412 / EE 413 — Wireless Communications** (reference: *Wireless Communications*, Goldsmith)

This follows the dependency order from chat.md §4, not the original semester schedules.

## Stages

| Stage | File | Topics | Target skill |
|---|---|---|---|
| 1 | [01-signals-and-complex-numbers.md](01-signals-and-complex-numbers.md) | Signals, complex numbers, phasors | Represent signals mathematically |
| 2 | [02-fourier-series.md](02-fourier-series.md) | Periodic signals, Fourier series, harmonics | Decompose periodic signals |
| 3 | [03-fourier-transform.md](03-fourier-transform.md) | CTFT, spectra, Laplace and Z-transforms | Move between time and frequency domains |
| 4 | [04-lti-systems.md](04-lti-systems.md) | LTI systems, impulse response, convolution | Understand impulse responses and convolution |
| 5 | [05-filtering.md](05-filtering.md) | Frequency-selective filters, FIR filters | Modify signals in the frequency domain |
| 6 | [06-sampling.md](06-sampling.md) | Sampling theorem, aliasing, reconstruction | Understand discretisation and aliasing |
| 7 | [07-modulation.md](07-modulation.md) | AM, modulation and demodulation | Encode information onto carrier signals |
| 8 | [08-probability-and-random-processes.md](08-probability-and-random-processes.md) | Distributions, random processes, noise | Model noise and uncertainty |
| 9 | [09-wireless-propagation.md](09-wireless-propagation.md) | Path loss, shadowing, multipath, fading | Model fading and multipath |
| 10 | [10-digital-communications.md](10-digital-communications.md) | Digital modulation, detection, BER, SER | Calculate BER and transmission performance |
| 11 | [11-information-theory.md](11-information-theory.md) | Shannon capacity, capacity under fading | Calculate channel capacity |
| 12 | [12-mimo-and-cellular.md](12-mimo-and-cellular.md) | Diversity, MIMO, multiple access, cellular | Understand modern wireless architectures |

## Implementation language

- **Python** for every stage: NumPy, SciPy, Matplotlib, and marimo demos. Each demo shows its code.
- **Elixir** (Livebook demos) for scheduling-heavy cellular material from **3G onwards**: packet scheduling, resource allocation, and multiple-access scheduling. Stage 12 has the Elixir parts, split by generation: 3G (HSDPA), 4G (LTE), 5G (NR).
- Stages 1–11 are Python only. They cover physical-layer and generation-independent material, with no scheduler.

## Mathematical foundations

Recover these first. They connect almost everything in both courses (chat.md §5):

| Subject | Applications |
|---|---|
| Complex numbers | Phasors, modulation, frequency analysis |
| Calculus | Continuous-time signals and systems |
| Differential equations | System modelling |
| Linear algebra | MIMO, transformations |
| Fourier analysis | Spectral representation |
| Integral transforms | Laplace, Fourier and Z-transforms |
| Convolution | Filtering and multipath channels |
| Probability distributions | Noise and fading |
| Random processes | Wireless channel modelling |
| Information theory | Channel capacity and communication limits |

## How to use this

- Work the stages in order. Each file lists what you should be able to do before moving on.
- Tick the checklist in each file only when you can do the task without notes.
- Note: some wireless topics are standard background concepts, not headings confirmed in the faculty syllabus (chat.md §2C). The stage files mark these.
