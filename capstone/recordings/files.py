"""The recordings: where each comes from, and a checksum that says it is the same file.

They are other people's work, so they are fetched when asked for and not kept in this
repository.
"""

from __future__ import annotations

import hashlib
import os
import tarfile
import time
import urllib.request
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Recording:
    name: str
    url: str
    sha256: str
    size: int  # bytes kept, from the start
    archived: bool = False  # the first file of a .tar.gz, of which only the start is wanted


FM = Recording(
    "fm.iq",
    "https://raw.githubusercontent.com/777arc/498x/master/fm_rds_250k_1Msamples.iq",
    "c336b7be8e08081521465916921bf995253701eb84d218cf73a02dde958a890b",
    8_000_000,
)
ADSB = Recording(
    "modes1.bin",
    "https://raw.githubusercontent.com/antirez/dump1090/"
    "f263dee8e600100097b500e7d42f7108bf933718/testfiles/modes1.bin",
    "3a33e16025da8669149c780075950b4e908ca036ea21f9583c113f60d5fb3094",
    713_736,
)
GPS = Recording(
    "cttc.dat",
    "https://sourceforge.net/projects/gnss-sdr/files/data/"
    "2013_04_04_GNSS_SIGNAL_at_CTTC_SPAIN.tar.gz/download",
    "77c1523c94a1f5de9683e90eaa0a9f1bbcd58ee32c534854e4d159950737d9e0",
    17_616_000,  # the first 1.1 seconds
    archived=True,
)
_FT8 = "https://raw.githubusercontent.com/kgoba/ft8_lib/9fec6ca39886edbf96f4f5e71edc76da5074e871/test/wav/"

# FT8 slots off the air, each with what WSJT-X read in it (ft8_lib, MIT).
FT8 = (
    (
        Recording(
            "ft8-busy.wav",
            _FT8 + "20m_busy/test_01.wav",
            "30071bb378b4f54e4ffdaf91920ed3074aa08afd2331ae918e636b5cec142776",
            360044,
        ),
        Recording(
            "ft8-busy.txt",
            _FT8 + "20m_busy/test_01.txt",
            "30d0eac485d5b59b68c00d56e05eb7e9cdb3588f893d9856aafacd1d4522e0fe",
            962,
        ),
    ),
    (
        Recording(
            "ft8-websdr.wav",
            _FT8 + "websdr_test6.wav",
            "0bae0c9f679c05169e4db65eab8b2a0da9b03b061a7b5930dc85142853c365a6",
            360044,
        ),
        Recording(
            "ft8-websdr.txt",
            _FT8 + "websdr_test6.txt",
            "c221e4ccc7143e991d25fe4b668c2378b0037041f9df49f85eadd1d313f0ee42",
            1183,
        ),
    ),
    (
        Recording(
            "ft8-quiet.wav",
            _FT8 + "191111_110130.wav",
            "f6bb1989793fd8f03e926845da7a91eb0ef43b75648f4362f9d0c24789285fd9",
            360202,
        ),
        Recording(
            "ft8-quiet.txt",
            _FT8 + "191111_110130.txt",
            "b81b8d02e038df68a404b8aa7ba981ad13b921db816c9b898af9b65669887fc5",
            239,
        ),
    ),
)
_WIFI = "https://raw.githubusercontent.com/open-sdr/openofdm/2f0e0ba95385affa426dc11eba6effab37b8778b/testing_inputs/"

