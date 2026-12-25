"""Fetch the recordings and report what the receivers make of them: python -m recordings."""

from __future__ import annotations

import argparse

from recordings import run
from recordings.files import ADSB, AIS, APT, FM, FT8, GPS, PASSIVE, SSTV, WIFI_AIR, WIFI_CABLE, fetch


def main(argv=None):
    argparse.ArgumentParser(prog="recordings", description=__doc__).parse_args(argv)

    got = run.fm(fetch(FM))
    print(f"FM: stereo {got.stereo}, {got.groups} RDS groups, name {got.name!r}")
    print(f"    RadioText {got.text!r}")

    found, aircraft = run.adsb(fetch(ADSB))
    repaired = sum(flag for _, _, flag in found)
    print(f"ADS-B: {len(found)} messages, {repaired} with one bit repaired")
    for address, known in aircraft.items():
        print(
            f"    {address:06X} {known.get('callsign', '?')}: {known.get('altitude', '?')} ft, "
            f"{known.get('speed', float('nan')):.0f} kt towards {known.get('track', float('nan')):.0f}, "
            f"at {known.get('latitude', float('nan')):.3f}, {known.get('longitude', float('nan')):.3f}"
        )

    print("GPS:")
    for search, value in run.gps(fetch(GPS)):
        print(f"    PRN {search.prn:2d}  Doppler {search.doppler:7.0f} Hz  contrast {value:5.1f}")

    print("FT8:")
    for wav, listing in FT8:
        decodes, reference, both = run.ft8(fetch(wav), fetch(listing))
        print(f"    {wav.name}: {len(decodes)} read, {len(both)} of WSJT-X's {len(reference)}")

    print("Wi-Fi:")
    for recording in WIFI_CABLE:
        frames = run.wifi(fetch(recording))
        good = [f for f in frames if f.ok]
        names = {f.frame.network for f in good if f.frame.network}
        print(
            f"    {recording.name}: {len(good)} of {len(frames)} frames pass"
            + (f", {names}" if names else "")
        )
    for recording, listing in WIFI_AIR:
        frames = run.wifi(fetch(recording))
        good = [f for f in frames if f.ok]
        known = set(run.captured(fetch(listing)))
        same = sum(f.psdu in known for f in good)
        print(f"    {recording.name}: {len(good)} of {len(frames)} pass, {same} in the author's capture")

    print("AIS:")
    for recording in AIS:
        heard = run.ais(fetch(recording))
        ships = {said["mmsi"] for _, said in heard}
        names = sorted({said["name"] for _, said in heard if said.get("name")})
        print(f"    {recording.name}: {len(heard)} messages from {len(ships)} stations, {len(names)} named")
        print(f"        {', '.join(names[:5])}, ...")

    picture, sure = run.apt(fetch(APT))
    print(f"APT: {len(picture)} lines, {(sure > 0.5).sum()} with a clear sync")
    for seconds, mode, _, syncs in run.sstv(fetch(SSTV)):
        print(f"SSTV: a {mode.name} picture from {seconds:.0f} s, {syncs:.0%} of its sync pulses heard")

    print("Passive radar:")
    for track, doppler, delay in run.passive(*(fetch(recording) for recording in PASSIVE)):
        km = [d.delay * 0.1464 for _, d in (track[0], track[-1])]
        print(
            f"    {len(track)} frames of 4 s, {km[0]:.2f} to {km[1]:.2f} km of extra path: shortening "
            f"{doppler:.1f} m/s by Doppler, {delay:.1f} m/s by delay"
        )


if __name__ == "__main__":
    main()
