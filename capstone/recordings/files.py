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
    size: int  # bytes kept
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
ALL = (FM, ADSB, GPS, *(file for pair in FT8 for file in pair))


def folder() -> Path:
    default = Path.home() / ".cache" / "waveguide" / "recordings"
    return Path(os.environ.get("WAVEGUIDE_RECORDINGS") or default)


def _download(recording: Recording) -> bytes:
    with urllib.request.urlopen(recording.url, timeout=60) as response:
        if not recording.archived:
            return response.read(recording.size + 1)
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