# Wi-Fi off a cable, one rate to a file, 16-bit integers at 20 MHz (openofdm, Apache-2.0).
WIFI_CABLE = (
    Recording(
        "wifi-6.dat",
        _WIFI + "conducted/dot11a_6mbps_qos_data_e4_90_7e_15_2a_16_e8_de_27_90_6e_42.dat",
        "a1d87a9f7f95f5348fb743de247c41e8ef0cd57cbf30b75cc505fb5c3f0ad3e6",
        208_000,
    ),
    Recording(
        "wifi-9.dat",
        _WIFI + "conducted/dot11a_9mbps_qos_data_e4_90_7e_15_2a_16_e8_de_27_90_6e_42.dat",
        "4b780045afedaa7b9136ae3a95b1b926a789d57a1f517846ae8ff9945f74071d",
        144_000,
    ),
    Recording(
        "wifi-12.dat",
        _WIFI + "conducted/dot11a_12mbps_qos_data_e4_90_7e_15_2a_16_e8_de_27_90_6e_42.dat",
        "9abc4fa46685668e0bc1cfc1d9ce594e4a7b709fb9288ce97d5739fa41e7ae66",
        128_000,
    ),
    Recording(
        "wifi-18.dat",
        _WIFI + "conducted/dot11a_18mbps_qos_data_e4_90_7e_15_2a_16_e8_de_27_90_6e_42.dat",
        "f0e25d5b474bfa1a40f05eda543b946633c5928f001581301f73ed4b6fe58a1d",
        92_160,
    ),
    Recording(
        "wifi-24.dat",
        _WIFI + "conducted/dot11a_24mbps_qos_data_e4_90_7e_15_2a_16_e8_de_27_90_6e_42.dat",
        "b7efde0af04cdbbe6e422d8c12483937753a0e56e3c4db68f2625ff2f7722fdc",
        85_760,
    ),
    Recording(
        "wifi-36.dat",
        _WIFI + "conducted/dot11a_36mbps_qos_data_e4_90_7e_15_2a_16_e8_de_27_90_6e_42.dat",
        "7e10e88cbb86c8a33cb3546861dca57b596d76196b357ffc0b191b5e5994bd95",
        69_120,
    ),
    Recording(
        "wifi-48.dat",
        _WIFI + "conducted/dot11a_48mbps_qos_data_e4_90_7e_15_2a_16_e8_de_27_90_6e_42.dat",
        "62670ed1369bd21723812f25679f630ee51bb946a324d843053a02a32042af32",
        59_840,
    ),
)
# Wi-Fi over the air, each with the frames the author's own adapter captured.
WIFI_AIR = (
    (
        Recording(
            "wifi-air-6.5.dat",
            _WIFI + "radiated/dot11n_6.5mbps.dat",
            "63bcda1ec868ebe7f482f460a040e0b08637c38d98a3153fcc27a3f3976c581f",
            676_160,
        ),
        Recording(
            "wifi-air-6.5.pcap",
            _WIFI + "radiated/dot11n_6.5mbps.pcap",
            "0313bfaca248310320cbdf3e08796d76746fd54ff57ef75154a4b8a13ab091b6",
            46_306,
        ),
    ),
    (
        Recording(
            "wifi-air-19.5.dat",
            _WIFI + "radiated/dot11n_19.5mbps.dat",
            "43d6499172c10bebc16ddc455c08e845e1b67d04106cdd74008a8f5ae0974548",
            96_960,
        ),
        Recording(
            "wifi-air-19.5.pcap",
            _WIFI + "radiated/dot11n_19.5mbps.pcap",
            "2c2b8cc465e6e73034d7ed0f75c6ccbb10c8d1c832c8dadd03c8a6fb7a8549bd",
            23_320,
        ),
    ),
    (
        Recording(
            "wifi-air-26.dat",
            _WIFI + "radiated/dot11n_26mbps.dat",
            "bffd1dc3ea2469edb08c40024973bb642898f67a2cfa81febd1d5fe39002be4c",
            196_480,
        ),
        Recording(
            "wifi-air-26.pcap",
            _WIFI + "radiated/dot11n_26mbps.pcap",
            "1d96715172c6945fcd346d17b7a59c8f05f33fb8e7c2158c3f7d7d414171994c",
            23_463,
        ),
    ),
    (
        Recording(
            "wifi-air-65.dat",
            _WIFI + "radiated/dot11n_65mbps.dat",
            "a43fe8da29f1c9741e4c635b97a685845a2431342e93c6699f44b8de7608502c",
            64_320,
        ),
        Recording(
            "wifi-air-65.pcap",
            _WIFI + "radiated/dot11n_65mbps.pcap",
            "1298e83c55611993364be17d68bcbd129643d0c26b9e9fcafbb9b0b68862b47f",
            30_748,
        ),
    ),
)
_IQENGINE = "https://iqengine.org/api/datasources/local/local/"
_AIS = _IQENGINE + "AIS-Collection-Fort-Smallwood-Pt1-"

