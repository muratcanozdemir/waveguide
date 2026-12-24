"""Adaptive is a link that picks its modulation and code rate as the channel changes, with HARQ."""

from adaptive.link import CONV_TABLE, TABLE, Scheme, Stats, simulate

__all__ = ["CONV_TABLE", "TABLE", "Scheme", "Stats", "simulate"]
