# From signals to wireless

Waveguide is a short, hands-on book about the telecommunications stack. It starts at complex numbers and works up through channels, modulation and coding to reliable links, shared media, MIMO and 5G scheduling, and on to queueing, routing and congestion control. Each chapter explains one topic, works an example by hand, shows the code that implements it, links a demo that runs in your browser, and sets exercises with solutions.

The chapters are in dependency order: each uses only what came before it.

## The stack

| Layer | Stage | Chapter | Topics | What you will be able to do |
|---|---|---|---|---|
| Signals and systems | 1 | [Signals and complex numbers](01-signals-and-complex-numbers.md) | Signals, complex numbers, phasors | Represent signals mathematically |
| | 2 | [Fourier series](02-fourier-series.md) | Periodic signals, harmonics | Decompose periodic signals |
| | 3 | [Fourier transform](03-fourier-transform.md) | CTFT, spectra, Laplace and Z-transforms | Move between time and frequency domains |
| | 4 | [LTI systems](04-lti-systems.md) | Impulse response, convolution | Understand impulse responses and convolution |
| | 5 | [Filtering](05-filtering.md) | Frequency-selective and FIR filters | Modify signals in the frequency domain |
| | 6 | [Sampling](06-sampling.md) | Sampling theorem, aliasing, reconstruction | Understand discretisation and aliasing |
| Carriers, noise and channels | 7 | [Analog modulation](07-modulation.md) | AM, modulation and demodulation | Encode information onto carrier signals |
| | 8 | [Probability and random processes](08-probability-and-random-processes.md) | Distributions, random processes, noise | Model noise and uncertainty |
| | 9 | [Wireless propagation](09-wireless-propagation.md) | Path loss, shadowing, multipath, fading | Model fading and multipath |
| Digital transmission | 10 | [Baseband transmission](10-baseband-transmission.md) | Line codes, pulse shaping, matched filter, eye diagram | Put bits on a band-limited line |
| | 11 | [Digital modulation and detection](11-digital-modulation.md) | PSK, QAM, FSK, MSK, detection, BER | Calculate BER and transmission performance |
| Information and coding | 12 | [Source coding](12-source-coding.md) | PCM, entropy, Huffman, Lempel-Ziv | Represent information compactly |
| | 13 | [Information theory](13-information-theory.md) | Channel models, mutual information, capacity | Calculate channel capacity |
| | 14 | [Error control coding](14-error-control-coding.md) | Hamming, BCH, Reed-Solomon, convolutional codes | Correct errors |
| Links and systems | 15 | [Error detection and retransmission](15-error-detection-and-retransmission.md) | CRC, ARQ | Make a link reliable |
| | 16 | [Random access](16-random-access.md) | ALOHA, CSMA, backoff, hidden terminals | Share a medium without a scheduler |
| | 17 | [Diversity, MIMO and cellular systems](17-mimo-and-cellular.md) | Diversity, MIMO, multiple access, cellular | Understand modern wireless architectures |
| Networks | 18 | [Queueing](18-queueing.md) | Little's law, M/M/1, buffers | Say how long packets wait |
| | 19 | [Routing](19-routing.md) | Link state, distance vectors, prefixes | Find a way across many links |
| | 20 | [Congestion control](20-congestion-control.md) | Windows, AIMD, fairness | Share a path without swamping it |

The stack here is mostly the physical and link layers, with routing and congestion control above them. Application protocols are not covered, nor are security and encryption. Optical fibre and telephone lines have no chapter of their own, only the [optical link](capstone-optical.md) and [DSL modem](capstone-dsl.md) capstones.

## Capstones

A capstone joins several stages into one working system, with its tests beside it.

