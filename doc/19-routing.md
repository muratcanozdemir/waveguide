# Stage 19 — Routing

**Goal:** Get a packet across a network of many links, and find another way when one breaks.

**Topics:** forwarding and routing, shortest paths, Dijkstra's algorithm and link state, distance vectors, counting to infinity, address prefixes.

**Depends on:** Stage 18.

## Checklist

- [ ] Find shortest paths with Dijkstra's algorithm
- [ ] Follow distance vectors from neighbour to neighbour
- [ ] Explain counting to infinity and what split horizon does about it
- [ ] Look up an address by its longest matching prefix

## Forwarding and routing

A router **forwards** each packet by looking up its destination in a table, which gives the neighbour to send it to. **Routing** is how the tables are filled, so that following them hop by hop arrives. Each link is given a cost, such as its delay, and the aim is the path of least total cost [1].

## Link state

Every router tells all the others about its own links, so each holds the whole map and works out its own paths. **Dijkstra's algorithm** does it by settling nodes in order of distance: the nearest node not yet settled cannot be reached any better, because every other way to it starts further off [2]. OSPF, used inside many networks, works like this [3].

```python
{{#include ../implementations/stage19_routing/signals.py:dijkstra}}
```

## Distance vectors

Here a router knows only its own links and what its neighbours tell it: their distances to everywhere. It takes, for each destination, the neighbour whose distance plus the link to that neighbour is least. This is the **Bellman–Ford** recursion run by the whole network at once [4]. RIP does it, and calls 16 hops unreachable [5].

```python
{{#include ../implementations/stage19_routing/signals.py:vector}}
```

## Counting to infinity

Take three routers in a line, A—B—C, and cut B—C. B has lost its link to C, but A still says it can reach C in two hops. A got that from B, and B cannot tell. So B goes through A at cost 3, A then hears this and says 4, and the two raise each other's figure until it reaches 16. Meanwhile packets for C bounce between them.

With **split horizon** a router does not offer a neighbour a route that goes through that neighbour [5]. It cures this case in two rounds, though not loops through three or more routers.

## Addresses and prefixes

The Internet has too many hosts to list. Addresses are handed out in blocks that share their first bits, and a table holds **prefixes** such as `10.1.0.0/16`, meaning every address whose first 16 bits are those of 10.1. Where several prefixes hold an address, the **longest** wins, so a small block can be sent its own way out of a large one [6].

```python
{{#include ../implementations/stage19_routing/signals.py:prefix}}
```

## Worked example

Links: A–B costs 4, A–C 1, C–B 2, B–D 1 and C–D 5. Find the paths from A.

1. Settle A at 0. It offers B at 4 and C at 1.
2. Settle C at 1. It offers B at $1 + 2 = 3$, better than 4, and D at $1 + 5 = 6$.
3. Settle B at 3. It offers D at $3 + 1 = 4$, better than 6.
4. Settle D at 4. The path to D is A, C, B, D: three hops that cost less than either two-hop path.

## Exercises

One for each item on the checklist. Try it before opening the solution.

**1.** Links: A–B 2, A–C 5, B–C 1, B–D 6, C–D 2. What is the cheapest path from A to D?

<details>
<summary>Solution</summary>

A, B, C, D, costing $2 + 1 + 2 = 5$.

</details>

**2.** Four routers in a line, A—B—C—D, begin knowing only themselves. After how many exchanges does A know of D?

<details>
<summary>Solution</summary>

Three, one for each hop: news travels one link per exchange.

</details>

**3.** In the line A—B—C with unit costs, B—C breaks. What does B believe after one exchange without split horizon?

<details>
<summary>Solution</summary>

That C is 3 away through A, although A's route goes through B itself.

</details>

**4.** A table holds `0.0.0.0/0` → W, `10.0.0.0/8` → X, `10.1.0.0/16` → Y and `10.1.2.0/24` → Z. Where do 10.1.3.4, 10.2.0.1 and 192.0.2.1 go?

<details>
<summary>Solution</summary>

Y, X and W. The last matches only the default route.

</details>

## Interactive demo

Open the [Stage 19 demo](demos/lab/index.html?path=stage19_routing/demo.ipynb) to change link costs, and watch two routers count to infinity.

## Implementation

The functions are in `implementations/stage19_routing/signals.py`, and the tests in `tests/test_stage19_routing.py`.

```python
{{#include ../implementations/stage19_routing/signals.py}}
```

## References

1. D. Bertsekas and R. Gallager, *Data Networks*, 2nd ed., Prentice Hall, 1992. Chapter 5.
2. E. W. Dijkstra, "A note on two problems in connexion with graphs", *Numerische Mathematik*, vol. 1, pp. 269–271, 1959. [doi:10.1007/BF01386390](https://doi.org/10.1007/BF01386390)
3. J. Moy, *OSPF Version 2*, RFC 2328, 1998. [rfc-editor.org](https://www.rfc-editor.org/rfc/rfc2328)
4. R. Bellman, "On a routing problem", *Quarterly of Applied Mathematics*, vol. 16, pp. 87–90, 1958. [doi:10.1090/qam/102435](https://doi.org/10.1090/qam/102435)
5. G. Malkin, *RIP Version 2*, RFC 2453, 1998. [rfc-editor.org](https://www.rfc-editor.org/rfc/rfc2453)
6. V. Fuller and T. Li, *Classless Inter-domain Routing (CIDR)*, RFC 4632, 2006. [rfc-editor.org](https://www.rfc-editor.org/rfc/rfc4632)
