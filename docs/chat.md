# Sabancı University — ENS 211 and TE 412

The two courses cover complementary parts of telecommunications engineering:

- **ENS 211 — Signals:** Mathematical representation and manipulation of signals and systems.
- **TE 412 — Wireless Communications:** Transmission of information through wireless channels.

I found the official ENS 211 syllabus, historical teaching material, and confirmation from Sabancı faculty that **TE 412 became EE 413 (Wireless Communications)**.

Below is a consolidated topic inventory. I distinguish the documented syllabus topics from additional concepts that naturally belong to the subject.

# 1. ENS 211 — Signals

**Reference textbook:** *Signal Processing First* — James H. McClellan, Ronald W. Schafer and Mark A. Yoder (2003).

**Official sources:**
- [Sabancı ENS 211 current syllabus](https://apps.sabanciuniv.edu/courses/syllabus/view.php?cn=211&sc=ENS&section=0&term=202601&user=&view=public&utm_source=chatgpt.com)
- [ENS 211 historical syllabus (2018)](https://sucourse.sabanciuniv.edu/access/content/attachment/ENS211-201703/Syllabus/30101a67-05fe-49f0-8436-ea3d7a75efe9/syllabus_ens211.pdf?utm_source=chatgpt.com#page=1)
- [ENS 211 historical weekly schedule (2021)](https://sucourse.sabanciuniv.edu/plus/syllabusdownload.php?component=mod_folder&context=483791&filearea=content&filename=ENS211_Syllabus.pdf&filepath=%2F&itemid=0&mimetype=application%2Fpdf&utm_source=chatgpt.com#page=2)

## A. Signal fundamentals

- Continuous-time signals
- Discrete-time signals
- Periodic and aperiodic signals
- Fundamental period and frequency
- Unit impulse (Dirac delta)
- Unit step function
- Sinusoidal signals
- Complex numbers and complex exponentials
- Phasors
- Signal transformations and representations

## B. Frequency-domain representation

- Frequency and angular frequency
- Amplitude and phase spectra
- Complex exponential representation
- Fourier series
- Fourier analysis and synthesis
- Harmonics
- Spectrum representation of periodic signals

## C. Systems

- System representation and properties
- Linear systems
- Time-invariant systems
- Linear Time-Invariant (LTI) systems
- Causality
- Stability
- Impulse response
- Convolution
- Input-output relationships

## D. Digital and continuous-time systems

- Finite Impulse Response (FIR) systems
- Discrete-time FIR filters
- Continuous-time systems
- Discrete-time systems
- Impulse response of continuous-time systems
- Impulse response of discrete-time systems
- Convolution in continuous time
- Convolution in discrete time

## E. Frequency response

- Frequency response of LTI systems
- Frequency response of FIR filters
- Frequency response of continuous-time systems
- Magnitude response
- Phase response
- System behaviour in time and frequency domains

## F. Integral transforms

The historical syllabus explicitly includes:

- Continuous-Time Fourier Transform (CTFT)
- Forward and inverse Fourier transforms
- Fourier transforms of periodic and aperiodic signals
- Laplace transform
- Z-transform

The Laplace and Z-transforms appear explicitly in the archived 2021 syllabus. [sucourse.sabanciuniv.edu](https://sucourse.sabanciuniv.edu/plus/syllabusdownload.php?component=mod_folder\&context=483791\&filearea=content\&filename=ENS211_Syllabus.pdf\&filepath=%2F\&itemid=0\&mimetype=application%2Fpdf\&utm_source=chatgpt.com#page=2)

## G. Filtering

- Frequency-selective filters
- Low-pass filters
- High-pass filters
- Band-pass filters
- Time-domain filtering
- Frequency-domain filtering
- Filtering through spectrum manipulation

## H. Sampling and reconstruction

- Sampling continuous-time signals
- Sampling theorem
- Nyquist sampling criterion
- Aliasing
- Bandlimited signals
- Signal reconstruction
- Interpolation
- Continuous-to-discrete conversion

## I. Modulation

- Amplitude Modulation (AM)
- Basic AM transmitter principles
- AM demodulation
- Modulation in time and frequency domains

**Practical component:** MATLAB-based signal visualisation, transformations and calculations.

---

# 2. TE 412 — Wireless Communications

**Successor course:** EE 413 — Wireless Communications.

Sabancı faculty records explicitly identify the equivalence: EE 413 (TE 412). [people.sabanciuniv.edu](https://people.sabanciuniv.edu/~ogurbuz/?utm_source=chatgpt.com)

**Reference textbook:** *Wireless Communications* — Andrea Goldsmith (Cambridge University Press, 2005).

Additional reference: *Wireless Communications: Principles and Practice* — Theodore Rappaport (2002).

**Sources:**
- [Sabancı EE 413 historical syllabus (2025)](https://sucourse.sabanciuniv.edu/plus/syllabusdownload.php?component=mod_folder&context=758719&filearea=content&filename=EE+413_Syllabus_2025.pdf&filepath=%2F&itemid=0&mimetype=application%2Fpdf&utm_source=chatgpt.com#page=1)
- [Sabancı official course description](https://apps.sabanciuniv.edu/courses/syllabus/view.php?cn=413&sc=EE&term=202502&utm_source=chatgpt.com)

## A. Wireless communication fundamentals

- Wireless communication architectures
- Cellular communication concepts
- Radio-frequency communication
- Transmitter and receiver architectures
- Physical-layer communication
- Wireless channel characteristics

## B. Radio propagation

- Electromagnetic propagation
- Free-space propagation
- Large-scale path loss
- Log-distance path-loss models
- Shadowing
- Small-scale fading
- Multipath propagation
- Statistical channel models

## C. Wireless channel modelling

- Random wireless channels
- Rayleigh fading
- Rician fading
- Delay spread
- Doppler spread
- Coherence time
- Coherence bandwidth
- Frequency-selective fading
- Flat fading

Some of these are standard underlying concepts rather than individually confirmed headings in your historical syllabus.

## D. Digital modulation and detection

- Digital modulation techniques
- Modulation over fading channels
- Signal detection
- Receiver performance
- Bit Error Rate (BER)
- Symbol Error Rate (SER)
- Signal-to-Noise Ratio (SNR)
- Performance evaluation

## E. Information theory and channel capacity

- Shannon channel capacity
- Capacity of wireless channels
- Capacity under fading
- Spectral efficiency
- Bandwidth limitations
- Power constraints
- Channel performance

## F. Diversity techniques

- Diversity fundamentals
- Time diversity
- Frequency diversity
- Spatial diversity
- Diversity combining
- Selection combining
- Maximal Ratio Combining (MRC)

## G. Error correction and coding

- Channel coding
- Error-correcting codes
- Coding for wireless channels
- Coding gain
- Coding performance under fading

## H. Multiple antennas and MIMO

- Multiple-antenna systems
- Multiple Input Multiple Output (MIMO)
- Spatial diversity
- Spatial multiplexing
- Space-time communications
- Space-time coding

## I. Multiuser communications

- Multiple-access techniques
- Frequency Division Multiple Access (FDMA)
- Time Division Multiple Access (TDMA)
- Code Division Multiple Access (CDMA)
- Resource allocation
- Multiuser systems

## J. Cellular networks

- Cellular architecture
- Frequency reuse
- Channel assignment
- Handoff strategies
- Inter-cell interference
- System capacity
- Mobile radio propagation

---

# 3. Combined knowledge map

This is how the subjects connect.

| Concept | ENS 211 | TE 412 |
|---|---|---|
| Signal representation | Fourier series | Modulated signals |
| Frequency domain | Fourier transform | Frequency allocation |
| Linear systems | LTI systems | Communication channels |
| Convolution | Impulse response | Multipath propagation |
| Sampling | Nyquist theorem | Digital transmission |
| Modulation | AM | Digital modulation |
| Noise | Signal fundamentals | SNR and BER |
| Probability | Limited coverage | Fading and channel models |
| Filtering | Frequency-selective filters | Receiver processing |
| Information | Signal representation | Channel capacity |

There is an important distinction:

**ENS 211 teaches you how to describe and manipulate signals. TE 412 teaches you how to communicate information using those signals through imperfect physical channels.**

# 4. What I would reconstruct first

For a proper refresher, I would use this dependency order rather than follow the original semester schedules.

| Stage | Topics | What you should be able to do |
|---|---|---|
| 1 | Signals and complex numbers | Represent signals mathematically |
| 2 | Fourier series | Decompose periodic signals |
| 3 | Fourier transform | Move between time and frequency domains |
| 4 | LTI systems | Understand impulse responses and convolution |
| 5 | Filtering | Modify signals in the frequency domain |
| 6 | Sampling | Understand discretisation and aliasing |
| 7 | Modulation | Encode information onto carrier signals |
| 8 | Probability and random processes | Model noise and uncertainty |
| 9 | Wireless propagation | Model fading and multipath |
| 10 | Digital communications | Calculate BER and transmission performance |
| 11 | Information theory | Calculate channel capacity |
| 12 | MIMO and cellular systems | Understand modern wireless architectures |

## 5. The mathematical foundations worth recovering

These are particularly important because they connect almost everything in both courses.

| Mathematical subject | Applications |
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

**One recommendation:** Don't start with wireless networking or modern 5G/6G architectures. Recover Fourier analysis, convolution, complex exponentials and probability first. Those are the underlying tools, and the rest becomes considerably easier to understand.

The two original syllabi provide a good foundation for a structured reconstruction of signals, systems, digital signal processing and telecommunications.
