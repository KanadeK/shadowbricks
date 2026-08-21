from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from shadowbricks.errors import InputError

Cell = tuple[int, int, int]


@dataclass(frozen=True)
class Silhouette:
    """A top-to-bottom binary raster represented by strings of zero and one."""

    rows: tuple[str, ...]

    @classmethod
    def from_strings(cls, rows: Sequence[str]) -> Silhouette:
        normalized = tuple(rows)
        if not normalized or not normalized[0]:
            raise InputError("A silhouette must contain at least one non-empty row.")
        width = len(normalized[0])
        if any(len(row) != width for row in normalized):
            raise InputError("Every silhouette row must have the same width.")
        if any(set(row) - {"0", "1"} for row in normalized):
            raise InputError("Silhouette rows may contain only '0' and '1'.")
        return cls(normalized)

    @property
    def width(self) -> int:
        return len(self.rows[0])

    @property
    def height(self) -> int:
        return len(self.rows)

    def active_columns(self, row_index: int) -> tuple[int, ...]:
        return tuple(index for index, value in enumerate(self.rows[row_index]) if value == "1")


@dataclass(frozen=True)
class VisualHull:
    width: int
    depth: int
    height: int
    voxels: frozenset[Cell]
