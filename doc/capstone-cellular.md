# Capstone: a cellular network

The other capstones build one link. This one builds the network around many of them: hexagonal
cells that interfere, users who move from one to the next, calls that arrive when there may be
no channel free, and a scheduler in every cell. It takes the cellular half of Stage 17 and the
shadowing of Stage 9 and measures what they imply together [1].

## Try it

Click the map to move a user, and change how often the spectrum is reused. Colours are the
shares of the spectrum, and brightness is how well a user there would hear its station. This
map has no shadowing, and it covers reuse and interference only: the schedulers, handoff and
calls are in the sections below. Python is downloaded when you first
touch the demo, so the first run takes a while.

<link rel="stylesheet" href="demo/demo.css">
<div class="demo" data-demo="cellular">
<form>
<label>Reuse <select name="reuse"><option value="1">1</option><option value="3" selected>3</option><option value="4">4</option><option value="7">7</option></select></label>
<label>Path loss exponent <input type="range" name="exponent" min="2" max="5" step="0.5" value="4"> <output></output></label>
<input type="hidden" name="x" value="0.55">
<input type="hidden" name="y" value="0.45">
<button type="submit">Run</button>
</form>
<p class="demo-status" role="status"></p>
<div class="demo-output"></div>
</div>
<script src="demo/demo.js"></script>

## Architecture

```text
 Layout ──▶ path loss + shadowing ──▶ serving cell and SINR ──▶ one scheduler per cell (Elixir)
   │                 │
   │                 └──▶ walking users ──▶ handoff with hysteresis
   └──▶ neighbours ──▶ calls arriving, moving and ending ──▶ blocked and dropped
```

| Package | Role | Background |
|---|---|---|
| `cellular` | layout, interference, handoff and calls, in Python | [Diversity, MIMO and cellular](17-mimo-and-cellular.md), [Wireless propagation](09-wireless-propagation.md) |
| `cellular/elixir` | runs stage 17's LTE scheduler in every cell at once | [Diversity, MIMO and cellular](17-mimo-and-cellular.md) |

## Run it

From the repository root:

```sh
export PYTHONPATH=implementations:capstone
uv run python -m cellular
```

The schedulers need Elixir. They read the users that the simulation places:

```sh
uv run python -m cellular users --reuse 3 > users.txt
(cd capstone/cellular/elixir && mix run schedule.exs 3 < ../../../users.txt)
```

## A network with no edge

A cell at the edge of a simulated network hears less interference than one in the middle. So
the cells form a rhombus that repeats in every direction, and distances are taken the shortest
way round. Each cell belongs to one of $N$ groups that share the spectrum:

```python
{{#include ../capstone/cellular/geometry.py:layout}}
```

## Interference

Every base station transmits all the time. A user is served by the one it hears best, and the
others of the same group interfere:

```python
{{#include ../capstone/cellular/radio.py:sinr}}
```

| Reuse | Corner, no shadowing | First ring only (Stage 17) | Median user | Worst 5% |
|---|---|---|---|---|
| 1 | −3.8 dB | −3.4 dB | 4.6 dB | −3.4 dB |
| 3 | 8.6 dB | 9.2 dB | 15.6 dB | 2.3 dB |
| 4 | 11.5 dB | 12.4 dB | 18.6 dB | 4.8 dB |
| 7 | 15.8 dB | 17.8 dB | 23.2 dB | 10.1 dB |

The first two columns are at a cell's corner; counting the farther rings and noise takes up to
2 dB off Stage 17's formula. The last two are users placed at random with 8 dB shadowing.

## A scheduler in every cell

Reuse buys SINR with spectrum: each cell has only $1/N$ of it. To see which wins, each cell
schedules its own users on its share, as a task of its own:

```elixir
{{#include ../capstone/cellular/elixir/lib/network.ex:schedule}}
```

With ten users per cell on average, a 10 MHz network and proportional fair scheduling, in
Mbit/s:

| Reuse | Cell | Median user | Worst 5% user |
|---|---|---|---|
| 1 | 21.8 | 1.41 | 0.37 |
| 3 | 12.4 | 1.17 | 0.34 |
| 4 | 9.9 | 0.95 | 0.31 |
| 7 | 6.3 | 0.57 | 0.32 |

**Using every frequency in every cell wins on all three**, although it has the worst SINR:
capacity grows with bandwidth in proportion and with SINR only as a logarithm. That is why LTE
and NR use a reuse of 1. It relies on a code that still works below 0 dB, and on a scheduler
that waits for each user's good moments. Round robin, which does not, serves the worst 5% best
with a reuse of 7 (0.17 against 0.14 Mbit/s).

