"""The schemes the satellite chooses from: a constellation and an LDPC code.

Every frame carries one codeword of 1536 bits of the codes capstone's kind of code, at one of
four rates, so a better constellation makes a shorter frame.
"""

from __future__ import annotations

from dataclasses import dataclass

from codes import ldpc

# A few information columns get many checks, which helps the decoder get started.
CODES = {
    "1/2": ldpc.Shape(12, 24, (8,) * 3 + (3,) * 9),
    "2/3": ldpc.Shape(8, 24, (7,) * 4 + (3,) * 12),
    "3/4": ldpc.Shape(6, 24, (6,) * 4 + (3,) * 14),
    "5/6": ldpc.Shape(4, 24, (3,) * 20),
}


@dataclass(frozen=True)
class ModCod:
    bits_per_symbol: int
    rate: str
    needs_db: float  # Es/N0 at which at most 1 frame in 10 fails in noise alone

    @property
    def code(self) -> ldpc.Shape:
        return CODES[self.rate]

    @property
    def symbols(self) -> int:
        """Symbols that carry the codeword."""
        return self.code.n // self.bits_per_symbol

    @property
    def efficiency(self) -> float:
        """Information bits per symbol of the codeword."""
        return self.code.k / self.symbols


# ANCHOR: table
TABLE = (
    ModCod(1, "1/2", -1.3),
    ModCod(2, "1/2", 1.7),
    ModCod(2, "2/3", 3.5),
    ModCod(2, "3/4", 4.5),
    ModCod(2, "5/6", 5.9),
    ModCod(4, "1/2", 6.9),
    ModCod(4, "2/3", 9.5),
    ModCod(4, "3/4", 10.7),
    ModCod(4, "5/6", 12.0),
    ModCod(6, "2/3", 14.6),
    ModCod(6, "3/4", 16.0),
    ModCod(6, "5/6", 17.7),
)
# ANCHOR_END: table