| Capstone | Stages | What it shows |
|---|---|---|
| [OFDM modem](capstone-ofdm.md) | 3–6, 9, 11, 14 | How Wi-Fi and LTE get bits through multipath |
| [Acoustic modem](capstone-acoustic.md) | 5–7, 11, 14, 15 | How a file travels as sound |
| [Adaptive link](capstone-adaptive.md) | 11, 13–15 | How LTE and NR chase a fading channel |
| [MIMO-OFDM](capstone-mimo.md) | 9, 11, 14, 17 | What more antennas buy |
| [Cellular network](capstone-cellular.md) | 9, 17 | How a network shares spectrum, and hands users over |
| [Single-carrier receiver](capstone-receiver.md) | 5–7, 10, 11 | How a software-defined radio finds symbols in raw samples |
| [Chirp link](capstone-chirp.md) | 3, 8, 11, 13, 14 | How LoRa decodes a signal weaker than the noise |
| [GPS acquisition](capstone-gps.md) | 3, 6, 8 | How a receiver finds satellites it cannot hear |
| [FM receiver](capstone-fm.md) | 5–8, 10 | How sound and a station's name come out of raw samples |
| [Aircraft tracker](capstone-adsb.md) | 7, 8, 11, 15 | How a receiver maps aircraft from what they broadcast |
| [FMCW radar](capstone-radar.md) | 3, 5, 11 | How a car measures the distance and speed of what is ahead |
| [Codes of 5G and Wi-Fi](capstone-codes.md) | 11, 13, 14 | How turbo, LDPC and polar codes come close to Shannon's limit |
| [GPS position fix](capstone-gpsfix.md) | 6–8, 15 | How distances to satellites become a place on the map |
| [Direction finding](capstone-doa.md) | 8, 17 | How a row of antennas tells where a signal comes from |
| [Weak-signal link](capstone-weaksignal.md) | 3, 7, 13, 14 | How a short message is read far below the noise |
| [Real recordings](capstone-recordings.md) | 3, 6, 7, 8 | What signals off the air do that simulated ones do not |
| [Packet network](capstone-network.md) | 15, 18–20 | How packets share a network and survive its faults |
| [Voice call](capstone-voice.md) | 12, 15, 18 | How speech crosses a radio link and a network |
| [CDMA and the rake](capstone-cdma.md) | 9, 17 | How users share one band, and echoes are put to use |
| [Reading real FT8](capstone-ft8.md) | 3, 11, 12, 14 | How stations are read off the amateur bands |
| [Optical fibre link](capstone-optical.md) | 3, 4, 10, 11 | How hundreds of gigabits cross a continent on light |
| [DSL modem](capstone-dsl.md) | 4, 5, 11, 13 | How megabits travel down a telephone line |
| [5G cell search](capstone-cellsearch.md) | 8, 14, 16 | How a phone finds a cell and asks to be let in |
| [Satellite link](capstone-satellite.md) | 9, 11, 14 | How a link copes with a satellite that crosses the sky in minutes |
| [Reading Wi-Fi](capstone-wifi.md) | 7, 11, 14, 15 | How a receiver reads what real Wi-Fi equipment sends |
| [Ship tracker](capstone-ais.md) | 7, 11, 15, 16 | How ships tell one another where they are |
| [Pictures from space](capstone-pictures.md) | 6, 7, 9 | How a picture comes down from orbit |
| [Passive radar](capstone-passive.md) | 3, 5, 9 | How a transmitter built for something else becomes a radar |
| [A learned receiver](capstone-learned.md) | 8, 11, 13 | When a receiver learned from examples beats one designed from a model |
| [The whole stack](capstone-stack.md) | 9, 12, 16–20 | How trouble at the bottom of the stack comes out at the top |

## Implementation language

- **Python** for every stage: NumPy, SciPy, Matplotlib, and Jupyter notebooks. Each demo shows its code.
- **Elixir** (Livebook demos) for scheduling-heavy cellular material from **3G onwards**: packet scheduling, resource allocation, and multiple-access scheduling. Stage 17 has the Elixir parts, split by generation: 3G (HSDPA), 4G (LTE), 5G (NR).
- Stages 1–16 and 18–20 are Python only. They cover generation-independent material, with no scheduler.

## Mathematical foundations

These connect almost everything in the book. Chapter 1 reviews complex numbers; refresh the others as they come up.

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

## How to use this book

- Read the chapters in order. Each one builds on earlier ones.
- Each chapter opens with a checklist of what you should be able to do before moving on.
- Work the exercise for each item before opening its solution. Tick an item only when you can do it without notes.
- Change the sliders in the demo and predict what will happen before you look.

## License

The text and figures of this book are under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), and its code is under the
[MIT License](https://github.com/muratcanozdemir/waveguide/blob/main/LICENSE).
