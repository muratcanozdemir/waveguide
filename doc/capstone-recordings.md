# Capstone: real recordings

The other receivers in this book are tested on signals the book makes itself, so they are
tested against its own assumptions. Here four of them get samples that a radio took off the
air: Wi-Fi frames, ships off Maryland, pictures from orbit, ships seen by the television they reflect, an American FM station, an airliner near Sicily, the GPS sky over Castelldefels in Spain
and amateurs calling one another in FT8. It uses
the [Wi-Fi](capstone-wifi.md) receiver, the [ship tracker](capstone-ais.md), the [picture](capstone-pictures.md) decoders, the [passive radar](capstone-passive.md) and the receivers of the [FM](capstone-fm.md), [aircraft](capstone-adsb.md) and
[GPS](capstone-gps.md) capstones, and of [FT8](capstone-ft8.md).

## Run it

From the repository root:

```sh
PYTHONPATH=implementations:capstone uv run python -m recordings
```

The first run downloads about 950 MB, most of it the radar, the pictures and the ships into `~/.cache/waveguide/recordings`, or into the folder
named by `WAVEGUIDE_RECORDINGS`. There is no browser demo: the recordings are other people's
work, and two of them come with no licence to pass them on, so they are fetched from where
their authors put them and checked against a checksum.

```text
FM: stereo True, 45 RDS groups, name 'Upliftin'
    RadioText 'WayFM Uplifting. Upbeat. Real.'
ADS-B: 186 messages, 1 with one bit repaired
    4D2023 AMC421: 20025 ft, 371 kt towards 158, at 36.956, 13.858
GPS:
    PRN  1  Doppler    7125 Hz  contrast  53.7
    PRN 11  Doppler    5500 Hz  contrast  19.9
    PRN 13  Doppler   12000 Hz  contrast   6.8
    PRN 17  Doppler   10000 Hz  contrast  25.2
    PRN 20  Doppler    8375 Hz  contrast  28.6
    PRN 23  Doppler   10875 Hz  contrast  44.7
    PRN 32  Doppler    6375 Hz  contrast  37.7
FT8:
    ft8-busy.wav: 27 read, 24 of WSJT-X's 24
    ft8-websdr.wav: 30 read, 28 of WSJT-X's 29
    ft8-quiet.wav: 4 read, 4 of WSJT-X's 5
Wi-Fi:
    wifi-6.dat: 20 of 20 frames pass
    wifi-9.dat: 18 of 18 frames pass
    wifi-12.dat: 20 of 20 frames pass
    wifi-18.dat: 18 of 18 frames pass
    wifi-24.dat: 19 of 19 frames pass, {'AP3-5'}
    wifi-36.dat: 18 of 18 frames pass
    wifi-48.dat: 17 of 17 frames pass, {'AP3-5'}
    wifi-air-6.5.dat: 45 of 55 pass, 44 in the author's capture
    wifi-air-19.5.dat: 5 of 10 pass, 5 in the author's capture
    wifi-air-26.dat: 6 of 16 pass, 6 in the author's capture
    wifi-air-65.dat: 4 of 8 pass, 4 in the author's capture
AIS:
    ais-a.ci16: 162 messages from 30 stations, 17 named
        AVEMAR, CARRIED AWAY, ERIC MCALLISTER, EVER MAST, GOOD TO GO, ...
    ais-b.ci16: 179 messages from 26 stations, 10 named
        AVEMAR, CARRIED AWAY, EVER MAST, ISLAND LOOKOUT, LION FISH, ...
APT: 479 lines, 438 with a clear sync
SSTV: a PD120 picture from 76 s, 100% of its sync pulses heard
Passive radar:
    5 frames of 4 s, 12.27 to 12.10 km of extra path: shortening 8.2 m/s by Doppler, 11.9 m/s by delay
```

