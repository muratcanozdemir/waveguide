"""To the base station: every phone on its own random code, near ones and far ones at once.

The codes are not orthogonal once they arrive at different times, so each user is noise to
all the others, and a loud one drowns the rest. The base station measures each user every
slot and tells the phone to turn its power up or down by a step.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from stage09_propagation.signals import fading_process
from stage11_digital_modulation.signals import complex_noise

from cdma.downlink import CHIP_RATE, SF, bits_of, qpsk, scrambling

SLOT = 40  # symbols: 2560 chips, two thirds of a millisecond
SLOT_RATE = CHIP_RATE / (SLOT * SF)  # 1500 commands a second
PILOT = 10  # of the slot's symbols are known


@dataclass
class Uplink:
    errors: np.ndarray  # fraction of bits wrong, user by user
    received_db: np.ndarray  # users x slots: each user's power at the base station
    sent_db: np.ndarray  # users x slots: what each phone sent


# ANCHOR: control
def uplink(
    distances_db=(0.0, 10.0, 20.0),
    control: bool = True,
    step_db: float = 1.0,
    target_db: float = 9.0,
    doppler_hz: float = 10.0,
    slots: int = 600,
    delay_slots: int = 1,
    seed: int = 1,
) -> Uplink:
    """distances_db is each user's path loss. target_db is the power per symbol over noise that
    the base station asks of every user; without control each phone sends at the power that
    would reach it from the nearest distance.
    """
    rng = np.random.default_rng(seed)
    users = len(distances_db)
    codes = [scrambling(SLOT * SF, seed + 10 + u) for u in range(users)]
    # One gain per slot: fading this slow hardly moves within one.
    fading = np.stack([fading_process(np.arange(slots), doppler_hz / SLOT_RATE, rng) for _ in range(users)])
    noise_power = SF  # so that a unit amplitude reaches 0 dB per symbol
    loss = 10 ** (-np.asarray(distances_db, float) / 20)

    sent = np.full(users, float(target_db) + min(distances_db))
    commands = np.zeros((users, slots))
    sent_db = np.zeros((users, slots))
    received_db = np.zeros((users, slots))
    wrong = np.zeros(users)
    for slot in range(slots):
        if control and slot >= delay_slots:
            sent = np.clip(sent + step_db * commands[:, slot - delay_slots], -10, 60)
        gain = loss * fading[:, slot] * 10 ** (sent / 20)
        bits = rng.integers(0, 2, (users, 2 * SLOT))
        symbols = np.stack([qpsk(b) for b in bits])
        symbols[:, :PILOT] = 1
        total = complex_noise(SLOT * SF, noise_power, rng)
        for u in range(users):
            total += gain[u] * np.repeat(symbols[u], SF) * codes[u]
        for u in range(users):
            out = (total * np.conj(codes[u])).reshape(SLOT, SF).sum(axis=1) / SF
            estimate = out[:PILOT].mean()
            wrong[u] += np.sum(bits_of(out[PILOT:] * np.conj(estimate)) != bits[u, 2 * PILOT :])
            power_db = 10 * np.log10(np.mean(np.abs(out[:PILOT]) ** 2) + 1e-12)
            commands[u, slot] = 1 if power_db < target_db else -1
            received_db[u, slot] = 20 * np.log10(np.abs(gain[u]) + 1e-12)
        sent_db[:, slot] = sent
    return Uplink(wrong / (slots * 2 * (SLOT - PILOT)), received_db, sent_db)


# ANCHOR_END: control
