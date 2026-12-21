# Stage 12 — Diversity, MIMO and cellular systems

**Goal:** Understand modern wireless architectures.

**Source topics (TE 412 / EE 413 §F, §H, §I, §J):** diversity (time, frequency, spatial), selection combining, maximal ratio combining (MRC), multiple-antenna systems, MIMO, spatial multiplexing, space-time coding, multiple-access techniques (FDMA, TDMA, CDMA), resource allocation, cellular architecture, frequency reuse, channel assignment, handoff, inter-cell interference, system capacity.

**Depends on:** Stages 9–11.

## Checklist

- [ ] Compare selection combining and MRC, and state the SNR gain of each
- [ ] Explain how diversity reduces the effect of fading
- [ ] Describe spatial multiplexing and space-time coding at a high level
- [ ] Compare FDMA, TDMA and CDMA
- [ ] Compute frequency-reuse distance and co-channel interference for a simple hexagonal layout
- [ ] Explain handoff and inter-cell interference

## Implementation language

- **Python:** diversity, MRC and selection combining, MIMO and space-time coding, multiple-access capacity, frequency reuse, and interference calculations.
- **Elixir (Livebook):** scheduling demos, by generation:
  - **3G (HSDPA):** a Node-B packet scheduler, comparing round-robin and proportional-fair scheduling.
  - **4G (LTE):** downlink resource-block scheduling over a subframe grid.
  - **5G (NR):** resource allocation with numerology and multi-user scheduling.

  Each demo simulates users as concurrent processes, so the scheduler's per-user state and time slots are explicit.
