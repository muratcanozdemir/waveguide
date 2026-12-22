"""Acoustic is a modem that carries a file as sound, in a WAV file or between two computers."""

from acoustic.link import Received, hear, play
from acoustic.passband import FS

__all__ = ["FS", "Received", "hear", "play"]
