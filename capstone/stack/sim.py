"""A download and a phone call to one moving phone, through every layer at once.

A server, a router, a base station and the phone. Above the radio are the network capstone's
queues, routes and TCP; the radio takes its schemes from the adaptive link; the call's speech is
coded and patched up by the voice capstone.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from network.links import Network, Packet, Spec
from network.transport import Receiver, Sender
from voice.call import playout_delays
from voice.codecs import FRAME, PulseCoder
from voice.speech import speech

from stack.radio import PACKET_BITS, SLOT, Radio, signal

PERIOD = 0.020  # seconds of speech in a packet
HEADERS = 320  # bits of addresses and numbers on each voice packet
QUIET = 0.01
SPARE = 0.010  # seconds
SAMPLE = 0.1  # seconds between readings


@dataclass
class VoicePacket(Packet):
    bits: int = 0

    @property
    def size(self) -> float:
        return (self.bits + HEADERS) / PACKET_BITS


class Ear:
    """The phone's end of the call: notes when each packet came."""

    def __init__(self, network, count: int):
        self.network = network
        self.arrived = np.full(count, np.inf)
        network.hosts["phone", 1] = self

    def receive(self, packet):
        self.arrived[packet.number] = self.network.clock.now


@dataclass
class Result:
    times: np.ndarray
    snr_db: np.ndarray
    queue: np.ndarray  # packets waiting at the base station
    window: np.ndarray  # TCP's
    rate: np.ndarray  # Mbit/s of the download handed to the phone
    megabytes: float
    stall: float  # longest wait between one piece of the download and the next, seconds
    missing: float  # part of the voice packets that were lost or late
    mouth_to_ear: float  # seconds
    voice: np.ndarray  # what was said
    heard: np.ndarray  # what came out
    counts: dict


def _play(packets, delays, due):
    """What the listener hears: each packet if it is in time, else a guess from the last."""
    decoder, out, run = PulseCoder(), [], 0
    for packet, delay, deadline in zip(packets, delays, due, strict=True):
        if delay <= deadline:
            out.append(decoder.decode(packet))
            run = 0
        else:
            run += 1
            out.append(decoder.conceal(1.0 if run == 1 else 0.6))
    return np.clip(np.concatenate(out), -1, 1)


# ANCHOR: run
def run(
    seconds: float = 8.0,
    mean_db: float = 18.0,
    speed_kmh: float = 30.0,
    tunnel: float = 1.0,
    others: int = 3,
    scheduler: str = "proportional fair",
    attempts: int = 4,
    priority: bool = True,
    seed: int = 1,
) -> Result:
    """tunnel: seconds the phone spends in one, starting a little before half way."""
    rng = np.random.default_rng(seed)
    entry = 0.4 * seconds
    ours = signal(seconds, mean_db, speed_kmh, rng, (entry, entry + tunnel) if tunnel else None)
    rest = [signal(seconds, mean_db + rng.uniform(-4, 4), speed_kmh, rng) for _ in range(others)]

    # Fast wires to the base station; the radio takes the last link's place.
    links = [
        Spec("server", "router", 5000, 0.010, 100),
        Spec("router", "base", 2000, 0.010, 100),
        Spec("base", "phone", 1000, 0.002),
    ]
    network = Network(links, rng)
    radio = Radio(network, links[-1], "phone", np.array([ours, *rest]), scheduler, attempts, priority)
    network.directions["base", "phone"] = radio

    download = Sender(network, 0, "server", "phone", "reno")
    received = Receiver(network, 0, "phone", "server")
    download.start()

    voice = speech(seconds)
    coder = PulseCoder()
    count = len(voice) // FRAME
    count = min(count, int(seconds / PERIOD))
    packets = [coder.encode(voice[i * FRAME : (i + 1) * FRAME]) for i in range(count)]
    ear = Ear(network, count)
    for i, packet in enumerate(packets):
        sent = VoicePacket(1, i, "server", "phone", bits=len(packet))
        network.clock.after(i * PERIOD, network.arrive_from, sent, "server")
    # ANCHOR_END: run

    times = np.arange(1, int(round(seconds / SAMPLE)) + 1) * SAMPLE
    queue, window = [], []
    for t in times:
        network.clock.run(t)
        queue.append(len(radio))
        window.append(download.window)

    delays = ear.arrived - PERIOD * np.arange(count)
    pauses = [np.sqrt(np.mean(voice[i * FRAME : (i + 1) * FRAME] ** 2)) < QUIET for i in range(count)]
    # The buffer follows how far the delay strays, and on a quiet link that is so little that
    # packets miss by a millisecond or two: allow a slot or ten over.
    due = playout_delays(delays, pauses) + SPARE
    arrivals = np.array(received.arrivals)
    gaps = np.diff(np.concatenate([[0.0], arrivals, [seconds]]))
    per_sample = int(round(SAMPLE / SLOT))
    return Result(
        times,
        ours[: len(times) * per_sample].reshape(len(times), per_sample).mean(axis=1),
        np.array(queue),
        np.array(window),
        np.histogram(arrivals, np.concatenate([[0], times]))[0] * PACKET_BITS / SAMPLE / 1e6,
        len(arrivals) * PACKET_BITS / 8e6,
        float(gaps.max()),
        float(np.mean(delays > due)),
        PERIOD + float(np.mean(due)),
        voice[: count * FRAME],
        _play(packets, delays, due),
        network.count,
    )
