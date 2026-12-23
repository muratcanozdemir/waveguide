"""Put together what each aircraft has said so far."""

from __future__ import annotations

from adsb.message import cpr_decode, read


# ANCHOR: track
def track(messages) -> dict[int, dict]:
    """By address, from the bits of messages in the order heard.

    A position needs an even and an odd report; until both have come it is unknown.
    """
    aircraft: dict[int, dict] = {}
    for bits in messages:
        said = read(bits)
        known = aircraft.setdefault(said.pop("address"), {"messages": 0, "reports": {}})
        known["messages"] += 1
        if "cpr" in said:
            odd = said.pop("odd")
            known["reports"][odd] = said.pop("cpr")
            if len(known["reports"]) == 2:
                fix = cpr_decode(known["reports"][0], known["reports"][1], odd)
                if fix:
                    known["latitude"], known["longitude"] = fix
        known.update(said)
    return aircraft


# ANCHOR_END: track