# Ships' AIS off Maryland, one recording a channel, 16-bit integers at 240 kHz (Gary Schafer,
# CC BY 4.0).
AIS = (
    Recording(
        "ais-a.ci16",
        _AIS + "161M975CF-240K0FS-20260730.sigmf-data",
        "43548691cd7702c0fe66c25bb00b13729871ea0674e1ee524dbe3472dbcde3b8",
        113_581_676,
    ),
    Recording(
        "ais-b.ci16",
        _AIS + "162M025CF-240K0FS-20260730.sigmf-data",
        "80728f8e8b3d6562db71b6891e6a9076a225c958af84a58428e03041f300895f",
        101_056_416,
    ),
)
# Pictures from orbit, complex floats: the start of each recording is enough.
# NOAA 18's weather picture at 100 kHz (Gary Schafer, CC BY 4.0), four minutes of the pass.
APT = Recording(
    "apt-start.cf32",
    _IQENGINE + "space%2FNOAA18-APT-137M9125CF-100K0FS-20201213-0934EST.sigmf-data",
    "854b8662b3b9d80b6f6242a6f5c8699016de202a13121c6f3f7b9ebb4d27292d",
    192_000_000,
)
# The International Space Station's SSTV at 192 kHz (Jean-Michel Friedt, CC BY-SA).
SSTV = Recording(
    "sstv-start.cf32",
    _IQENGINE + "space%2FISS_180412_sstv.sigmf-data",
    "3512ffa74767c2404cefe9ffa4b24c713a820eeec224399a29b163a4e30788c7",
    313_344_000,
)
# Passive radar in Sendai, Japan: one receiver towards the ships (ch1), one towards the digital
# television mast (ch2), 8-bit integers at 2.048 MHz and 509 MHz (Jean-Michel Friedt, CC BY 4.0).
# The first 24 seconds.
PASSIVE = tuple(
    Recording(
        f"passive-{channel}.ci8",
        f"{_IQENGINE}passive%20radar%2F171210ship_{channel}.sigmf-data",
        sha,
        98_304_000,
    )
    for channel, sha in (
        ("ch1", "2053f9a6c545a4d414d7344b464a12d9d409966faf079e3095732d18435f097d"),
        ("ch2", "3ce93eff4194943c7518455c527fe6654b404545ff41ddf8c5ec6afb4be59076"),
    )
)
ALL = (
    FM,
    ADSB,
    *AIS,
    APT,
    SSTV,
    *PASSIVE,
    GPS,
    *(file for pair in FT8 for file in pair),
    *WIFI_CABLE,
    *(f for pair in WIFI_AIR for f in pair),
)


def folder() -> Path:
    default = Path.home() / ".cache" / "waveguide" / "recordings"
    return Path(os.environ.get("WAVEGUIDE_RECORDINGS") or default)


def _download(recording: Recording) -> bytes:
    # IQEngine refuses the library's own name, so the fetcher says what it is.
    request = urllib.request.Request(recording.url, headers={"User-Agent": "waveguide-recordings"})
    with urllib.request.urlopen(request, timeout=60) as response:
        if not recording.archived:
            return response.read(recording.size)  # which may be only the start
        with tarfile.open(fileobj=response, mode="r|gz") as archive:
            return archive.extractfile(archive.next()).read(recording.size)


def fetch(recording: Recording, attempts: int = 3) -> Path:
    """The recording's path, downloading it first if it is not there."""
    path = folder() / recording.name
    if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == recording.sha256:
        return path
    for attempt in range(attempts):
        try:
            data = _download(recording)
            break
        except OSError:
            if attempt == attempts - 1:
                raise
            time.sleep(5)
    if hashlib.sha256(data).hexdigest() != recording.sha256:
        raise ValueError(f"{recording.url} is not the file it was: its checksum differs")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path