| Recording | From | Samples |
|---|---|---|
| NOAA 18 weather picture, first 4 min | Gary Schafer on IQEngine (CC BY 4.0) [6] | complex floats, 100 kHz |
| ISS slow-scan television, first 3.4 min | Jean-Michel Friedt on IQEngine (CC BY-SA) [6] | complex floats, 192 kHz |
| Passive radar, two channels, first 24 s | Jean-Michel Friedt on IQEngine (CC BY 4.0) [6] | signed bytes, 2.048 MHz |
| AIS, both channels | Gary Schafer on IQEngine (CC BY 4.0) [6] | 16-bit integers, 240 kHz |
| Wi-Fi, 11 short captures | the test files of OpenOFDM (Apache-2.0) [5] | 16-bit integers, 20 MHz |
| FM, 4 s | the example file of PySDR [1] | complex floats, 250 kHz |
| ADS-B, 0.18 s | the test file of dump1090 (BSD 3-clause) [2] | unsigned bytes, 2 MHz |
| GPS, the first 1.1 s | the sample capture of GNSS-SDR [3] | 16-bit integers, 4 MHz |
| FT8, three slots of 15 s | the test files of ft8_lib (MIT) [4] | audio, 12 kHz |

Each needs only a change of sample rate to suit its receiver:

```python
{{#include ../capstone/recordings/run.py:load}}
```

## What the simulations had not shown

**The FM station's data carrier is not where the receiver assumed.** The simulated station
holds its data carrier to exactly three times the pilot. This one drifts against it by about
3 Hz, and a receiver that trusts the pilot read 19 of the 45 groups in the recording. The
receiver now takes the carrier's phase from the data signal itself, and reads all 45. The
station's name also turned out to scroll, eight letters at a time, so the longer RadioText is
read too.

**GPS found every satellite there is, and all the others.** The radio had a strong tone 580
kHz from the carrier, some 1000 times the noise around it. The search's threshold supposes
white noise, and with that tone nearly all 32 codes crossed it. Two changes were needed: cut
narrow lines out of the spectrum, and judge a peak against the other peaks of its own search
instead of against a model of the noise:

```python
{{#include ../capstone/gps/acquisition.py:real}}
```

**The radio's own frequency was off.** The satellites appear 5.5 to 12 kHz above the
carrier, beyond the 5 kHz that their motion can cause. The radio's error adds to every
Doppler shift, so the search has to reach further:

```python
{{#include ../capstone/recordings/run.py:gps}}
```

**The ADS-B receiver needed nothing.** It looks only at the strength of the signal, so neither
frequency nor phase can trouble it.

## Is it right?

No one tells us what was in the sky, so the results have to check themselves.

- The airliner's messages pass their 24-bit checks, and its position, speed and callsign agree
  with an Air Malta flight descending near Sicily.
- A satellite that moves towards the receiver raises its code's rate along with its carrier, by
  one chip a second for every 1540 Hz. A second search, one second later, finds all seven at the
  same frequency with their codes moved by that much.
- An eighth, PRN 28, moves as a satellite should but stands only 2.1 to 2.4 times above the
  next peak, under the 2.5 asked for.
- GNSS-SDR's guide lists PRNs 1, 2, 11, 17, 20 and 32 for this capture [3]. PRN 2 is not found
  in the stretches searched here.

## In real systems

Off the air, the setup counts as much as the code: an antenna suited to the band, a gain that
neither clips nor buries the signal, a tuner kept away from its own spike at the centre frequency,
and a correction for the oscillator's error.

## Testing

The tests in `capstone/recordings/` run where the files have been fetched, as they are in CI:
all 45 groups and the RadioText, the airliner's callsign and whereabouts, and the seven
satellites with their movement over a second.

## Not implemented

- Samples straight from a radio of your own.
- Tracking the GPS satellites and fixing a position from this capture.
- Sound from the FM recording; only its data is checked here.

## References

1. M. Lichtman, *PySDR: A Guide to SDR and DSP using Python*, "End-to-End Example with RDS".
   [pysdr.org/content/rds.html](https://pysdr.org/content/rds.html)
2. S. Sanfilippo, *dump1090*. [github.com/antirez/dump1090](https://github.com/antirez/dump1090)
3. GNSS-SDR, "My first position fix". [gnss-sdr.org/my-first-fix](https://gnss-sdr.org/my-first-fix/)
4. K. Goba, *ft8_lib*. [github.com/kgoba/ft8_lib](https://github.com/kgoba/ft8_lib)
5. J. Shi, *OpenOFDM*. [github.com/open-sdr/openofdm](https://github.com/open-sdr/openofdm)
6. IQEngine, recordings repository. [iqengine.org](https://iqengine.org/)
