# Roadmap: signals this book did not make

Six projects, approved on 2026-12-25 and all built that day in the order below, one pull request
each. Their conditions were checked before building: whether a public recording exists, under what licence, and
what the project can honestly claim with it.

| Order | Project | Recording | Licence | Verdict |
|---|---|---|---|---|
| 1 | Real Wi-Fi (802.11a/g) | OpenOFDM test captures | Apache-2.0 (the repository's) | Done |
| 2 | Ship tracker (AIS) | Fort Smallwood, Maryland, on IQEngine | CC BY 4.0 | Done |
| 3 | Pictures from space | NOAA 18 APT and ISS SSTV, on IQEngine | CC BY 4.0 and CC BY-SA | Done |
| 4 | Passive radar | DVB-T and ships in Sendai, on IQEngine | CC BY 4.0 | Done, with digital TV and not FM |
| 5 | Learned receiver | none needed | not applicable | Done |
| 6 | The whole stack at once | none needed | not applicable | Done |

The recordings are fetched when asked for and checked against a checksum, as the
[existing ones](doc/capstone-recordings.md) are. None is kept in this repository.

## 1. Real Wi-Fi

- **Source:** `testing_inputs/conducted` in [open-sdr/openofdm](https://github.com/open-sdr/openofdm):
  one 802.11a data frame at each rate from 6 to 48 Mbit/s, taken with a USRP N210 over a cable.
  `testing_inputs/radiated` holds 802.11n frames over the air, with packet captures.
- **Can claim:** each frame's check sequence passes or does not; the rate, length and addresses.
- **Cannot claim:** reading beacons off the air. No openly licensed recording of one was found, so beacons
  are tested only on frames the book makes, though two probe responses do name a network. There is
  no 54 Mbit/s capture, and the 802.11a ones
  went through a cable, not the air. 802.11n is out of scope.
- **Licence:** the repository's licence is Apache-2.0; the captures carry no separate statement.

## 2. Ship tracker

- **Source:** `AIS-Collection-Fort-Smallwood-Pt1`, one recording for each AIS channel (161.975 and
  162.025 MHz), by Gary Schafer: 240 kHz, 16-bit, about 110 MB each.
- **Can claim:** messages that pass their 16-bit check, and ships' positions that agree with the
  place of the receiver and with one another.
- **Cannot claim:** how many messages were on the air; there is no reference decode.

## 3. Pictures from space

- **APT:** `NOAA18-APT-137M9125CF-100K0FS-20201213-0934EST`, by Gary Schafer, CC BY 4.0: 100 kHz,
  about 500 MB.
- **SSTV:** `ISS_180412_sstv`, by Jean-Michel Friedt, CC BY-SA: 192 kHz, about 560 MB.
- **Can claim:** a picture, its sync pulses found and its lines straight.
- **Cannot claim:** pixel accuracy; the pictures as sent are not published beside them.
- **Note:** NOAA 18 was retired in 2025, so APT is a matter of recordings. A picture decoded from
  the SSTV file would carry its ShareAlike licence, so only the APT one may be shipped in the book.

## 4. Passive radar

- **Source:** `171210ship_ch1` (towards ships) and `ch2` (towards the transmitter), by
  Jean-Michel Friedt: two receivers on one clock, 2.048 MHz, 8-bit, 509 MHz, about 2.4 GB each, of
  which only the first seconds are needed.
- **Not FM:** the one public FM recording found, linked by
  [passiveRadar](https://github.com/Max-Manning/passiveRadar), is no longer there.
- **Can claim:** echoes that stand out of the clutter at a Doppler shift and delay a ship can
  have, and that persist and move smoothly.
- **Cannot claim:** that an echo is a particular ship; there is no record of where they were. If
  no ship can be told from noise in the recording, the page will say so.

## 5. Learned receiver

A small neural demapper and equaliser, written and trained in NumPy, against the classical
receiver on the same simulated channels. It is compared where the classical design's assumptions
hold, where they should win or tie, and where they break (a saturating amplifier, phase noise).
No new dependency.

## 6. The whole stack at once

A file or a voice call through source coding, packets, routing, cell scheduling and the radio
link, made of the capstones already built. It shows how a fade at the bottom becomes a stall at
the top.

## Not on this list

Security (mobile network authentication, key agreement and encryption) is deferred.

## Recordings' addresses

IQEngine serves a recording at
`https://iqengine.org/api/datasources/local/local/<name>.sigmf-data`, and its description, with
author and licence, at the same address with `<name>/meta`. It ignores requests for a part of a
file, so a reader takes what it needs from the start and hangs up.
