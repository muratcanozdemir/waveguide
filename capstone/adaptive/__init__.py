"""Adaptive is a link that picks its modulation and code rate as the channel changes, with HARQ."""

from adaptive.link import TABLE, Scheme, Stats, simulate

__all__ = ["TABLE", "Scheme", "Stats", "simulate"]