## Handoff

A walking user's shadowing changes slowly (Stage 9), so two stations trade places many times.
Hysteresis holds the user back [2]:

```python
{{#include ../capstone/cellular/radio.py:walk}}
```

| Hysteresis | Handoffs per cell radius | Straight back again | Signal given up |
|---|---|---|---|
| 0 dB | 2.99 | 44% | none |
| 2 dB | 1.74 | 27% | 0.07 dB |
| 4 dB | 1.21 | 17% | 0.23 dB |
| 6 dB | 0.97 | 10% | 0.45 dB |
| 10 dB | 0.71 | 4% | 1.11 dB |

## Calls

Calls arrive at random, last a random time and need a channel [3]:

```python
{{#include ../capstone/cellular/calls.py:calls}}
```

With 70 channels and a reuse of 7, **fixed assignment** gives each cell 10, and the simulation
follows the Erlang B formula. **Dynamic assignment** lends any channel that no neighbour is
using [4]:

| Erlangs per cell | Erlang B | Fixed | Dynamic |
|---|---|---|---|
| 4 | 0.0053 | 0.0052 | none seen |
| 6 | 0.043 | 0.043 | 0.040 |
| 8 | 0.122 | 0.122 | 0.183 |
| 10 | 0.215 | 0.217 | 0.292 |

Dynamic assignment is **worse** when every cell is busy. Taking whatever channel is free leaves
them scattered, so each is reused less densely than in the fixed pattern. It earns its keep
when the load is uneven: with 16 erlangs in one cell of seven and 4 in the rest, blocking is
0.179 fixed and 0.015 dynamic.

A call that moves to a full cell is cut off, which users mind more than being refused. Keeping
**guard channels** for calls in progress trades one for the other [5]:

| Guard channels | New calls refused | Moves cut off |
|---|---|---|
| 0 | 0.036 | 0.035 |
| 1 | 0.080 | 0.016 |
| 2 | 0.131 | 0.007 |
| 3 | 0.194 | 0.002 |

## In real systems

Operators gain by splitting cells into sectors, tilting antennas downwards, adding small cells where
the crowds are, and having neighbours keep off each other's cell-edge users. They tune handoff
margins from measurements, since walls and streets do not follow hexagons.

## Testing

The tests in `capstone/cellular/` check that the reuse pattern holds all round the surface,
that interference stays just below the first-ring formula, that fixed assignment blocks as
Erlang B says, and the trade-offs above. The Elixir tests are in `capstone/cellular/elixir/`.

## Assumptions and choices

- Path loss exponent 4; a user at the corner of an isolated cell has 20 dB over noise.
- One antenna at each station, sending in all directions, with no sectors.
- The schedulers take each user's SINR as the mean of its fading; interference does not fade.
- Walkers go in straight lines at one speed.

## Not implemented

- Sectors, antenna tilt and power control.
- Coordination between cells, such as giving cell-edge users their own frequencies.
- Soft handoff.
- Schedulers that react to the handoffs and calls: the three experiments are separate.

## References

1. A. Goldsmith, *Wireless Communications*, Cambridge University Press, 2005. Chapter 15. [doi:10.1017/CBO9780511841224](https://doi.org/10.1017/CBO9780511841224)
2. G. P. Pollini, "Trends in handover design", *IEEE Communications Magazine*, vol. 34, pp. 82–90, 1996. [doi:10.1109/35.486807](https://doi.org/10.1109/35.486807)
3. A. K. Erlang, "Solution of some problems in the theory of probabilities of significance in automatic telephone exchanges", *Post Office Electrical Engineers' Journal*, vol. 10, pp. 189–197, 1917–18.
4. I. Katzela and M. Naghshineh, "Channel assignment schemes for cellular mobile telecommunication systems: a comprehensive survey", *IEEE Personal Communications*, vol. 3, pp. 10–31, 1996. [doi:10.1109/98.511762](https://doi.org/10.1109/98.511762)
5. D. Hong and S. S. Rappaport, "Traffic model and performance analysis for cellular mobile radio telephone systems with prioritized and nonprioritized handoff procedures", *IEEE Transactions on Vehicular Technology*, vol. 35, pp. 77–92, 1986. [doi:10.1109/T-VT.1986.24076](https://doi.org/10.1109/T-VT.1986.24076)
