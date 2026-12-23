"""Measure the network: python -m cellular, or python -m cellular users for the schedulers."""

from __future__ import annotations

import argparse

import numpy as np
from stage16_mimo_cellular.signals import downlink_sir_db, erlang_b

from cellular.calls import simulate_calls
from cellular.geometry import Layout
from cellular.radio import drop_users, received_db, sinr_db, walk

REUSES = (1, 3, 4, 7)


def reuse_table(rng, users: int):
    print("Downlink SINR with every station transmitting, path loss exponent 4, 8 dB shadowing")
    print(f"{'reuse':>5} {'corner, no shadowing':>21} {'first ring':>11} {'median':>7} {'worst 5%':>9}")
    for reuse in REUSES:
        layout = Layout(reuse)
        corner = 1.0 * np.exp(1j * np.pi / 6)  # a corner of the cell at the origin
        here = sinr_db(layout, received_db(layout, np.array([corner * 0.999])))[1][0]
        i, j = {1: (1, 0), 3: (1, 1), 4: (2, 0), 7: (2, 1)}[reuse]
        _, sinr = drop_users(layout, users, rng)
        print(
            f"{reuse:>5} {here:18.1f} dB {downlink_sir_db(corner, i, j):8.1f} dB "
            f"{np.median(sinr):4.1f} dB {np.percentile(sinr, 5):6.1f} dB"
        )


def handoff_table(rng, walkers: int):
    print("\nMoving users: handoffs against hysteresis")
    print(f"{'hysteresis':>10} {'per radius':>11} {'ping-pong':>10} {'signal lost':>12}")
    for h, (rate, back, loss) in walk(Layout(), rng, (0, 2, 4, 6, 10), walkers=walkers).items():
        print(f"{h:>7} dB {rate:11.2f} {back:10.2f} {loss:9.2f} dB")


def call_tables(seed: int, arrivals: int):
    layout = Layout(7)

    def run(traffic, **options):
        return simulate_calls(layout, traffic, 70, np.random.default_rng(seed), arrivals=arrivals, **options)

    print("\nBlocking with 70 channels and reuse 7: the same traffic everywhere")
    print(f"{'erlangs':>7} {'Erlang B':>9} {'fixed':>7} {'dynamic':>8}")
    for load in (4, 6, 8, 10):
        print(
            f"{load:>7} {erlang_b(load, 10):9.4f} {run(load).blocking:7.4f} "
            f"{run(load, scheme='dynamic').blocking:8.4f}"
        )

    print("\nOne cell in seven busy: 16 erlangs there, 4 elsewhere")
    hot = np.where(layout.group == 0, 16.0, 4.0)
    for scheme in ("fixed", "dynamic"):
        print(f"{scheme:>8}: blocking {run(hot, scheme=scheme).blocking:.4f}")

    print("\nCalls that move (rate 1), 6 erlangs: channels kept back for them")
    print(f"{'guard':>5} {'new calls refused':>18} {'moves cut off':>14}")
    for guard in (0, 1, 2, 3):
        got = run(6, move_rate=1.0, guard=guard)
        print(f"{guard:>5} {got.blocking:18.4f} {got.dropping:14.4f}")


def print_users(rng, per_cell: int, reuse: int):
    """One line per cell: the SINR in dB of each user it serves. Read by elixir/schedule.exs."""
    layout = Layout(reuse)
    server, sinr = drop_users(layout, per_cell * layout.cells, rng)
    for cell in range(layout.cells):
        print(" ".join(f"{s:.2f}" for s in sinr[server == cell]))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="cellular", description=__doc__)
    parser.add_argument("what", nargs="?", choices=("tables", "users"), default="tables")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--reuse", type=int, choices=REUSES, default=1, help="for users")
    parser.add_argument("--per-cell", type=int, default=10, help="users per cell on average")
    parser.add_argument("--arrivals", type=int, default=200_000, help="calls per measurement")
    parser.add_argument("--users", type=int, default=20_000, help="users per SINR measurement")
    parser.add_argument("--walkers", type=int, default=200)
    args = parser.parse_args(argv)

    rng = np.random.default_rng(args.seed)
    if args.what == "users":
        print_users(rng, args.per_cell, args.reuse)
        return
    reuse_table(rng, args.users)
    handoff_table(rng, args.walkers)
    call_tables(args.seed, args.arrivals)


if __name__ == "__main__":
    main()
